from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
import re
import secrets
import sqlite3
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from backend.orders import _parse_dt, calculate_delivery_eta, get_order_tracking

DB_LOCK = threading.RLock()

PASSWORD_HASH_BYTES = 64
SESSION_TTL_MS = 7 * 24 * 60 * 60 * 1000
SCRYPT_N = 16384
SCRYPT_R = 8
SCRYPT_P = 1
SCRYPT_MAXMEM = 64 * 1024 * 1024

STORE_SCHEMA_PATH = Path(__file__).resolve().parent.parent / "database" / "store-schema.sql"


class StoreError(Exception):
    def __init__(self, message: str, status_code: int = 400) -> None:
        super().__init__(message)
        self.status_code = status_code


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")


def _now_ms() -> int:
    return int(time.time() * 1000)


USERNAME_RE = re.compile(r"^[a-zA-Z0-9._-]+$")
VALID_AVATARS = {"wave", "peek", "celebrate", "oops", "thinking", "sleepy"}
VALID_PAYMENT_METHODS = {"upi", "card", "cod"}
FREE_DELIVERY_THRESHOLD_INR = 499
DELIVERY_FEE_INR = 39
CANCEL_WINDOW_SECONDS = 120
UPI_ID_RE = re.compile(r"^[a-zA-Z0-9._-]{2,256}@[a-zA-Z]{2,64}$")
CARD_NUMBER_RE = re.compile(r"^[0-9]{13,19}$")
CARD_EXPIRY_RE = re.compile(r"^(0[1-9]|1[0-2])/([0-9]{2})$")
CARD_CVV_RE = re.compile(r"^[0-9]{3,4}$")
PHONE_RE = re.compile(r"^[6-9][0-9]{9}$")
PINCODE_RE = re.compile(r"^[1-9][0-9]{5}$")
OTP_RE = re.compile(r"^[0-9]{4}$")
ORDER_NUMBER_RE = re.compile(r"^FB-[A-Z0-9-]{4,16}$")


def _ensure_user_columns(database: sqlite3.Connection) -> None:
    col_names = {col[1] for col in database.execute("PRAGMA table_info(users)").fetchall()}
    user_columns = (
        ("display_name", "TEXT NOT NULL DEFAULT ''"),
        ("username", "TEXT NOT NULL DEFAULT ''"),
        ("avatar_id", "TEXT NOT NULL DEFAULT 'wave'"),
        ("phone", "TEXT NOT NULL DEFAULT ''"),
        ("address_line", "TEXT NOT NULL DEFAULT ''"),
        ("area", "TEXT NOT NULL DEFAULT ''"),
        ("pincode", "TEXT NOT NULL DEFAULT ''"),
    )
    for col_name, col_def in user_columns:
        if col_name not in col_names:
            database.execute(f"ALTER TABLE users ADD COLUMN {col_name} {col_def}")


def _ensure_orders_schema(database: sqlite3.Connection) -> None:
    """Migrate legacy orders tables to allow cancellation, track delivery fees, address/ETA, and store OTP metadata."""
    row = database.execute(
        "SELECT sql FROM sqlite_master WHERE type = 'table' AND name = 'orders'"
    ).fetchone()
    if not row:
        return

    orders_sql = (row[0] or "").lower()
    order_columns = {col[1] for col in database.execute("PRAGMA table_info(orders)").fetchall()}

    if "'cancelled'" not in orders_sql:
        if database.in_transaction:
            database.commit()
        pm_expr = "COALESCE(payment_method, 'upi')" if "payment_method" in order_columns else "'upi'"
        fee_expr = "COALESCE(delivery_fee_inr, 0)" if "delivery_fee_inr" in order_columns else "0"
        phone_expr = "COALESCE(customer_phone, '')" if "customer_phone" in order_columns else "''"
        addr_expr = "COALESCE(delivery_address, '')" if "delivery_address" in order_columns else "''"
        pin_expr = "COALESCE(delivery_pincode, '')" if "delivery_pincode" in order_columns else "''"
        eta_min_expr = "COALESCE(eta_min_minutes, 15)" if "eta_min_minutes" in order_columns else "15"
        eta_max_expr = "COALESCE(eta_max_minutes, 20)" if "eta_max_minutes" in order_columns else "20"
        otp_expr = "COALESCE(delivery_otp, '')" if "delivery_otp" in order_columns else "''"
        verified_expr = "COALESCE(otp_verified, 0)" if "otp_verified" in order_columns else "0"
        delivered_expr = "COALESCE(delivered_at, '')" if "delivered_at" in order_columns else "''"
        database.execute("PRAGMA foreign_keys = OFF")
        database.execute("BEGIN IMMEDIATE")
        try:
            database.execute("DROP TABLE IF EXISTS orders_migrated")
            database.execute(
                """
                CREATE TABLE orders_migrated (
                    order_id TEXT PRIMARY KEY,
                    user_id TEXT NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
                    status TEXT NOT NULL CHECK (status IN ('demo_confirmed', 'cancelled')),
                    payment_method TEXT NOT NULL DEFAULT 'upi',
                    delivery_fee_inr INTEGER NOT NULL DEFAULT 0,
                    total_inr INTEGER NOT NULL CHECK (total_inr >= 0),
                    customer_phone TEXT NOT NULL DEFAULT '',
                    delivery_address TEXT NOT NULL DEFAULT '',
                    delivery_pincode TEXT NOT NULL DEFAULT '',
                    eta_min_minutes INTEGER NOT NULL DEFAULT 15,
                    eta_max_minutes INTEGER NOT NULL DEFAULT 20,
                    delivery_otp TEXT NOT NULL DEFAULT '',
                    otp_verified INTEGER NOT NULL DEFAULT 0,
                    delivered_at TEXT NOT NULL DEFAULT '',
                    created_at TEXT NOT NULL
                )
                """
            )
            database.execute(
                f"""
                INSERT INTO orders_migrated (
                    order_id, user_id, status, payment_method, delivery_fee_inr, total_inr,
                    customer_phone, delivery_address, delivery_pincode, eta_min_minutes, eta_max_minutes,
                    delivery_otp, otp_verified, delivered_at, created_at
                )
                SELECT order_id, user_id, status, {pm_expr}, {fee_expr}, total_inr,
                       {phone_expr}, {addr_expr}, {pin_expr}, {eta_min_expr}, {eta_max_expr},
                       {otp_expr}, {verified_expr}, {delivered_expr}, created_at
                FROM orders
                """
            )
            database.execute("DROP TABLE orders")
            database.execute("ALTER TABLE orders_migrated RENAME TO orders")
            database.execute(
                "CREATE INDEX IF NOT EXISTS idx_orders_user_created ON orders(user_id, created_at DESC)"
            )
            database.commit()
        except Exception:
            database.rollback()
            raise
        finally:
            database.execute("PRAGMA foreign_keys = ON")
        return

    missing_columns = (
        ("payment_method", "TEXT NOT NULL DEFAULT 'upi'"),
        ("delivery_fee_inr", "INTEGER NOT NULL DEFAULT 0"),
        ("customer_phone", "TEXT NOT NULL DEFAULT ''"),
        ("delivery_address", "TEXT NOT NULL DEFAULT ''"),
        ("delivery_pincode", "TEXT NOT NULL DEFAULT ''"),
        ("eta_min_minutes", "INTEGER NOT NULL DEFAULT 15"),
        ("eta_max_minutes", "INTEGER NOT NULL DEFAULT 20"),
        ("delivery_otp", "TEXT NOT NULL DEFAULT ''"),
        ("otp_verified", "INTEGER NOT NULL DEFAULT 0"),
        ("delivered_at", "TEXT NOT NULL DEFAULT ''"),
    )
    for col_name, col_def in missing_columns:
        if col_name not in order_columns:
            database.execute(f"ALTER TABLE orders ADD COLUMN {col_name} {col_def}")


def initialize_store(database: sqlite3.Connection) -> None:
    with DB_LOCK:
        if database.in_transaction:
            database.commit()
        database.execute("PRAGMA busy_timeout = 5000")
        database.execute("PRAGMA journal_mode = WAL")
        database.execute("PRAGMA synchronous = NORMAL")
        database.execute("PRAGMA foreign_keys = ON")
        # Migrate legacy users and orders tables before executescript creates indexes.
        has_users = database.execute(
            "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'users'"
        ).fetchone()
        if has_users:
            _ensure_user_columns(database)
        _ensure_orders_schema(database)
        database.executescript(STORE_SCHEMA_PATH.read_text(encoding="utf-8"))
        database.execute(
            "CREATE UNIQUE INDEX IF NOT EXISTS idx_users_username_unique "
            "ON users(username COLLATE NOCASE) WHERE username != ''"
        )
        database.execute("DELETE FROM store_sessions WHERE expires_at <= ?", (_now_ms(),))
        database.commit()


def normalize_email(value: Any) -> str:
    if not isinstance(value, str):
        raise StoreError("Enter a valid email address.")
    email = value.strip().lower()
    if len(email) > 254 or not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", email):
        raise StoreError("Enter a valid email address.")
    return email


def validate_new_password(value: Any) -> None:
    if not isinstance(value, str) or len(value) < 8 or len(value) > 128 or not value.strip():
        raise StoreError("Password must be 8 to 128 characters and cannot be blank.")


def normalize_display_name(value: Any) -> str:
    if not isinstance(value, str):
        raise StoreError("Enter your name to complete your account.")
    name = value.strip()
    if not name or len(name) > 80 or re.search(r"[\x00-\x1f\x7f]", name):
        raise StoreError("Name must be 1 to 80 characters.")
    return name


def normalize_username(value: Any) -> str:
    if not isinstance(value, str):
        raise StoreError(
            "Username must be 3 to 30 characters and use only letters, numbers, '.', '_' or '-'."
        )
    username = value.strip().lower()
    if len(username) < 3 or len(username) > 30 or not USERNAME_RE.fullmatch(username):
        raise StoreError(
            "Username must be 3 to 30 characters and use only letters, numbers, '.', '_' or '-'."
        )
    return username


def normalize_avatar_id(value: Any = None) -> str:
    """Validate and normalize a Frosty avatar alias, defaulting to 'wave' when omitted."""
    if value is None:
        return "wave"
    if not isinstance(value, str):
        raise StoreError("Choose a valid Frosty avatar.")
    avatar_id = value.strip().lower()
    if avatar_id not in VALID_AVATARS:
        raise StoreError("Choose a valid Frosty avatar.")
    return avatar_id


def _derive_unique_username(database: sqlite3.Connection, email: str) -> str:
    local = email.split("@", 1)[0].lower()
    base = re.sub(r"[^a-z0-9._-]", "_", local).strip("._-") or "user"
    if len(base) < 3:
        base = f"{base}_fb"
    base = base[:30]

    counter = 0
    while True:
        if counter == 0:
            candidate = base
        else:
            suffix = f"_{counter}"
            candidate = f"{base[: 30 - len(suffix)]}{suffix}"
        if not database.execute(
            "SELECT 1 FROM users WHERE username = ? COLLATE NOCASE", (candidate,)
        ).fetchone():
            return candidate
        counter += 1


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    derived = hashlib.scrypt(
        password.encode("utf-8"),
        salt=salt,
        n=SCRYPT_N,
        r=SCRYPT_R,
        p=SCRYPT_P,
        maxmem=SCRYPT_MAXMEM,
        dklen=PASSWORD_HASH_BYTES,
    )
    return f"scrypt${salt.hex()}${derived.hex()}"


def verify_password(password: str, stored_hash: str) -> bool:
    parts = stored_hash.split("$")
    if len(parts) != 3:
        raise ValueError("Stored password hash has an invalid format.")
    algorithm, salt_hex, hash_hex = parts
    if (
        algorithm != "scrypt"
        or not re.fullmatch(r"[a-fA-F0-9]{32}", salt_hex)
        or not re.fullmatch(r"[a-fA-F0-9]{128}", hash_hex)
    ):
        raise ValueError("Stored password hash has an invalid format.")

    expected = bytes.fromhex(hash_hex)
    actual = hashlib.scrypt(
        password.encode("utf-8"),
        salt=bytes.fromhex(salt_hex),
        n=SCRYPT_N,
        r=SCRYPT_R,
        p=SCRYPT_P,
        maxmem=SCRYPT_MAXMEM,
        dklen=PASSWORD_HASH_BYTES,
    )
    return hmac.compare_digest(actual, expected)


def _to_public_user(
    user_id: str,
    email: str,
    display_name: str,
    created_at: str,
    username: str = "",
    avatar_id: str = "wave",
    phone: str = "",
    address_line: str = "",
    area: str = "",
    pincode: str = "",
) -> dict[str, Any]:
    cleaned_pincode = pincode or ""
    return {
        "id": user_id,
        "email": email,
        "username": username or "",
        "name": display_name or "",
        "avatarId": avatar_id or "wave",
        "phone": phone or "",
        "addressLine": address_line or "",
        "area": area or "",
        "pincode": cleaned_pincode,
        "eta": calculate_delivery_eta(cleaned_pincode) if cleaned_pincode else None,
        "createdAt": created_at,
    }


def register_user(database: sqlite3.Connection, payload: dict[str, Any] | None) -> dict[str, Any]:
    data = payload or {}
    email = normalize_email(data.get("email"))
    display_name = normalize_display_name(data.get("name"))
    avatar_id = normalize_avatar_id(data.get("avatarId"))
    password = data.get("password")
    validate_new_password(password)

    requested_username = (
        normalize_username(data["username"])
        if "username" in data and data["username"] is not None
        else None
    )
    password_hash = hash_password(password)
    user_id = str(uuid.uuid4())
    created_at = _now_iso()

    with DB_LOCK:
        if database.execute("SELECT 1 FROM users WHERE email = ?", (email,)).fetchone():
            raise StoreError("An account with this email already exists.", 409)

        if requested_username is not None:
            username = requested_username
            if database.execute(
                "SELECT 1 FROM users WHERE username = ? COLLATE NOCASE", (username,)
            ).fetchone():
                raise StoreError("That username is already taken.", 409)
        else:
            username = _derive_unique_username(database, email)

        try:
            database.execute(
                """
                INSERT INTO users (user_id, email, username, display_name, avatar_id, password_hash, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (user_id, email, username, display_name, avatar_id, password_hash, created_at),
            )
            database.commit()
        except sqlite3.IntegrityError as exc:
            database.rollback()
            if "username" in str(exc).lower():
                raise StoreError("That username is already taken.", 409) from exc
            raise StoreError("An account with this email already exists.", 409) from exc

    return _to_public_user(user_id, email, display_name, created_at, username, avatar_id)


def authenticate_user(database: sqlite3.Connection, payload: dict[str, Any] | None) -> dict[str, Any] | None:
    data = payload or {}
    raw_identifier = data.get("identifier") or data.get("email") or data.get("username")
    if not isinstance(raw_identifier, str) or not raw_identifier.strip():
        raise StoreError("Enter your email address or username.")

    identifier = raw_identifier.strip()
    password = data.get("password")
    if not isinstance(password, str) or len(password) > 128:
        return None

    where_clause, param = (
        ("email = ?", normalize_email(identifier))
        if "@" in identifier
        else ("username = ? COLLATE NOCASE", identifier)
    )
    with DB_LOCK:
        row = database.execute(
            f"""
            SELECT user_id, email, username, display_name, avatar_id, password_hash, created_at,
                   phone, address_line, area, pincode
            FROM users
            WHERE {where_clause}
            """,
            (param,),
        ).fetchone()

    if not row or not verify_password(password, row[5]):
        return None
    return _to_public_user(
        row[0],
        row[1],
        row[3],
        row[6],
        row[2],
        row[4],
        phone=row[7],
        address_line=row[8],
        area=row[9],
        pincode=row[10],
    )


DEMO_USER_EMAIL = "demo@frostbite.local"
DEMO_USER_USERNAME = "scoop_tester"
DEMO_USER_DISPLAY_NAME = "Demo Taster"


def _find_public_user_by_email(database: sqlite3.Connection, email: str) -> dict[str, Any] | None:
    with DB_LOCK:
        row = database.execute(
            """
            SELECT user_id, email, username, display_name, avatar_id, created_at,
                   phone, address_line, area, pincode
            FROM users
            WHERE email = ?
            """,
            (email,),
        ).fetchone()
    if not row:
        return None
    return _to_public_user(
        row[0],
        row[1],
        row[3],
        row[5],
        row[2],
        row[4],
        phone=row[6],
        address_line=row[7],
        area=row[8],
        pincode=row[9],
    )


def _create_passwordless_user(
    database: sqlite3.Connection,
    email: str,
    username: str,
    display_name: str,
    avatar_id: str = "wave",
) -> dict[str, Any]:
    user_id = str(uuid.uuid4())
    created_at = _now_iso()
    normalized_avatar = normalize_avatar_id(avatar_id)
    # Store an unguessable random scrypt hash for OAuth/demo accounts.
    password_hash = hash_password(secrets.token_urlsafe(32))
    with DB_LOCK:
        try:
            database.execute(
                """
                INSERT INTO users (user_id, email, username, display_name, avatar_id, password_hash, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (user_id, email, username, display_name, normalized_avatar, password_hash, created_at),
            )
            database.commit()
        except sqlite3.IntegrityError:
            database.rollback()
            existing = _find_public_user_by_email(database, email)
            if existing:
                return existing
            raise
    return _to_public_user(user_id, email, display_name, created_at, username, normalized_avatar)


def find_or_create_google_user(database: sqlite3.Connection, email_raw: str, name_raw: str) -> dict[str, Any]:
    email = normalize_email(email_raw)
    with DB_LOCK:
        existing = _find_public_user_by_email(database, email)
        if existing:
            return existing

        display_name = name_raw.strip()[:80] if isinstance(name_raw, str) and name_raw.strip() else email.split("@")[0]
        username = _derive_unique_username(database, email)
        return _create_passwordless_user(database, email, username, display_name)


def get_or_create_demo_user(database: sqlite3.Connection) -> dict[str, Any]:
    """Ensure the demo test user exists in SQLite and return its public user record."""
    with DB_LOCK:
        existing = _find_public_user_by_email(database, DEMO_USER_EMAIL)
        if existing:
            return existing

        username = DEMO_USER_USERNAME
        if database.execute(
            "SELECT 1 FROM users WHERE username = ? COLLATE NOCASE", (username,)
        ).fetchone():
            username = _derive_unique_username(database, DEMO_USER_USERNAME)
        return _create_passwordless_user(database, DEMO_USER_EMAIL, username, DEMO_USER_DISPLAY_NAME)


def normalize_pincode(value: Any) -> str:
    """Validate and normalize a 6-digit Indian delivery pincode."""
    if not isinstance(value, str):
        raise StoreError("Enter a valid 6-digit pincode.")
    cleaned = re.sub(r"\s+", "", value.strip())
    if not PINCODE_RE.fullmatch(cleaned):
        raise StoreError("Enter a valid 6-digit pincode.")
    return cleaned


def normalize_address_line(value: Any) -> str:
    """Validate and normalize a delivery street/flat address line (5–200 chars)."""
    if not isinstance(value, str):
        raise StoreError("Enter a valid delivery address (5 to 200 characters).")
    cleaned = value.strip()
    if len(cleaned) < 5 or len(cleaned) > 200 or re.search(r"[\x00-\x1f\x7f]", cleaned):
        raise StoreError("Enter a valid delivery address (5 to 200 characters).")
    return cleaned


def normalize_area(value: Any) -> str:
    """Validate and normalize an optional locality/area name."""
    if not isinstance(value, str):
        raise StoreError("Area must be 100 characters or fewer.")
    cleaned = value.strip()
    if len(cleaned) > 100 or re.search(r"[\x00-\x1f\x7f]", cleaned):
        raise StoreError("Area must be 100 characters or fewer.")
    return cleaned


def update_user_profile(
    database: sqlite3.Connection,
    user_id: str,
    payload_or_name: dict[str, Any] | str | None = None,
    username: Any = None,
    avatar_id: Any = None,
    phone: Any = None,
    address_line: Any = None,
    area: Any = None,
    pincode: Any = None,
) -> dict[str, Any]:
    """Update one or more profile fields (name, username, avatarId, phone, addressLine, area, pincode) for a user."""
    if isinstance(payload_or_name, dict):
        data = dict(payload_or_name)
    elif payload_or_name is None:
        data = {}
    else:
        data = {"name": payload_or_name}

    if username is not None:
        data["username"] = username
    if avatar_id is not None:
        data["avatarId"] = avatar_id
    if phone is not None:
        data["phone"] = phone
    if address_line is not None:
        data["addressLine"] = address_line
    if area is not None:
        data["area"] = area
    if pincode is not None:
        data["pincode"] = pincode

    updates: list[str] = []
    params: list[Any] = []

    if "name" in data and data["name"] is not None:
        updates.append("display_name = ?")
        params.append(normalize_display_name(data["name"]))

    normalized_username: str | None = None
    if "username" in data and data["username"] is not None:
        normalized_username = normalize_username(data["username"])
        updates.append("username = ?")
        params.append(normalized_username)

    if "avatarId" in data and data["avatarId"] is not None:
        updates.append("avatar_id = ?")
        params.append(normalize_avatar_id(data["avatarId"]))

    if "phone" in data and data["phone"] is not None:
        updates.append("phone = ?")
        params.append(normalize_phone(data["phone"]))

    addr_key = "addressLine" if "addressLine" in data else ("address_line" if "address_line" in data else None)
    if addr_key and data[addr_key] is not None:
        updates.append("address_line = ?")
        params.append(normalize_address_line(data[addr_key]))

    if "area" in data and data["area"] is not None:
        updates.append("area = ?")
        params.append(normalize_area(data["area"]))

    if "pincode" in data and data["pincode"] is not None:
        updates.append("pincode = ?")
        params.append(normalize_pincode(data["pincode"]))

    if not updates:
        raise StoreError("Provide profile details to update.")

    params.append(user_id)
    with DB_LOCK:
        if normalized_username is not None:
            conflict = database.execute(
                "SELECT 1 FROM users WHERE username = ? COLLATE NOCASE AND user_id != ?",
                (normalized_username, user_id),
            ).fetchone()
            if conflict:
                raise StoreError("That username is already taken.", 409)
        try:
            cur = database.execute(f"UPDATE users SET {', '.join(updates)} WHERE user_id = ?", params)
            database.commit()
        except sqlite3.IntegrityError as exc:
            database.rollback()
            raise StoreError("That username is already taken.", 409) from exc

        if cur.rowcount == 0:
            raise StoreError("Account not found.", 404)

        row = database.execute(
            """
            SELECT user_id, email, username, display_name, avatar_id, created_at,
                   phone, address_line, area, pincode
            FROM users
            WHERE user_id = ?
            """,
            (user_id,),
        ).fetchone()
    return _to_public_user(
        row[0],
        row[1],
        row[3],
        row[5],
        row[2],
        row[4],
        phone=row[6],
        address_line=row[7],
        area=row[8],
        pincode=row[9],
    )


def update_user_display_name(
    database: sqlite3.Connection,
    user_id: str,
    value: Any,
    username: Any = None,
    avatar_id: Any = None,
) -> dict[str, Any]:
    payload: dict[str, Any] = {"name": normalize_display_name(value)}
    if username is not None:
        payload["username"] = username
    if avatar_id is not None:
        payload["avatarId"] = avatar_id
    return update_user_profile(database, user_id, payload)


def _hash_session_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def create_session(database: sqlite3.Connection, user_id: str, now_ms: int | None = None) -> dict[str, Any]:
    token = base64.urlsafe_b64encode(secrets.token_bytes(32)).rstrip(b"=").decode("ascii")
    created_at = now_ms if now_ms is not None else _now_ms()
    expires_at = created_at + SESSION_TTL_MS
    with DB_LOCK:
        database.execute(
            """
            INSERT INTO store_sessions (session_hash, user_id, created_at, expires_at)
            VALUES (?, ?, ?, ?)
            """,
            (_hash_session_token(token), user_id, created_at, expires_at),
        )
        database.commit()
    return {"token": token, "expiresAt": expires_at}


def find_session_user(
    database: sqlite3.Connection, token: str, now_ms: int | None = None
) -> dict[str, Any] | None:
    if not token:
        return None
    current_ms = now_ms if now_ms is not None else _now_ms()
    session_hash = _hash_session_token(token)
    with DB_LOCK:
        row = database.execute(
            """
            SELECT u.user_id, u.email, u.username, u.display_name, u.avatar_id, u.created_at,
                   u.phone, u.address_line, u.area, u.pincode, s.expires_at
            FROM store_sessions AS s
            JOIN users AS u ON u.user_id = s.user_id
            WHERE s.session_hash = ?
            """,
            (session_hash,),
        ).fetchone()
        if not row:
            return None
        if row[10] <= current_ms:
            database.execute("DELETE FROM store_sessions WHERE session_hash = ?", (session_hash,))
            database.commit()
            return None
    return _to_public_user(
        row[0],
        row[1],
        row[3],
        row[5],
        row[2],
        row[4],
        phone=row[6],
        address_line=row[7],
        area=row[8],
        pincode=row[9],
    )


def revoke_session(database: sqlite3.Connection, token: str) -> None:
    if not token:
        return
    with DB_LOCK:
        database.execute("DELETE FROM store_sessions WHERE session_hash = ?", (_hash_session_token(token),))
        database.commit()


def normalize_cart_lines(lines: Any) -> dict[str, int]:
    if not isinstance(lines, list) or len(lines) > 60:
        raise StoreError("Cart items must be a list of up to 60 variants.")

    quantities: dict[str, int] = {}
    for line in lines:
        if not isinstance(line, dict):
            raise StoreError("Each cart item needs a valid variant and quantity from 1 to 20.")
        variant_id = line.get("variantId")
        qty = line.get("quantity")
        if (
            not isinstance(variant_id, str)
            or not variant_id
            or isinstance(qty, bool)
            or not isinstance(qty, int)
            or qty < 1
            or qty > 20
        ):
            raise StoreError("Each cart item needs a valid variant and quantity from 1 to 20.")
        new_qty = quantities.get(variant_id, 0) + qty
        if new_qty > 20:
            raise StoreError("A cart item cannot exceed 20 units.", 409)
        quantities[variant_id] = new_qty
    return quantities


def validate_cart_lines(database: sqlite3.Connection, quantities: dict[str, int]) -> list[dict[str, Any]]:
    items: list[dict[str, Any]] = []
    with DB_LOCK:
        for variant_id, quantity in quantities.items():
            row = database.execute(
                """
                SELECT v.variant_id, v.product_id, p.name, v.size_label, v.quantity_ml,
                       v.price_inr, v.stock_qty
                FROM variants AS v
                JOIN products AS p ON p.product_id = v.product_id
                WHERE v.variant_id = ? AND v.is_demo = 1 AND p.is_demo = 1
                """,
                (variant_id,),
            ).fetchone()
            if not row:
                raise StoreError("One or more cart items are no longer available.")
            if quantity > row[6]:
                raise StoreError(f"Only {row[6]} of {row[2]} are currently available.", 409)
            items.append(
                {
                    "variantId": row[0],
                    "productId": row[1],
                    "name": row[2],
                    "sizeLabel": row[3],
                    "quantityMl": row[4],
                    "unitPriceInr": row[5],
                    "quantity": quantity,
                    "stockQty": row[6],
                }
            )
    return items


def get_cart(database: sqlite3.Connection, user_id: str) -> dict[str, Any]:
    with DB_LOCK:
        rows = database.execute(
            """
            SELECT v.variant_id, v.product_id, p.name,
                   v.size_label, v.quantity_ml,
                   v.price_inr, ci.quantity, v.stock_qty
            FROM cart_items AS ci
            JOIN variants AS v ON v.variant_id = ci.variant_id
            JOIN products AS p ON p.product_id = v.product_id
            WHERE ci.user_id = ? AND v.is_demo = 1 AND p.is_demo = 1
            ORDER BY ci.updated_at, p.name
            """,
            (user_id,),
        ).fetchall()
    items = [
        {
            "variantId": r[0],
            "productId": r[1],
            "name": r[2],
            "sizeLabel": r[3],
            "quantityMl": r[4],
            "unitPriceInr": r[5],
            "quantity": r[6],
            "stockQty": r[7],
        }
        for r in rows
    ]
    total_inr = sum(item["unitPriceInr"] * item["quantity"] for item in items)
    return {"items": items, "totalInr": total_inr}


def replace_cart(database: sqlite3.Connection, user_id: str, lines: Any) -> dict[str, Any]:
    quantities = normalize_cart_lines(lines)
    updated_at = _now_iso()
    with DB_LOCK:
        database.execute("BEGIN IMMEDIATE")
        try:
            items = validate_cart_lines(database, quantities)
            database.execute("DELETE FROM cart_items WHERE user_id = ?", (user_id,))
            for item in items:
                database.execute(
                    """
                    INSERT INTO cart_items (user_id, variant_id, quantity, updated_at)
                    VALUES (?, ?, ?, ?)
                    """,
                    (user_id, item["variantId"], item["quantity"], updated_at),
                )
            database.commit()
        except Exception:
            database.rollback()
            raise
        return get_cart(database, user_id)


def merge_cart(database: sqlite3.Connection, user_id: str, lines: Any) -> dict[str, Any]:
    incoming = normalize_cart_lines(lines)
    with DB_LOCK:
        database.execute("BEGIN IMMEDIATE")
        try:
            existing = database.execute(
                "SELECT variant_id, quantity FROM cart_items WHERE user_id = ?",
                (user_id,),
            ).fetchall()
            quantities = {row[0]: row[1] for row in existing}
            for variant_id, qty in incoming.items():
                merged_qty = quantities.get(variant_id, 0) + qty
                if merged_qty > 20:
                    raise StoreError("A merged cart item cannot exceed 20 units.", 409)
                quantities[variant_id] = merged_qty

            items = validate_cart_lines(database, quantities)
            updated_at = _now_iso()
            database.execute("DELETE FROM cart_items WHERE user_id = ?", (user_id,))
            for item in items:
                database.execute(
                    """
                    INSERT INTO cart_items (user_id, variant_id, quantity, updated_at)
                    VALUES (?, ?, ?, ?)
                    """,
                    (user_id, item["variantId"], item["quantity"], updated_at),
                )
            database.commit()
        except Exception:
            database.rollback()
            raise
        return get_cart(database, user_id)


def normalize_phone(value: Any) -> str:
    """Validate and normalize an Indian 10-digit mobile number."""
    if not isinstance(value, str):
        raise StoreError("Enter a valid 10-digit mobile number.")
    cleaned = re.sub(r"[\s-]+", "", value.strip())
    if cleaned.startswith("+91") and len(cleaned) == 13:
        cleaned = cleaned[3:]
    elif cleaned.startswith("91") and len(cleaned) == 12:
        cleaned = cleaned[2:]
    if not PHONE_RE.fullmatch(cleaned):
        raise StoreError("Enter a valid 10-digit mobile number.")
    return cleaned


def normalize_payment_method(value: Any = None) -> str:
    if value is None or value == "":
        return "upi"
    if not isinstance(value, str):
        raise StoreError("Choose a valid payment method (UPI, Card, or Cash on Delivery).")
    method = value.strip().lower()
    if method not in VALID_PAYMENT_METHODS:
        raise StoreError("Choose a valid payment method (UPI, Card, or Cash on Delivery).")
    return method


def luhn_check(digits: str) -> bool:
    """Validate an ASCII digit string using the Luhn mod-10 checksum."""
    if not isinstance(digits, str) or not re.fullmatch(r"[0-9]+", digits):
        return False
    total = 0
    for idx, ch in enumerate(reversed(digits)):
        val = int(ch)
        if idx % 2 == 1:
            val *= 2
            if val > 9:
                val -= 9
        total += val
    return total % 10 == 0


def validate_payment_details(
    method: str,
    payment_details: dict[str, Any] | None,
    now: datetime | None = None,
) -> None:
    """Validate payment details for the selected method without storing or logging secrets."""
    if not isinstance(method, str) or method.strip().lower() not in VALID_PAYMENT_METHODS:
        raise StoreError("Choose a valid payment method (UPI, Card, or Cash on Delivery).")
    normalized_method = method.strip().lower()

    if payment_details is None:
        details: dict[str, Any] = {}
    elif isinstance(payment_details, dict):
        details = payment_details
    else:
        raise StoreError("Enter valid payment details for the selected payment method.")

    if normalized_method == "upi":
        raw_upi = details.get("upiId")
        upi_id = raw_upi.strip() if isinstance(raw_upi, str) else ""
        if not UPI_ID_RE.fullmatch(upi_id):
            raise StoreError("Enter a valid UPI ID (e.g. name@okaxis).")
        return

    if normalized_method == "cod":
        if details.get("codConfirmed") is not True:
            raise StoreError("Confirm Cash on Delivery before placing your order.")
        return

    raw_number = details.get("cardNumber")
    if not isinstance(raw_number, str):
        raise StoreError("Enter a valid 13–19 digit card number.")
    digits = re.sub(r"[\s-]+", "", raw_number)
    if not CARD_NUMBER_RE.fullmatch(digits) or not luhn_check(digits):
        raise StoreError("Enter a valid card number.")

    raw_expiry = details.get("cardExpiry")
    if not isinstance(raw_expiry, str):
        raise StoreError("Enter a valid card expiry date (MM/YY).")
    expiry_match = CARD_EXPIRY_RE.fullmatch(raw_expiry.strip())
    if not expiry_match:
        raise StoreError("Enter a valid card expiry date (MM/YY).")

    exp_month = int(expiry_match.group(1))
    exp_year = 2000 + int(expiry_match.group(2))
    current = _parse_dt(now) if now is not None else datetime.now(timezone.utc)
    if (exp_year, exp_month) < (current.year, current.month):
        raise StoreError("Card has expired. Enter a valid future expiry date (MM/YY).")
    if exp_year > current.year + 20:
        raise StoreError("Enter a valid card expiry date within the next 20 years (MM/YY).")

    raw_cvv = details.get("cardCvv")
    cvv = raw_cvv.strip() if isinstance(raw_cvv, str) else ""
    if not CARD_CVV_RE.fullmatch(cvv):
        raise StoreError("Enter a valid 3 or 4 digit CVV.")


def _can_cancel_order(
    status: str,
    created_at: datetime | str,
    now: datetime | None = None,
    otp_verified: bool = False,
) -> bool:
    if status != "demo_confirmed" or otp_verified:
        return False
    placed_at = _parse_dt(created_at)
    current_time = _parse_dt(now) if now is not None else datetime.now(timezone.utc)
    return (current_time - placed_at).total_seconds() <= CANCEL_WINDOW_SECONDS


def _fetch_order_items(database: sqlite3.Connection, order_id: str) -> list[dict[str, Any]]:
    item_rows = database.execute(
        """
        SELECT product_name, size_label, quantity, unit_price_inr, line_total_inr
        FROM order_items
        WHERE order_id = ?
        ORDER BY order_item_id
        """,
        (order_id,),
    ).fetchall()
    return [
        {
            "name": ir[0],
            "sizeLabel": ir[1],
            "quantity": ir[2],
            "unitPriceInr": ir[3],
            "lineTotalInr": ir[4],
        }
        for ir in item_rows
    ]


_ORDER_SELECT_COLUMNS = (
    "order_id, status, payment_method, delivery_fee_inr, total_inr, created_at, "
    "customer_phone, delivery_address, delivery_pincode, eta_min_minutes, eta_max_minutes, "
    "delivery_otp, otp_verified, delivered_at"
)


def dispatch_delivery_otp_sms(
    phone: str,
    order_number: str,
    otp: str,
    eta_label: str,
) -> dict[str, Any]:
    """Send delivery OTP via Twilio REST API when configured, or return an SMS preview payload."""
    cleaned_phone = phone.strip() if isinstance(phone, str) else ""
    message = (
        f"FrostBite: Your Delivery OTP for {order_number} is {otp}. "
        f"Share with your rider on arrival ({eta_label})."
    )
    to_display = f"+91 {cleaned_phone}" if cleaned_phone else ""

    account_sid = os.getenv("TWILIO_ACCOUNT_SID", "").strip()
    auth_token = os.getenv("TWILIO_AUTH_TOKEN", "").strip()
    from_number = os.getenv("TWILIO_FROM_NUMBER", "").strip()

    if account_sid and auth_token and from_number and cleaned_phone:
        to_e164 = cleaned_phone if cleaned_phone.startswith("+") else f"+91{cleaned_phone}"
        payload = urllib.parse.urlencode(
            {
                "To": to_e164,
                "From": from_number,
                "Body": message,
            }
        ).encode("utf-8")
        creds = base64.b64encode(f"{account_sid}:{auth_token}".encode("utf-8")).decode("ascii")
        req = urllib.request.Request(
            f"https://api.twilio.com/2010-04-01/Accounts/{urllib.parse.quote(account_sid)}/Messages.json",
            data=payload,
            headers={
                "Authorization": f"Basic {creds}",
                "Content-Type": "application/x-www-form-urlencoded",
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=5) as resp:
                resp_data = json.loads(resp.read().decode("utf-8"))
            return {
                "sent": True,
                "channel": "twilio-sms",
                "to": to_display,
                "message": message,
                "sid": resp_data.get("sid", ""),
            }
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, ValueError) as exc:
            return {
                "sent": False,
                "channel": "twilio-sms",
                "to": to_display,
                "message": message,
                "error": str(exc),
            }

    return {
        "sent": True,
        "channel": "sms-preview",
        "to": to_display,
        "message": message,
    }


def _format_order_record(
    order_id: str,
    status: str,
    payment_method: str,
    subtotal_inr: int,
    delivery_fee_inr: int,
    total_inr: int,
    created_at: str,
    items: list[dict[str, Any]],
    customer_phone: str = "",
    delivery_address: str = "",
    delivery_pincode: str = "",
    eta_min_minutes: int = 15,
    eta_max_minutes: int = 20,
    delivery_otp: str = "",
    otp_verified: bool = False,
    delivered_at: str = "",
    now: datetime | None = None,
) -> dict[str, Any]:
    verified = bool(otp_verified)
    eta = calculate_delivery_eta(delivery_pincode)
    eta_min = int(eta_min_minutes or eta["minMinutes"])
    eta_max = int(eta_max_minutes or eta["maxMinutes"])
    return {
        "orderId": order_id,
        "orderNumber": f"FB-{order_id[:8].upper()}",
        "status": status,
        "paymentMethod": payment_method or "upi",
        "customerPhone": customer_phone or "",
        "deliveryAddress": delivery_address or "",
        "deliveryPincode": delivery_pincode or "",
        "etaMinMinutes": eta_min,
        "etaMaxMinutes": eta_max,
        "etaZone": eta["zone"],
        "deliveryOtp": delivery_otp or "",
        "otpVerified": verified,
        "deliveredAt": delivered_at or "",
        "subtotalInr": subtotal_inr,
        "deliveryFeeInr": delivery_fee_inr,
        "totalInr": total_inr,
        "createdAt": created_at,
        "canCancel": _can_cancel_order(status, created_at, now=now, otp_verified=verified),
        "items": items,
        "tracking": get_order_tracking(
            created_at,
            now=now,
            status=status,
            otp_verified=verified,
            delivered_at=delivered_at or None,
            eta_min=eta_min,
            eta_max=eta_max,
        ),
    }


def _format_order_row(
    database: sqlite3.Connection,
    row: tuple[Any, ...],
    now: datetime | None = None,
) -> dict[str, Any]:
    (
        order_id,
        status,
        payment_method,
        delivery_fee_inr,
        total_inr,
        created_at,
        customer_phone,
        delivery_address,
        delivery_pincode,
        eta_min_minutes,
        eta_max_minutes,
        delivery_otp,
        otp_verified,
        delivered_at,
    ) = row
    delivery_fee = int(delivery_fee_inr or 0)
    total = int(total_inr)
    subtotal_inr = max(0, total - delivery_fee)
    items = _fetch_order_items(database, order_id)
    return _format_order_record(
        order_id=order_id,
        status=status,
        payment_method=payment_method or "upi",
        subtotal_inr=subtotal_inr,
        delivery_fee_inr=delivery_fee,
        total_inr=total,
        created_at=created_at,
        items=items,
        customer_phone=customer_phone or "",
        delivery_address=delivery_address or "",
        delivery_pincode=delivery_pincode or "",
        eta_min_minutes=int(eta_min_minutes or 15),
        eta_max_minutes=int(eta_max_minutes or 20),
        delivery_otp=delivery_otp or "",
        otp_verified=bool(otp_verified),
        delivered_at=delivered_at or "",
        now=now,
    )


def create_order(
    database: sqlite3.Connection,
    user_id: str,
    payment_method: Any = "upi",
    payment_details: dict[str, Any] | None = None,
    customer_phone: Any = None,
    delivery_address: Any = None,
    delivery_pincode: Any = None,
) -> dict[str, Any]:
    method = normalize_payment_method(payment_method)
    validate_payment_details(method, payment_details)
    details_dict = payment_details if isinstance(payment_details, dict) else {}
    phone_raw = customer_phone if customer_phone is not None else details_dict.get("customerPhone")
    address_raw = delivery_address if delivery_address is not None else details_dict.get("deliveryAddress")
    pincode_raw = delivery_pincode if delivery_pincode is not None else details_dict.get("deliveryPincode")

    provided_phone = normalize_phone(phone_raw) if phone_raw is not None else None
    provided_address = normalize_address_line(address_raw) if address_raw is not None else None
    provided_pincode = normalize_pincode(pincode_raw) if pincode_raw is not None else None
    delivery_otp = f"{secrets.randbelow(9000) + 1000}"

    with DB_LOCK:
        database.execute("BEGIN IMMEDIATE")
        try:
            current_cart = get_cart(database, user_id)
            if not current_cart["items"]:
                raise StoreError("Add at least one flavour before placing an order.", 409)

            user_row = database.execute(
                "SELECT phone, address_line, pincode FROM users WHERE user_id = ?",
                (user_id,),
            ).fetchone()
            saved_phone, saved_address, saved_pincode = user_row if user_row else ("", "", "")

            final_phone = provided_phone if provided_phone is not None else (saved_phone or "")
            final_address = provided_address if provided_address is not None else (saved_address or "")
            final_pincode = provided_pincode if provided_pincode is not None else (saved_pincode or "")

            eta = calculate_delivery_eta(final_pincode)
            eta_min_minutes = int(eta["minMinutes"])
            eta_max_minutes = int(eta["maxMinutes"])

            user_updates: list[str] = []
            user_params: list[Any] = []
            if provided_phone and not saved_phone:
                user_updates.append("phone = ?")
                user_params.append(provided_phone)
            if provided_address is not None and provided_address != (saved_address or ""):
                user_updates.append("address_line = ?")
                user_params.append(provided_address)
            if provided_pincode is not None and provided_pincode != (saved_pincode or ""):
                user_updates.append("pincode = ?")
                user_params.append(provided_pincode)
            if user_updates:
                user_params.append(user_id)
                database.execute(f"UPDATE users SET {', '.join(user_updates)} WHERE user_id = ?", user_params)

            quantities = {item["variantId"]: item["quantity"] for item in current_cart["items"]}
            items = validate_cart_lines(database, quantities)
            subtotal_inr = sum(item["unitPriceInr"] * item["quantity"] for item in items)
            delivery_fee_inr = 0 if subtotal_inr >= FREE_DELIVERY_THRESHOLD_INR else DELIVERY_FEE_INR
            total_inr = subtotal_inr + delivery_fee_inr
            order_id = str(uuid.uuid4())
            created_at = _now_iso()

            database.execute(
                """
                INSERT INTO orders (
                    order_id, user_id, status, payment_method, delivery_fee_inr, total_inr,
                    customer_phone, delivery_address, delivery_pincode, eta_min_minutes, eta_max_minutes,
                    delivery_otp, otp_verified, delivered_at, created_at
                )
                VALUES (?, ?, 'demo_confirmed', ?, ?, ?, ?, ?, ?, ?, ?, ?, 0, '', ?)
                """,
                (
                    order_id,
                    user_id,
                    method,
                    delivery_fee_inr,
                    total_inr,
                    final_phone,
                    final_address,
                    final_pincode,
                    eta_min_minutes,
                    eta_max_minutes,
                    delivery_otp,
                    created_at,
                ),
            )
            for item in items:
                cur = database.execute(
                    """
                    UPDATE variants
                    SET stock_qty = stock_qty - ?
                    WHERE variant_id = ? AND stock_qty >= ? AND is_demo = 1
                    """,
                    (item["quantity"], item["variantId"], item["quantity"]),
                )
                if cur.rowcount == 0:
                    raise StoreError(f"Only {item['stockQty']} of {item['name']} are currently available.", 409)
                item["stockQty"] = item["stockQty"] - item["quantity"]
                database.execute(
                    """
                    INSERT INTO order_items (
                        order_id, product_id, variant_id, product_name, size_label,
                        quantity, unit_price_inr, line_total_inr
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        order_id,
                        item["productId"],
                        item["variantId"],
                        item["name"],
                        item["sizeLabel"],
                        item["quantity"],
                        item["unitPriceInr"],
                        item["unitPriceInr"] * item["quantity"],
                    ),
                )
            database.execute("DELETE FROM cart_items WHERE user_id = ?", (user_id,))
            database.commit()

            return _format_order_record(
                order_id=order_id,
                status="demo_confirmed",
                payment_method=method,
                subtotal_inr=subtotal_inr,
                delivery_fee_inr=delivery_fee_inr,
                total_inr=total_inr,
                created_at=created_at,
                items=items,
                customer_phone=final_phone,
                delivery_address=final_address,
                delivery_pincode=final_pincode,
                eta_min_minutes=eta_min_minutes,
                eta_max_minutes=eta_max_minutes,
                delivery_otp=delivery_otp,
                otp_verified=False,
                delivered_at="",
            )
        except Exception:
            database.rollback()
            raise


def cancel_order(
    database: sqlite3.Connection,
    user_id: str,
    order_id: str,
    now: datetime | None = None,
) -> dict[str, Any]:
    """Cancel an order within 2 minutes of placement and restore variant stock atomically."""
    if not isinstance(order_id, str) or not order_id.strip():
        raise StoreError("Order not found for your account.", 409)

    current_time = _parse_dt(now) if now is not None else datetime.now(timezone.utc)
    with DB_LOCK:
        database.execute("BEGIN IMMEDIATE")
        try:
            row = database.execute(
                f"""
                SELECT {_ORDER_SELECT_COLUMNS}
                FROM orders
                WHERE order_id = ? AND user_id = ?
                """,
                (order_id, user_id),
            ).fetchone()
            if not row:
                raise StoreError("Order not found for your account.", 409)

            (
                _,
                status,
                payment_method,
                delivery_fee_inr,
                total_inr,
                created_at,
                customer_phone,
                delivery_address,
                delivery_pincode,
                eta_min_minutes,
                eta_max_minutes,
                delivery_otp,
                otp_verified,
                delivered_at,
            ) = row
            if status != "demo_confirmed":
                raise StoreError("This order has already been cancelled.", 409)
            if otp_verified:
                raise StoreError("Delivered orders cannot be cancelled.", 409)

            placed_at = _parse_dt(created_at)
            if (current_time - placed_at).total_seconds() > CANCEL_WINDOW_SECONDS:
                raise StoreError(
                    "Cancellation window expired. Orders can only be cancelled within 2 minutes of placing.",
                    409,
                )

            stock_rows = database.execute(
                """
                SELECT variant_id, quantity
                FROM order_items
                WHERE order_id = ?
                ORDER BY order_item_id
                """,
                (order_id,),
            ).fetchall()

            cur = database.execute(
                """
                UPDATE orders
                SET status = 'cancelled'
                WHERE order_id = ? AND user_id = ? AND status = 'demo_confirmed' AND otp_verified = 0
                """,
                (order_id, user_id),
            )
            if cur.rowcount == 0:
                raise StoreError("This order has already been cancelled.", 409)

            for variant_id, quantity in stock_rows:
                database.execute(
                    """
                    UPDATE variants
                    SET stock_qty = stock_qty + ?
                    WHERE variant_id = ?
                    """,
                    (quantity, variant_id),
                )

            database.commit()

            return _format_order_row(
                database,
                (
                    order_id,
                    "cancelled",
                    payment_method,
                    delivery_fee_inr,
                    total_inr,
                    created_at,
                    customer_phone,
                    delivery_address,
                    delivery_pincode,
                    eta_min_minutes,
                    eta_max_minutes,
                    delivery_otp,
                    otp_verified,
                    delivered_at,
                ),
                now=current_time,
            )
        except Exception:
            database.rollback()
            raise


def verify_delivery_otp(
    database: sqlite3.Connection,
    order_number: Any,
    phone: Any,
    otp: Any,
) -> dict[str, Any]:
    """Verify the customer's 4-digit delivery OTP and mark the order delivered."""
    if not isinstance(order_number, str):
        raise StoreError("Enter a valid order number (e.g. FB-XXXXXXXX).")
    normalized_order_number = order_number.strip().upper()
    if not ORDER_NUMBER_RE.fullmatch(normalized_order_number):
        raise StoreError("Enter a valid order number (e.g. FB-XXXXXXXX).")

    normalized_phone = normalize_phone(phone)

    if not isinstance(otp, str):
        raise StoreError("Enter a valid 4-digit delivery OTP.")
    normalized_otp = otp.strip()
    if not OTP_RE.fullmatch(normalized_otp):
        raise StoreError("Enter a valid 4-digit delivery OTP.")

    with DB_LOCK:
        database.execute("BEGIN IMMEDIATE")
        try:
            row = database.execute(
                f"""
                SELECT {_ORDER_SELECT_COLUMNS}
                FROM orders
                WHERE UPPER('FB-' || substr(order_id, 1, 8)) = ?
                ORDER BY created_at DESC
                LIMIT 1
                """,
                (normalized_order_number,),
            ).fetchone()
            if not row:
                raise StoreError("No order found matching that order number.", 404)

            (
                order_id,
                status,
                payment_method,
                delivery_fee_inr,
                total_inr,
                created_at,
                stored_phone,
                delivery_address,
                delivery_pincode,
                eta_min_minutes,
                eta_max_minutes,
                stored_otp,
                otp_verified,
                delivered_at,
            ) = row

            if status == "cancelled":
                raise StoreError("This order was cancelled and cannot be marked delivered.", 409)

            if stored_phone and not hmac.compare_digest(stored_phone, normalized_phone):
                raise StoreError("Mobile number does not match this order.", 400)

            if not stored_otp or not hmac.compare_digest(stored_otp, normalized_otp):
                raise StoreError("Incorrect 4-digit delivery OTP.", 400)

            verified_at = delivered_at or _now_iso()
            if not otp_verified:
                database.execute(
                    """
                    UPDATE orders
                    SET otp_verified = 1, delivered_at = ?
                    WHERE order_id = ?
                    """,
                    (verified_at, order_id),
                )
            database.commit()

            return _format_order_row(
                database,
                (
                    order_id,
                    status,
                    payment_method,
                    delivery_fee_inr,
                    total_inr,
                    created_at,
                    stored_phone,
                    delivery_address,
                    delivery_pincode,
                    eta_min_minutes,
                    eta_max_minutes,
                    stored_otp,
                    1,
                    verified_at,
                ),
            )
        except Exception:
            database.rollback()
            raise


def list_orders(
    database: sqlite3.Connection,
    user_id: str,
    now: datetime | None = None,
) -> list[dict[str, Any]]:
    with DB_LOCK:
        orders = database.execute(
            f"""
            SELECT {_ORDER_SELECT_COLUMNS}
            FROM orders
            WHERE user_id = ?
            ORDER BY created_at DESC
            LIMIT 20
            """,
            (user_id,),
        ).fetchall()
        return [_format_order_row(database, row, now=now) for row in orders]
