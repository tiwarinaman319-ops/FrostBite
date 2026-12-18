from __future__ import annotations

import asyncio
import json
import os
import re
import secrets
import shutil
import sqlite3
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

from dotenv import load_dotenv
from fastapi import FastAPI, Request, Response
from fastapi.responses import FileResponse, JSONResponse, RedirectResponse
import uvicorn

from backend.ai_engine import recommend_products
from backend.catalog import InputError, load_categories, query_catalog
from backend.store import (
    DB_LOCK,
    SESSION_TTL_MS,
    StoreError,
    authenticate_user,
    cancel_order,
    create_order,
    create_session,
    dispatch_delivery_otp_sms,
    find_or_create_google_user,
    find_session_user,
    get_cart,
    initialize_store,
    list_orders,
    merge_cart,
    register_user,
    replace_cart,
    revoke_session,
    update_user_profile,
    verify_delivery_otp,
)

PROJECT_ROOT = Path(__file__).resolve().parent.parent
FRONTEND_DIR = PROJECT_ROOT / "frontend"
DATABASE_PATH = PROJECT_ROOT / "database" / "frostbite_demo.db"

load_dotenv(PROJECT_ROOT / ".env")

SESSION_COOKIE = "frostbite_session"
AUTH_WINDOW_SEC = 15 * 60
AUTH_MAX_ATTEMPTS = 10

MIME_TYPES = {
    ".css": "text/css; charset=utf-8",
    ".html": "text/html; charset=utf-8",
    ".js": "text/javascript; charset=utf-8",
    ".jpg": "image/jpeg",
    ".mp4": "video/mp4",
    ".png": "image/png",
    ".webp": "image/webp",
}

ROOT_FILES = {
    "/": "index.html",
    "/index.html": "index.html",
    "/login.html": "login.html",
    "/search.html": "search.html",
    "/product.html": "search.html",
    "/orders.html": "orders.html",
    "/delivery.html": "delivery.html",
    "/style.css": "style.css",
    "/dist/style.js": "dist/style.js",
}

ASSET_RE = re.compile(r"^/assets/([a-zA-Z0-9][a-zA-Z0-9._-]*(?:/[a-zA-Z0-9][a-zA-Z0-9._-]*)*)$")


def _is_https_request(request: Request) -> bool:
    forwarded_proto = request.headers.get("x-forwarded-proto")
    proto_value = forwarded_proto.split(",")[0].strip().lower() if isinstance(forwarded_proto, str) else ""
    url = getattr(request, "url", None)
    return (
        os.getenv("ENV") == "production"
        or os.getenv("NODE_ENV") == "production"
        or proto_value == "https"
        or getattr(url, "scheme", None) == "https"
    )


def create_app(db_path: Path = DATABASE_PATH) -> FastAPI:
    if not db_path.exists():
        raise FileNotFoundError(f"Database not found at {db_path}. Run 'python database/seed_demo.py' first.")

    if os.getenv("VERCEL") and db_path == DATABASE_PATH:
        tmp_db = Path("/tmp/frostbite_demo.db")
        if not tmp_db.exists():
            shutil.copy2(db_path, tmp_db)
        db_path = tmp_db

    database = sqlite3.connect(db_path, check_same_thread=False)
    with DB_LOCK:
        database.execute("PRAGMA busy_timeout = 5000")
        database.execute("PRAGMA journal_mode = WAL")
        database.execute("PRAGMA synchronous = NORMAL")
        initialize_store(database)
    auth_attempts: dict[str, tuple[float, int]] = {}
    auth_lock = threading.Lock()

    app = FastAPI(title="FrostBite Creamery API", docs_url=None, redoc_url=None)
    app.state.db = database
    app.state.db_lock = DB_LOCK

    def json_response(status_code: int, payload: Any) -> JSONResponse:
        return JSONResponse(
            status_code=status_code,
            content=payload,
            headers={
                "cache-control": "no-store",
                "x-content-type-options": "nosniff",
            },
        )

    def _set_session_cookie(response: Response, token: str, max_age_sec: int, request: Request) -> None:
        response.set_cookie(
            key=SESSION_COOKIE,
            value=token,
            httponly=True,
            samesite="lax",
            path="/",
            max_age=max_age_sec,
            secure=_is_https_request(request),
        )

    def _clear_session_cookie(response: Response, request: Request) -> None:
        _set_session_cookie(response, "", 0, request)

    def _get_optional_user(token: str) -> dict[str, Any] | None:
        return find_session_user(database, token)

    def _get_signed_in_user(token: str) -> dict[str, Any]:
        user = _get_optional_user(token)
        if not user:
            raise StoreError("Sign in to continue.", 401)
        return user

    def _check_same_origin(request: Request) -> None:
        origin = request.headers.get("origin")
        if not origin:
            return
        parsed = urlparse(origin)
        if not parsed.netloc:
            raise StoreError("Request origin is invalid.", 403)
        host = (request.headers.get("host") or "").lower()
        if parsed.netloc.lower() != host:
            raise StoreError("Cross-origin requests are not allowed.", 403)

    def _check_rate_limit(request: Request, action: str) -> None:
        client_ip = request.client.host if request.client else "unknown"
        key = f"{action}:{client_ip}"
        now = time.monotonic()
        with auth_lock:
            entry = auth_attempts.get(key)
            if not entry or (now - entry[0]) >= AUTH_WINDOW_SEC:
                auth_attempts[key] = (now, 1)
                return
            if entry[1] >= AUTH_MAX_ATTEMPTS:
                raise StoreError("Too many attempts. Please wait a few minutes and try again.", 429)
            auth_attempts[key] = (entry[0], entry[1] + 1)

    async def _read_json_body(request: Request) -> Any:
        content_type = (request.headers.get("content-type") or "").split(";")[0].strip()
        if content_type != "application/json":
            raise StoreError("Send request data as JSON.", 415)
        raw = await request.body()
        if len(raw) > 16_384:
            raise StoreError("Request body is too large.", 413)
        try:
            return json.loads(raw.decode("utf-8"))
        except Exception as exc:
            raise StoreError("Request body must be valid JSON.") from exc

    @app.exception_handler(StoreError)
    async def handle_store_error(_request: Request, exc: StoreError) -> JSONResponse:
        return json_response(exc.status_code, {"error": str(exc)})

    @app.exception_handler(InputError)
    async def handle_input_error(_request: Request, exc: InputError) -> JSONResponse:
        return json_response(exc.status_code, {"error": str(exc)})

    @app.get("/api/health")
    async def api_health() -> JSONResponse:
        def _read_health() -> int:
            with DB_LOCK:
                return int(database.execute("SELECT COUNT(*) FROM products").fetchone()[0])

        count = await asyncio.to_thread(_read_health)
        return json_response(
            200,
            {
                "status": "ok",
                "database": "connected",
                "productCount": count,
                "authProvider": "local",
                "orderTracking": "live",
                "firestore": "not-configured",
            },
        )

    @app.get("/api/config")
    def api_config() -> JSONResponse:
        google_enabled = bool(os.getenv("GOOGLE_CLIENT_ID") and os.getenv("GOOGLE_CLIENT_SECRET"))
        return json_response(
            200,
            {
                "authProvider": "local",
                "orderTracking": "live",
                "googleOAuthEnabled": google_enabled,
            },
        )

    @app.get("/api/auth/google")
    def api_auth_google(request: Request) -> Response:
        client_id = os.getenv("GOOGLE_CLIENT_ID", "").strip()
        client_secret = os.getenv("GOOGLE_CLIENT_SECRET", "").strip()
        if not client_id or not client_secret:
            return RedirectResponse(url="/login.html?google_setup=1", status_code=302)

        state = secrets.token_urlsafe(24)
        base_url = str(request.base_url).rstrip("/")
        redirect_uri = f"{base_url}/api/auth/google/callback"
        params = urllib.parse.urlencode(
            {
                "client_id": client_id,
                "redirect_uri": redirect_uri,
                "response_type": "code",
                "scope": "openid email profile",
                "state": state,
                "access_type": "online",
                "prompt": "select_account",
            }
        )
        resp = RedirectResponse(url=f"https://accounts.google.com/o/oauth2/v2/auth?{params}", status_code=302)
        resp.set_cookie(
            key="frostbite_oauth_state",
            value=state,
            httponly=True,
            samesite="lax",
            path="/",
            max_age=600,
            secure=_is_https_request(request),
        )
        return resp

    @app.get("/api/auth/google/callback")
    def api_auth_google_callback(request: Request, code: str = "", state: str = "", error: str = "") -> Response:
        if error:
            return RedirectResponse(url="/login.html?google_error=cancelled", status_code=302)

        expected_state = request.cookies.get("frostbite_oauth_state", "")
        if not expected_state or not state or state != expected_state:
            return RedirectResponse(url="/login.html?google_error=state", status_code=302)

        client_id = os.getenv("GOOGLE_CLIENT_ID", "").strip()
        client_secret = os.getenv("GOOGLE_CLIENT_SECRET", "").strip()
        if not client_id or not client_secret or not code:
            return RedirectResponse(url="/login.html?google_setup=1", status_code=302)

        base_url = str(request.base_url).rstrip("/")
        redirect_uri = f"{base_url}/api/auth/google/callback"
        token_payload = urllib.parse.urlencode(
            {
                "code": code,
                "client_id": client_id,
                "client_secret": client_secret,
                "redirect_uri": redirect_uri,
                "grant_type": "authorization_code",
            }
        ).encode("utf-8")

        try:
            token_req = urllib.request.Request(
                "https://oauth2.googleapis.com/token",
                data=token_payload,
                headers={"Content-Type": "application/x-www-form-urlencoded"},
                method="POST",
            )
            with urllib.request.urlopen(token_req, timeout=10) as token_resp:
                token_data = json.loads(token_resp.read().decode("utf-8"))
            access_token = token_data.get("access_token", "")
            if not access_token:
                return RedirectResponse(url="/login.html?google_error=token", status_code=302)

            info_req = urllib.request.Request(
                "https://openidconnect.googleapis.com/v1/userinfo",
                headers={"Authorization": f"Bearer {access_token}"},
            )
            with urllib.request.urlopen(info_req, timeout=10) as info_resp:
                profile = json.loads(info_resp.read().decode("utf-8"))
        except Exception:
            return RedirectResponse(url="/login.html?google_error=network", status_code=302)

        email = profile.get("email", "")
        name = profile.get("name", "")
        if not email:
            return RedirectResponse(url="/login.html?google_error=email", status_code=302)

        user = find_or_create_google_user(database, email, name)
        session = create_session(database, user["id"])
        resp = RedirectResponse(url="/", status_code=302)
        resp.delete_cookie(
            "frostbite_oauth_state",
            path="/",
            httponly=True,
            samesite="lax",
            secure=_is_https_request(request),
        )
        _set_session_cookie(resp, session["token"], SESSION_TTL_MS // 1000, request)
        return resp

    @app.get("/api/categories")
    async def api_categories() -> JSONResponse:
        def _read_categories() -> list[dict[str, str]]:
            with DB_LOCK:
                return load_categories(database)

        categories = await asyncio.to_thread(_read_categories)
        return json_response(200, {"categories": categories})

    @app.get("/api/products")
    async def api_products(request: Request) -> JSONResponse:
        params = dict(request.query_params)

        def _query() -> dict[str, Any]:
            with DB_LOCK:
                return query_catalog(database, params)

        payload = await asyncio.to_thread(_query)
        return json_response(200, payload)

    @app.get("/api/ai/recommend")
    async def api_ai_recommend_get(request: Request) -> JSONResponse:
        query = (request.query_params.get("query") or request.query_params.get("q") or "").strip()
        payload = await asyncio.to_thread(recommend_products, database, query)
        return json_response(200, payload)

    @app.post("/api/ai/recommend")
    async def api_ai_recommend_post(request: Request) -> JSONResponse:
        _check_same_origin(request)
        body = await _read_json_body(request)
        if not isinstance(body, dict):
            raise InputError("Request body must be a JSON object.")
        raw_query = body.get("query") if "query" in body else body.get("q")
        if raw_query is None:
            query = ""
        elif not isinstance(raw_query, str):
            raise InputError("Query must be a string.")
        else:
            query = raw_query.strip()
        payload = await asyncio.to_thread(recommend_products, database, query)
        return json_response(200, payload)

    @app.get("/api/auth/me")
    async def api_auth_me(request: Request) -> JSONResponse:
        token = request.cookies.get(SESSION_COOKIE, "")
        user = await asyncio.to_thread(_get_optional_user, token)
        return json_response(200, {"user": user})

    @app.post("/api/auth/register")
    async def api_auth_register(request: Request) -> JSONResponse:
        _check_same_origin(request)
        _check_rate_limit(request, "register")
        body = await _read_json_body(request)

        def _run() -> tuple[dict[str, str], dict[str, Any]]:
            user = register_user(database, body if isinstance(body, dict) else {})
            session = create_session(database, user["id"])
            return user, session

        user, session = await asyncio.to_thread(_run)
        resp = json_response(201, {"user": user})
        _set_session_cookie(resp, session["token"], SESSION_TTL_MS // 1000, request)
        return resp

    @app.post("/api/auth/login")
    async def api_auth_login(request: Request) -> JSONResponse:
        _check_same_origin(request)
        _check_rate_limit(request, "login")
        body = await _read_json_body(request)
        old_token = request.cookies.get(SESSION_COOKIE, "")

        def _run() -> tuple[dict[str, str], dict[str, Any]]:
            user = authenticate_user(database, body if isinstance(body, dict) else {})
            if not user:
                raise StoreError("Email, username, or password is incorrect.", 401)
            revoke_session(database, old_token)
            session = create_session(database, user["id"])
            return user, session

        user, session = await asyncio.to_thread(_run)
        resp = json_response(200, {"user": user})
        _set_session_cookie(resp, session["token"], SESSION_TTL_MS // 1000, request)
        return resp

    @app.post("/api/auth/logout")
    async def api_auth_logout(request: Request) -> JSONResponse:
        _check_same_origin(request)
        token = request.cookies.get(SESSION_COOKIE, "")
        await asyncio.to_thread(revoke_session, database, token)
        resp = json_response(200, {"ok": True})
        _clear_session_cookie(resp, request)
        return resp

    @app.post("/api/profile")
    async def api_profile(request: Request) -> JSONResponse:
        _check_same_origin(request)
        token = request.cookies.get(SESSION_COOKIE, "")
        body = await _read_json_body(request)
        payload = body if isinstance(body, dict) else {}

        def _run() -> dict[str, Any]:
            user = _get_signed_in_user(token)
            return update_user_profile(
                database,
                user["id"],
                payload,
                avatar_id=payload.get("avatarId"),
            )

        updated_user = await asyncio.to_thread(_run)
        return json_response(200, {"user": updated_user})

    @app.get("/api/cart")
    async def api_get_cart(request: Request) -> JSONResponse:
        token = request.cookies.get(SESSION_COOKIE, "")

        def _run() -> dict[str, Any]:
            user = _get_signed_in_user(token)
            return get_cart(database, user["id"])

        return json_response(200, await asyncio.to_thread(_run))

    @app.post("/api/cart")
    async def api_replace_cart(request: Request) -> JSONResponse:
        _check_same_origin(request)
        token = request.cookies.get(SESSION_COOKIE, "")
        body = await _read_json_body(request)
        items = body.get("items") if isinstance(body, dict) else None

        def _run() -> dict[str, Any]:
            user = _get_signed_in_user(token)
            return replace_cart(database, user["id"], items)

        return json_response(200, await asyncio.to_thread(_run))

    @app.post("/api/cart/merge")
    async def api_merge_cart(request: Request) -> JSONResponse:
        _check_same_origin(request)
        token = request.cookies.get(SESSION_COOKIE, "")
        body = await _read_json_body(request)
        items = body.get("items") if isinstance(body, dict) else None

        def _run() -> dict[str, Any]:
            user = _get_signed_in_user(token)
            return merge_cart(database, user["id"], items)

        return json_response(200, await asyncio.to_thread(_run))

    @app.get("/api/orders")
    async def api_list_orders(request: Request) -> JSONResponse:
        token = request.cookies.get(SESSION_COOKIE, "")

        def _run() -> list[dict[str, Any]]:
            user = _get_signed_in_user(token)
            return list_orders(database, user["id"])

        orders = await asyncio.to_thread(_run)
        return json_response(200, {"orders": orders})

    @app.post("/api/orders")
    async def api_create_order(request: Request) -> JSONResponse:
        _check_same_origin(request)
        token = request.cookies.get(SESSION_COOKIE, "")
        body = await _read_json_body(request)
        if not isinstance(body, dict):
            raise StoreError("Request body must be a JSON object.")
        payment_method = body.get("paymentMethod")
        payment_details = body.get("paymentDetails")
        customer_phone = body.get("customerPhone")
        delivery_address = body.get("deliveryAddress")
        delivery_pincode = body.get("deliveryPincode")

        def _run() -> tuple[dict[str, Any], dict[str, Any]]:
            user = _get_signed_in_user(token)
            order = create_order(
                database,
                user["id"],
                payment_method=payment_method,
                payment_details=payment_details,
                customer_phone=customer_phone,
                delivery_address=delivery_address,
                delivery_pincode=delivery_pincode,
            )
            eta_label = f"{order['etaMinMinutes']}–{order['etaMaxMinutes']} mins · {order['etaZone']}"
            sms_dispatch = dispatch_delivery_otp_sms(
                order["customerPhone"],
                order["orderNumber"],
                order["deliveryOtp"],
                eta_label,
            )
            return order, sms_dispatch

        order, sms_dispatch = await asyncio.to_thread(_run)
        return json_response(201, {"order": order, "smsDispatch": sms_dispatch})

    @app.post("/api/delivery/verify-otp")
    async def api_delivery_verify_otp(request: Request) -> JSONResponse:
        _check_same_origin(request)
        body = await _read_json_body(request)
        if not isinstance(body, dict):
            raise StoreError("Request body must be a JSON object.")
        order_number = body.get("orderNumber")
        phone = body.get("phone")
        otp = body.get("otp")

        def _run() -> dict[str, Any]:
            return verify_delivery_otp(database, order_number, phone, otp)

        order = await asyncio.to_thread(_run)
        return json_response(200, {"order": order})

    @app.post("/api/orders/{order_id}/cancel")
    async def api_cancel_order(order_id: str, request: Request) -> JSONResponse:
        _check_same_origin(request)
        token = request.cookies.get(SESSION_COOKIE, "")

        def _run() -> dict[str, Any]:
            user = _get_signed_in_user(token)
            return cancel_order(database, user["id"], order_id)

        order = await asyncio.to_thread(_run)
        return json_response(200, {"order": order})

    @app.api_route("/{full_path:path}", methods=["GET", "HEAD"])
    def serve_static(full_path: str) -> Response:
        pathname = "/" + full_path
        if pathname.startswith("/api/"):
            return json_response(404, {"error": "API endpoint not found."})

        if pathname in ROOT_FILES:
            file_path = FRONTEND_DIR / ROOT_FILES[pathname]
        else:
            match = ASSET_RE.match(pathname)
            if not match:
                return json_response(404, {"error": "Not found."})
            file_path = FRONTEND_DIR / "assets" / match.group(1)

        if not file_path.is_file():
            return json_response(404, {"error": "Not found."})

        media_type = MIME_TYPES.get(file_path.suffix.lower())
        if not media_type:
            return json_response(404, {"error": "Not found."})

        return FileResponse(
            path=file_path,
            media_type=media_type,
            headers={"cache-control": "no-cache"},
        )

    return app


app = create_app()

if __name__ == "__main__":
    host = os.getenv("HOST", "0.0.0.0" if os.getenv("PORT") else "127.0.0.1")
    port = int(os.getenv("PORT", "3000"))
    print(f"FrostBite Creamery is running at http://{host}:{port} (Python FastAPI + TypeScript frontend)")
    uvicorn.run(app, host=host, port=port)
