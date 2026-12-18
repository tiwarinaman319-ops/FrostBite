from __future__ import annotations

import json
import os
import shutil
import sqlite3
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import MagicMock, patch

from fastapi.testclient import TestClient

import backend.app as app_module
from backend.ai_engine import chunk_items, recommend_products
from backend.app import create_app
from backend.catalog import InputError, query_catalog
from backend.orders import add_business_days, calculate_delivery_eta, get_order_tracking
from backend.store import (
    VALID_AVATARS,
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
    luhn_check,
    merge_cart,
    normalize_address_line,
    normalize_avatar_id,
    normalize_phone,
    normalize_pincode,
    normalize_username,
    register_user,
    revoke_session,
    update_user_display_name,
    update_user_profile,
    validate_payment_details,
    verify_delivery_otp,
)

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
DB_SOURCE = PROJECT_ROOT / "database" / "frostbite_demo.db"
SEARCH_TESTS_PATH = PROJECT_ROOT / "database" / "search_tests.json"


class CatalogTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.db = sqlite3.connect(DB_SOURCE)
        cls.search_tests = json.loads(SEARCH_TESTS_PATH.read_text(encoding="utf-8"))["tests"]

    @classmethod
    def tearDownClass(cls) -> None:
        cls.db.close()

    def test_catalog_returns_all_products_and_variants(self) -> None:
        result = query_catalog(self.db, {"limit": "100"})
        self.assertEqual(result["total"], 72)
        vanilla = next(p for p in result["products"] if p["product_id"] == "prod-vanilla-bean")
        self.assertEqual(len(vanilla["variants"]), 3)
        self.assertEqual(vanilla["price_inr"], 149)

    def test_all_product_search_fixtures(self) -> None:
        product_cases = [item for item in self.search_tests if item.get("coverage") != "rag-faq"]
        for item in product_cases:
            result = query_catalog(self.db, {"search": item["query"], "limit": "100"})
            returned_ids = {p["product_id"] for p in result["products"]}
            missing = [pid for pid in item["expected_product_ids"] if pid not in returned_ids]
            self.assertEqual(missing, [], f"{item['test_id']} ({item['query']}) missed {missing}")

    def test_multi_word_flavour_search(self) -> None:
        for query, expected_id in [
            ("salted caramel", "prod-salted-caramel"),
            ("berry swirl", "prod-berry-swirl"),
            ("vanila bean", "prod-vanilla-bean"),
        ]:
            result = query_catalog(self.db, {"search": query, "limit": "100"})
            self.assertEqual([p["product_id"] for p in result["products"]], [expected_id])

    def test_category_and_price_filters(self) -> None:
        result = query_catalog(self.db, {"category": "fruit", "minPrice": "140", "limit": "100"})
        self.assertGreater(len(result["products"]), 0)
        self.assertTrue(
            all(p["category_id"] == "fruit" and p["price_inr"] >= 140 for p in result["products"])
        )

    def test_invalid_price_bounds(self) -> None:
        with self.assertRaises(InputError):
            query_catalog(self.db, {"minPrice": "300", "maxPrice": "100"})


class OrdersTests(unittest.TestCase):
    def test_express_minute_tracking_and_business_days(self) -> None:
        placed = "2026-12-11T10:00:00.000Z"
        next_day = add_business_days(placed, 1)
        self.assertEqual(next_day.weekday(), 0)  # Monday

        at_12m = get_order_tracking(placed, "2026-12-11T10:12:00.000Z")
        self.assertEqual(at_12m["mode"], "express")
        self.assertEqual(at_12m["status"], "out_for_delivery")
        self.assertIn("15–20 mins", at_12m["estimateLabel"])
        self.assertEqual(len(at_12m["timeline"]), 4)

        at_20m = get_order_tracking(placed, "2026-12-11T10:20:00.000Z")
        self.assertEqual(at_20m["status"], "out_for_delivery")
        self.assertFalse(at_20m["timeline"][-1]["completed"])
        self.assertIn("15–20 mins", at_20m["estimateLabel"])

        verified = get_order_tracking(
            placed,
            "2026-12-11T10:20:00.000Z",
            otp_verified=True,
            delivered_at="2026-12-11T10:17:00.000Z",
        )
        self.assertEqual(verified["status"], "delivered")
        self.assertEqual(verified["estimateLabel"], "Delivered · OTP Verified ✓")
        self.assertTrue(all(item["completed"] is True for item in verified["timeline"]))

        cancelled = get_order_tracking(placed, "2026-12-11T10:20:00.000Z", status="cancelled")
        self.assertEqual(cancelled["status"], "cancelled")
        self.assertEqual(cancelled["estimateLabel"], "Order cancelled · Stock restored")
        self.assertEqual(len(cancelled["timeline"]), 4)
        self.assertTrue(all(item["completed"] is False for item in cancelled["timeline"]))

    def test_pincode_eta_zones_and_dynamic_tracking(self) -> None:
        hub = calculate_delivery_eta("400053")
        self.assertEqual(hub["minMinutes"], 12)
        self.assertEqual(hub["maxMinutes"], 16)
        self.assertEqual(hub["zone"], "Andheri Hub Express")
        self.assertEqual(hub["pincode"], "400053")

        for hub_pin in ("400058", "400059", "400069", "400093", "400099", "400057", "400060"):
            res = calculate_delivery_eta(f" {hub_pin} ")
            self.assertEqual((res["minMinutes"], res["maxMinutes"], res["zone"]), (12, 16, "Andheri Hub Express"))

        nearby = calculate_delivery_eta("400050")
        self.assertEqual((nearby["minMinutes"], nearby["maxMinutes"], nearby["zone"]), (18, 24, "Mumbai Express"))
        nearby_outer = calculate_delivery_eta("400104")
        self.assertEqual(
            (nearby_outer["minMinutes"], nearby_outer["maxMinutes"], nearby_outer["zone"]),
            (18, 24, "Mumbai Express"),
        )

        south = calculate_delivery_eta("400001")
        self.assertEqual(
            (south["minMinutes"], south["maxMinutes"], south["zone"]),
            (25, 35, "Mumbai City Cold-Chain"),
        )

        extended = calculate_delivery_eta("110001")
        self.assertEqual(
            (extended["minMinutes"], extended["maxMinutes"], extended["zone"]),
            (40, 55, "Extended Cold-Chain"),
        )

        for default_input in (None, "", "   ", "000000", "abc"):
            default_eta = calculate_delivery_eta(default_input)
            self.assertEqual(
                (default_eta["minMinutes"], default_eta["maxMinutes"], default_eta["zone"]),
                (15, 20, "Mumbai Express"),
            )

        placed = "2026-12-11T10:00:00.000Z"
        hub_tracking = get_order_tracking(
            placed,
            "2026-12-11T10:09:00.000Z",
            eta_min=12,
            eta_max=16,
        )
        self.assertEqual(hub_tracking["estimatedDeliveryStart"], "2026-12-11T10:12:00.000Z")
        self.assertEqual(hub_tracking["estimatedDeliveryEnd"], "2026-12-11T10:16:00.000Z")
        self.assertEqual(hub_tracking["estimateLabel"], "Arriving in 12–16 mins · −18°C Dry-Ice Express")
        self.assertEqual(hub_tracking["status"], "out_for_delivery")
        self.assertEqual(hub_tracking["timeline"][1]["scheduledAt"], "2026-12-11T10:04:00.000Z")
        self.assertEqual(hub_tracking["timeline"][2]["scheduledAt"], "2026-12-11T10:09:00.000Z")
        self.assertEqual(hub_tracking["timeline"][3]["scheduledAt"], "2026-12-11T10:16:00.000Z")

        south_tracking = get_order_tracking(
            placed,
            "2026-12-11T10:10:00.000Z",
            eta_min=25,
            eta_max=35,
        )
        self.assertEqual(south_tracking["estimatedDeliveryStart"], "2026-12-11T10:25:00.000Z")
        self.assertEqual(south_tracking["estimatedDeliveryEnd"], "2026-12-11T10:35:00.000Z")
        self.assertEqual(south_tracking["estimateLabel"], "Arriving in 25–35 mins · −18°C Dry-Ice Express")
        self.assertEqual(south_tracking["status"], "preparing")
        self.assertEqual(south_tracking["timeline"][1]["scheduledAt"], "2026-12-11T10:09:00.000Z")
        self.assertEqual(south_tracking["timeline"][2]["scheduledAt"], "2026-12-11T10:19:00.000Z")
        self.assertEqual(south_tracking["timeline"][3]["scheduledAt"], "2026-12-11T10:35:00.000Z")


class StoreAndApiTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp_dir = tempfile.mkdtemp(prefix="frostbite-py-test-")
        self.db_path = Path(self.tmp_dir) / "test.db"
        shutil.copy2(DB_SOURCE, self.db_path)
        self.db = sqlite3.connect(self.db_path)
        initialize_store(self.db)

    def tearDown(self) -> None:
        self.db.close()
        shutil.rmtree(self.tmp_dir, ignore_errors=True)

    def test_auth_session_cart_and_order_flow(self) -> None:
        user = register_user(
            self.db,
            {"email": "ScoopLover@Example.com", "name": "Asha", "password": "secret-password-1"},
        )
        self.assertEqual(user["email"], "scooplover@example.com")
        self.assertEqual(user["name"], "Asha")

        authed = authenticate_user(
            self.db, {"email": "scooplover@example.com", "password": "secret-password-1"}
        )
        self.assertIsNotNone(authed)

        updated = update_user_display_name(self.db, user["id"], "Asha R.")
        self.assertEqual(updated["name"], "Asha R.")

        session = create_session(self.db, user["id"], now_ms=1_000_000)
        self.assertIsNotNone(find_session_user(self.db, session["token"], now_ms=1_000_500))
        self.assertIsNone(find_session_user(self.db, session["token"], now_ms=session["expiresAt"] + 1))

        session2 = create_session(self.db, user["id"])
        revoke_session(self.db, session2["token"])
        self.assertIsNone(find_session_user(self.db, session2["token"]))

        merged = merge_cart(self.db, user["id"], [{"variantId": "prod-vanilla-bean-regular", "quantity": 2}])
        self.assertEqual(merged["totalInr"], 298)

        order = create_order(self.db, user["id"], payment_details={"upiId": "naman@okaxis"})
        self.assertEqual(order["subtotalInr"], 298)
        self.assertEqual(order["deliveryFeeInr"], 39)
        self.assertEqual(order["totalInr"], 337)
        self.assertTrue(order["canCancel"])
        self.assertEqual(get_cart(self.db, user["id"])["items"], [])
        orders = list_orders(self.db, user["id"])
        self.assertEqual(len(orders), 1)
        self.assertEqual(orders[0]["subtotalInr"], 298)
        self.assertEqual(orders[0]["deliveryFeeInr"], 39)
        self.assertEqual(orders[0]["totalInr"], 337)
        self.assertTrue(orders[0]["canCancel"])

    def test_fastapi_endpoints_and_static_serving(self) -> None:
        app = create_app(self.db_path)
        try:
            client = TestClient(app)
            self.assertEqual(client.get("/api/health").status_code, 200)
            self.assertEqual(client.get("/").status_code, 200)
            self.assertEqual(client.get("/login.html").status_code, 200)
            self.assertEqual(client.get("/dist/style.js").status_code, 200)
            self.assertEqual(client.get("/style.css").status_code, 200)

            with patch.dict(os.environ, {"GOOGLE_CLIENT_ID": "", "GOOGLE_CLIENT_SECRET": ""}):
                google_redirect = client.get("/api/auth/google", follow_redirects=False)
                self.assertEqual(google_redirect.status_code, 302)
                self.assertEqual(google_redirect.headers["location"], "/login.html?google_setup=1")

            google_user = find_or_create_google_user(self.db, "GoogleUser@Example.com", "Google User")
            self.assertEqual(google_user["email"], "googleuser@example.com")
            self.assertEqual(google_user["name"], "Google User")

            res = client.post(
                "/api/auth/register",
                json={"email": "api@example.com", "name": "Naman", "password": "password123"},
            )
            self.assertEqual(res.status_code, 201)

            cart_res = client.post(
                "/api/cart",
                json={"items": [{"variantId": "prod-drumstick-crushed-it-regular", "quantity": 1}]},
            )
            self.assertEqual(cart_res.status_code, 200)
            self.assertEqual(cart_res.json()["totalInr"], 299)

            order_res = client.post(
                "/api/orders",
                json={"paymentMethod": "upi", "paymentDetails": {"upiId": "naman@okaxis"}},
            )
            self.assertEqual(order_res.status_code, 201)
            order_payload = order_res.json()["order"]
            self.assertEqual(order_payload["subtotalInr"], 299)
            self.assertEqual(order_payload["deliveryFeeInr"], 39)
            self.assertEqual(order_payload["totalInr"], 338)
            self.assertTrue(order_payload["canCancel"])
        finally:
            app.state.db.close()

    def test_username_registration_login_and_profile_updates(self) -> None:
        self.assertEqual(normalize_username("  Frost.Bite_01 "), "frost.bite_01")
        for bad_username in ["ab", "a" * 31, "bad name", "user@name", "", None]:
            with self.assertRaises(StoreError):
                normalize_username(bad_username)

        user = register_user(
            self.db,
            {
                "email": "CreameryFan@Example.com",
                "username": "FrostBite_Fan",
                "name": "Meera",
                "password": "secret-password-1",
            },
        )
        self.assertEqual(user["username"], "frostbite_fan")

        with self.assertRaises(StoreError) as dup_ctx:
            register_user(
                self.db,
                {
                    "email": "another@example.com",
                    "username": "FROSTBITE_FAN",
                    "name": "Another",
                    "password": "secret-password-2",
                },
            )
        self.assertEqual(dup_ctx.exception.status_code, 409)
        self.assertEqual(str(dup_ctx.exception), "That username is already taken.")

        # Omitted username auto-derives a unique fallback from the email prefix.
        derived_one = register_user(
            self.db,
            {"email": "shared.prefix@one.com", "name": "One", "password": "secret-password-1"},
        )
        derived_two = register_user(
            self.db,
            {"email": "shared.prefix@two.com", "name": "Two", "password": "secret-password-1"},
        )
        self.assertEqual(derived_one["username"], "shared.prefix")
        self.assertEqual(derived_two["username"], "shared.prefix_1")

        # Case-insensitive username and email authentication via identifier/email/username.
        self.assertIsNotNone(
            authenticate_user(self.db, {"identifier": "FROSTBITE_FAN", "password": "secret-password-1"})
        )
        self.assertIsNotNone(
            authenticate_user(self.db, {"username": "frostbite_fan", "password": "secret-password-1"})
        )
        self.assertIsNotNone(
            authenticate_user(self.db, {"identifier": "CREAMERYFAN@example.com", "password": "secret-password-1"})
        )
        self.assertIsNone(
            authenticate_user(self.db, {"identifier": "FROSTBITE_FAN", "password": "wrong-password"})
        )

        # Updating profile username enforces uniqueness and preserves display name when omitted.
        with self.assertRaises(StoreError) as conflict_ctx:
            update_user_profile(self.db, user["id"], {"username": "shared.prefix"})
        self.assertEqual(conflict_ctx.exception.status_code, 409)

        updated = update_user_profile(self.db, user["id"], {"username": "Meera.Gelato"})
        self.assertEqual(updated["username"], "meera.gelato")
        self.assertEqual(updated["name"], "Meera")

    def test_health_username_api_and_asset_serving(self) -> None:
        app = create_app(self.db_path)
        try:
            client = TestClient(app)

            health = client.get("/api/health")
            self.assertEqual(health.status_code, 200)
            self.assertEqual(health.json()["database"], "connected")
            self.assertEqual(health.json()["productCount"], 72)

            reg = client.post(
                "/api/auth/register",
                json={
                    "email": "cone@example.com",
                    "username": "Cone_Master",
                    "name": "Kabir",
                    "password": "password123",
                },
            )
            self.assertEqual(reg.status_code, 201)
            self.assertEqual(reg.json()["user"]["username"], "cone_master")

            dup = client.post(
                "/api/auth/register",
                json={
                    "email": "cone2@example.com",
                    "username": "CONE_MASTER",
                    "name": "Kabir 2",
                    "password": "password123",
                },
            )
            self.assertEqual(dup.status_code, 409)
            self.assertEqual(dup.json()["error"], "That username is already taken.")

            client.post("/api/auth/logout", json={})

            login_username = client.post(
                "/api/auth/login",
                json={"identifier": "CoNe_MaStEr", "password": "password123"},
            )
            self.assertEqual(login_username.status_code, 200)
            self.assertEqual(login_username.json()["user"]["email"], "cone@example.com")

            client.post("/api/auth/logout", json={})

            login_email = client.post(
                "/api/auth/login",
                json={"identifier": "CONE@EXAMPLE.COM", "password": "password123"},
            )
            self.assertEqual(login_email.status_code, 200)
            self.assertEqual(login_email.json()["user"]["username"], "cone_master")

            # Existing .png and .webp assets serve with expected MIME types.
            png_res = client.get("/assets/vanilla-bean.png")
            self.assertEqual(png_res.status_code, 200)
            self.assertTrue(png_res.headers["content-type"].startswith("image/png"))

            webp_res = client.get("/assets/artisan-catalog/berrycraft-fresh-strawberry-swirl.webp")
            self.assertEqual(webp_res.status_code, 200)
            self.assertTrue(webp_res.headers["content-type"].startswith("image/webp"))

            # Verify brand logo/favicon asset filenames resolve cleanly via /assets/...
            temp_frontend = Path(self.tmp_dir) / "frontend"
            temp_assets = temp_frontend / "assets"
            temp_assets.mkdir(parents=True, exist_ok=True)
            for fname, expected_mime in [
                ("frostbite-logo.webp", "image/webp"),
                ("frostbite-logo.png", "image/png"),
                ("frostbite-favicon.png", "image/png"),
            ]:
                (temp_assets / fname).write_bytes(b"demo")
                with patch.object(app_module, "FRONTEND_DIR", temp_frontend):
                    res = client.get(f"/assets/{fname}")
                self.assertEqual(res.status_code, 200)
                self.assertTrue(res.headers["content-type"].startswith(expected_mime))
        finally:
            app.state.db.close()

    def test_demo_auth_disabled_in_production(self) -> None:
        app = create_app(self.db_path)
        try:
            client = TestClient(app)

            demo_res = client.post("/api/auth/demo")
            self.assertIn(demo_res.status_code, (404, 405))
            self.assertNotIn("frostbite_session", demo_res.cookies)

            health_res = client.get("/api/health")
            self.assertEqual(health_res.status_code, 200)
            self.assertEqual(health_res.json()["authProvider"], "local")
            self.assertEqual(health_res.json()["orderTracking"], "live")

            config_res = client.get("/api/config")
            self.assertEqual(config_res.status_code, 200)
            self.assertEqual(config_res.json()["authProvider"], "local")
            self.assertEqual(config_res.json()["orderTracking"], "live")

            self.assertIsNone(
                self.db.execute(
                    "SELECT user_id FROM users WHERE LOWER(email) = LOWER(?)",
                    ("demo@frostbite.local",),
                ).fetchone()
            )
        finally:
            app.state.db.close()

    def test_https_session_cookie_flags(self) -> None:
        app = create_app(self.db_path)
        try:
            client = TestClient(app)

            with patch.dict(os.environ, {"ENV": "", "NODE_ENV": ""}):
                reg_http = client.post(
                    "/api/auth/register",
                    json={"email": "cookie@example.com", "name": "Cookie", "password": "password123"},
                )
                self.assertEqual(reg_http.status_code, 201)
                http_cookie = reg_http.headers.get("set-cookie", "").lower()
                self.assertIn("httponly", http_cookie)
                self.assertNotIn("; secure", http_cookie)

                logout_http = client.post("/api/auth/logout", json={})
                self.assertEqual(logout_http.status_code, 200)
                self.assertNotIn("; secure", logout_http.headers.get("set-cookie", "").lower())

                login_forwarded = client.post(
                    "/api/auth/login",
                    json={"identifier": "cookie@example.com", "password": "password123"},
                    headers={"x-forwarded-proto": "https"},
                )
                self.assertEqual(login_forwarded.status_code, 200)
                self.assertIn("; secure", login_forwarded.headers.get("set-cookie", "").lower())

                logout_forwarded = client.post(
                    "/api/auth/logout",
                    json={},
                    headers={"x-forwarded-proto": "https"},
                )
                self.assertEqual(logout_forwarded.status_code, 200)
                self.assertIn("; secure", logout_forwarded.headers.get("set-cookie", "").lower())

            for env_updates in [
                {"ENV": "production", "NODE_ENV": ""},
                {"ENV": "", "NODE_ENV": "production"},
            ]:
                with patch.dict(os.environ, env_updates):
                    login_prod = client.post(
                        "/api/auth/login",
                        json={"identifier": "cookie@example.com", "password": "password123"},
                    )
                    self.assertEqual(login_prod.status_code, 200)
                    self.assertIn("; secure", login_prod.headers.get("set-cookie", "").lower())

                    logout_prod = client.post("/api/auth/logout", json={})
                    self.assertEqual(logout_prod.status_code, 200)
                    self.assertIn("; secure", logout_prod.headers.get("set-cookie", "").lower())
        finally:
            app.state.db.close()

    def test_avatar_id_defaults_updates_and_validation(self) -> None:
        self.assertEqual(
            VALID_AVATARS, {"wave", "peek", "celebrate", "oops", "thinking", "sleepy"}
        )
        self.assertEqual(normalize_avatar_id(None), "wave")
        self.assertEqual(normalize_avatar_id("  CELEBRATE "), "celebrate")
        for bad_avatar in ["", "   ", "robot", 123, True]:
            with self.assertRaises(StoreError) as ctx:
                normalize_avatar_id(bad_avatar)
            self.assertEqual(ctx.exception.status_code, 400)
            self.assertEqual(str(ctx.exception), "Choose a valid Frosty avatar.")

        # Fresh database initialized from store-schema.sql includes avatar_id column with default 'wave'.
        fresh_db = sqlite3.connect(":memory:")
        try:
            initialize_store(fresh_db)
            fresh_cols = {
                col[1]: col for col in fresh_db.execute("PRAGMA table_info(users)").fetchall()
            }
            self.assertIn("avatar_id", fresh_cols)
            self.assertEqual(fresh_cols["avatar_id"][4], "'wave'")
        finally:
            fresh_db.close()

        # Migrated legacy users table has avatar_id defaulting to 'wave'.
        cols = {col[1] for col in self.db.execute("PRAGMA table_info(users)").fetchall()}
        self.assertIn("avatar_id", cols)

        user = register_user(
            self.db,
            {"email": "avatar@example.com", "name": "Tara", "password": "secret-password-1"},
        )
        self.assertEqual(user["avatarId"], "wave")
        self.assertEqual(
            authenticate_user(
                self.db, {"email": "avatar@example.com", "password": "secret-password-1"}
            )["avatarId"],
            "wave",
        )
        self.assertEqual(
            find_or_create_google_user(self.db, "google_avatar@example.com", "G User")["avatarId"],
            "wave",
        )
        fresh_user = register_user(
            self.db,
            {
                "email": "fresh_avatar@example.com",
                "name": "Fresh User",
                "password": "secret-password-1",
                "avatarId": "thinking",
            },
        )
        self.assertEqual(fresh_user["avatarId"], "thinking")
        self.assertIn(fresh_user["avatarId"], VALID_AVATARS)

        # Supports both dict payload and positional/keyword arguments in update_user_profile.
        direct_updated = update_user_profile(
            self.db, user["id"], "Tara S.", username="tara_scoop", avatar_id="peek"
        )
        self.assertEqual(direct_updated["name"], "Tara S.")
        self.assertEqual(direct_updated["username"], "tara_scoop")
        self.assertEqual(direct_updated["avatarId"], "peek")

        app = create_app(self.db_path)
        try:
            client = TestClient(app)

            reg = client.post(
                "/api/auth/register",
                json={"email": "frosty@example.com", "name": "Rhea", "password": "password123"},
            )
            self.assertEqual(reg.status_code, 201)
            self.assertEqual(reg.json()["user"]["avatarId"], "wave")

            # Invalid avatarId is rejected with 400 and does not change the saved avatar.
            for invalid_payload in [{"avatarId": "not-an-avatar"}, {"avatarId": ""}, {"avatarId": 42}]:
                bad_res = client.post("/api/profile", json=invalid_payload)
                self.assertEqual(bad_res.status_code, 400)
                self.assertEqual(bad_res.json()["error"], "Choose a valid Frosty avatar.")
            self.assertEqual(client.get("/api/auth/me").json()["user"]["avatarId"], "wave")

            # Updating avatarId via POST /api/profile preserves name/username and persists.
            upd_res = client.post("/api/profile", json={"avatarId": "celebrate"})
            self.assertEqual(upd_res.status_code, 200)
            updated_user = upd_res.json()["user"]
            self.assertEqual(updated_user["avatarId"], "celebrate")
            self.assertEqual(updated_user["name"], "Rhea")
            self.assertEqual(client.get("/api/auth/me").json()["user"]["avatarId"], "celebrate")

            # Updating name + avatarId together normalizes casing cleanly.
            combo_res = client.post(
                "/api/profile",
                json={"name": "Rhea K.", "avatarId": "SLEEPY"},
            )
            self.assertEqual(combo_res.status_code, 200)
            self.assertEqual(combo_res.json()["user"]["name"], "Rhea K.")
            self.assertEqual(combo_res.json()["user"]["avatarId"], "sleepy")

            # Updating only username preserves existing name and avatarId.
            username_only_res = client.post("/api/profile", json={"username": "rhea_gelato"})
            self.assertEqual(username_only_res.status_code, 200)
            self.assertEqual(username_only_res.json()["user"]["username"], "rhea_gelato")
            self.assertEqual(username_only_res.json()["user"]["name"], "Rhea K.")
            self.assertEqual(username_only_res.json()["user"]["avatarId"], "sleepy")
        finally:
            app.state.db.close()

    def test_order_decrements_stock_and_records_payment_method(self) -> None:
        user = register_user(
            self.db,
            {"email": "stock@example.com", "name": "Stock Tester", "password": "password123"},
        )
        self.db.execute(
            "UPDATE variants SET stock_qty = 2000 WHERE variant_id = ?",
            ("prod-drumstick-crushed-it-regular",),
        )
        self.db.commit()
        merge_cart(self.db, user["id"], [{"variantId": "prod-drumstick-crushed-it-regular", "quantity": 1}])
        order = create_order(
            self.db,
            user["id"],
            payment_method="card",
            payment_details={
                "cardNumber": "4111 1111 1111 1111",
                "cardExpiry": "12/29",
                "cardCvv": "123",
            },
        )
        self.assertEqual(order["paymentMethod"], "card")
        self.assertEqual(order["subtotalInr"], 299)
        self.assertEqual(order["deliveryFeeInr"], 39)
        self.assertEqual(order["totalInr"], 338)
        self.assertEqual(order["items"][0]["stockQty"], 1999)
        row = self.db.execute(
            "SELECT stock_qty FROM variants WHERE variant_id = ?",
            ("prod-drumstick-crushed-it-regular",),
        ).fetchone()
        self.assertEqual(row[0], 1999)

        with self.assertRaises(StoreError):
            merge_cart(self.db, user["id"], [{"variantId": "prod-drumstick-crushed-it-regular", "quantity": 1}])
            create_order(self.db, user["id"], payment_method="invalid")

    def test_payment_guardrails_luhn_expiry_upi_and_cod(self) -> None:
        self.assertTrue(luhn_check("4111111111111111"))
        self.assertTrue(luhn_check("4242424242424242"))
        self.assertFalse(luhn_check("4111111111111112"))
        self.assertFalse(luhn_check("4111abc111111111"))
        self.assertFalse(luhn_check(""))

        fixed_now = datetime(2026, 12, 17, 21, 30, tzinfo=timezone.utc)
        # Current month and future dates within 20 years pass.
        validate_payment_details(
            "card",
            {"cardNumber": "4111-1111-1111-1111", "cardExpiry": "12/26", "cardCvv": "123"},
            now=fixed_now,
        )
        validate_payment_details(
            "card",
            {"cardNumber": "4242 4242 4242 4242", "cardExpiry": "12/46", "cardCvv": "1234"},
            now=fixed_now,
        )
        validate_payment_details("upi", {"upiId": "naman.test_1@okaxis"}, now=fixed_now)
        validate_payment_details("cod", {"codConfirmed": True}, now=fixed_now)

        # Expired cards and overly distant expiry dates fail with 400.
        for expired in ["12/24", "11/26"]:
            with self.assertRaises(StoreError) as ctx:
                validate_payment_details(
                    "card",
                    {"cardNumber": "4111111111111111", "cardExpiry": expired, "cardCvv": "123"},
                    now=fixed_now,
                )
            self.assertEqual(ctx.exception.status_code, 400)
            self.assertEqual(
                str(ctx.exception),
                "Card has expired. Enter a valid future expiry date (MM/YY).",
            )

        with self.assertRaises(StoreError) as far_ctx:
            validate_payment_details(
                "card",
                {"cardNumber": "4111111111111111", "cardExpiry": "01/47", "cardCvv": "123"},
                now=fixed_now,
            )
        self.assertEqual(far_ctx.exception.status_code, 400)

        app = create_app(self.db_path)
        try:
            client = TestClient(app)
            reg = client.post(
                "/api/auth/register",
                json={"email": "guard@example.com", "name": "Guard Rail", "password": "password123"},
            )
            self.assertEqual(reg.status_code, 201)

            cart_res = client.post(
                "/api/cart",
                json={"items": [{"variantId": "prod-vanilla-bean-regular", "quantity": 1}]},
            )
            self.assertEqual(cart_res.status_code, 200)

            invalid_cases = [
                {
                    "paymentMethod": "card",
                    "paymentDetails": {
                        "cardNumber": "4111 1111 1111 1111",
                        "cardExpiry": "12/24",
                        "cardCvv": "123",
                    },
                },
                {
                    "paymentMethod": "card",
                    "paymentDetails": {
                        "cardNumber": "4111 1111 1111 1111",
                        "cardExpiry": "11/26",
                        "cardCvv": "123",
                    },
                },
                {
                    "paymentMethod": "card",
                    "paymentDetails": {
                        "cardNumber": "4111 1111 1111 1111",
                        "cardExpiry": "13/28",
                        "cardCvv": "123",
                    },
                },
                {
                    "paymentMethod": "card",
                    "paymentDetails": {
                        "cardNumber": "4111 1111 1111 1112",
                        "cardExpiry": "12/29",
                        "cardCvv": "123",
                    },
                },
                {
                    "paymentMethod": "card",
                    "paymentDetails": {
                        "cardNumber": "4111 1111 1111 1111",
                        "cardExpiry": "12/29",
                        "cardCvv": "12",
                    },
                },
                {"paymentMethod": "upi", "paymentDetails": {"upiId": ""}},
                {"paymentMethod": "upi", "paymentDetails": {"upiId": "invalid-handle"}},
                {"paymentMethod": "upi", "paymentDetails": {"upiId": "a@okaxis"}},
                {"paymentMethod": "upi", "paymentDetails": {"upiId": "naman@ok1"}},
                {"paymentMethod": "upi"},
                {"paymentMethod": "cod", "paymentDetails": {"codConfirmed": False}},
                {"paymentMethod": "cod", "paymentDetails": {}},
                {"paymentMethod": "cod", "paymentDetails": {"codConfirmed": "true"}},
            ]
            for payload in invalid_cases:
                res = client.post("/api/orders", json=payload)
                self.assertEqual(res.status_code, 400, f"Expected 400 for {payload}, got {res.status_code}")

            # Cart must remain intact when payment validation rejects checkout.
            self.assertEqual(len(client.get("/api/cart").json()["items"]), 1)

            # Confirmed COD succeeds.
            cod_res = client.post(
                "/api/orders",
                json={"paymentMethod": "cod", "paymentDetails": {"codConfirmed": True}},
            )
            self.assertEqual(cod_res.status_code, 201)
            self.assertEqual(cod_res.json()["order"]["paymentMethod"], "cod")
        finally:
            app.state.db.close()

    def test_delivery_fee_parity_threshold(self) -> None:
        app = create_app(self.db_path)
        try:
            client = TestClient(app)
            self.assertEqual(
                client.post(
                    "/api/auth/register",
                    json={"email": "fee@example.com", "name": "Fee Tester", "password": "password123"},
                ).status_code,
                201,
            )

            # 149 + 150 + 199 = 498 (< 499) -> deliveryFeeInr == 39, totalInr == 537
            self.assertEqual(
                client.post(
                    "/api/cart",
                    json={
                        "items": [
                            {"variantId": "prod-vanilla-bean-regular", "quantity": 1},
                            {"variantId": "prod-strawberry-cheesecake-mini", "quantity": 1},
                            {"variantId": "prod-lychee-rose-regular", "quantity": 1},
                        ]
                    },
                ).status_code,
                200,
            )
            under_res = client.post(
                "/api/orders",
                json={"paymentMethod": "upi", "paymentDetails": {"upiId": "naman@okaxis"}},
            )
            self.assertEqual(under_res.status_code, 201)
            under_order = under_res.json()["order"]
            self.assertEqual(under_order["subtotalInr"], 498)
            self.assertEqual(under_order["deliveryFeeInr"], 39)
            self.assertEqual(under_order["totalInr"], 537)

            # 199 + 300 = 499 (>= 499) -> deliveryFeeInr == 0, totalInr == 499
            self.assertEqual(
                client.post(
                    "/api/cart",
                    json={
                        "items": [
                            {"variantId": "prod-lychee-rose-regular", "quantity": 1},
                            {"variantId": "prod-salted-caramel-share", "quantity": 1},
                        ]
                    },
                ).status_code,
                200,
            )
            free_res = client.post(
                "/api/orders",
                json={"paymentMethod": "upi", "paymentDetails": {"upiId": "naman@okaxis"}},
            )
            self.assertEqual(free_res.status_code, 201)
            free_order = free_res.json()["order"]
            self.assertEqual(free_order["subtotalInr"], 499)
            self.assertEqual(free_order["deliveryFeeInr"], 0)
            self.assertEqual(free_order["totalInr"], 499)

            listed = client.get("/api/orders").json()["orders"]
            by_id = {o["orderId"]: o for o in listed}
            self.assertEqual(by_id[under_order["orderId"]]["deliveryFeeInr"], 39)
            self.assertEqual(by_id[under_order["orderId"]]["subtotalInr"], 498)
            self.assertEqual(by_id[free_order["orderId"]]["deliveryFeeInr"], 0)
            self.assertEqual(by_id[free_order["orderId"]]["subtotalInr"], 499)
        finally:
            app.state.db.close()

    def test_cancel_order_restores_stock_and_enforces_2_minute_window(self) -> None:
        self.db.execute(
            "UPDATE variants SET stock_qty = 2000 WHERE variant_id = ?",
            ("prod-drumstick-crushed-it-regular",),
        )
        self.db.commit()

        app = create_app(self.db_path)
        try:
            client = TestClient(app)
            self.assertEqual(
                client.post(
                    "/api/auth/register",
                    json={"email": "cancel@example.com", "name": "Cancel User", "password": "password123"},
                ).status_code,
                201,
            )

            # Unauthenticated and cross-origin guards on cancel endpoint.
            unauth_client = TestClient(app)
            self.assertEqual(unauth_client.post("/api/orders/some-id/cancel").status_code, 401)
            self.assertEqual(
                client.post(
                    "/api/orders/some-id/cancel",
                    headers={"Origin": "https://evil.example"},
                ).status_code,
                403,
            )

            self.assertEqual(
                client.post(
                    "/api/cart",
                    json={"items": [{"variantId": "prod-drumstick-crushed-it-regular", "quantity": 1}]},
                ).status_code,
                200,
            )
            order_res = client.post(
                "/api/orders",
                json={"paymentMethod": "upi", "paymentDetails": {"upiId": "naman@okaxis"}},
            )
            self.assertEqual(order_res.status_code, 201)
            order_id = order_res.json()["order"]["orderId"]
            self.assertTrue(order_res.json()["order"]["canCancel"])

            stock_after_order = app.state.db.execute(
                "SELECT stock_qty FROM variants WHERE variant_id = ?",
                ("prod-drumstick-crushed-it-regular",),
            ).fetchone()[0]
            self.assertEqual(stock_after_order, 1999)

            # Cancel within 2 minutes -> restores stock 1999 -> 2000.
            cancel_res = client.post(f"/api/orders/{order_id}/cancel")
            self.assertEqual(cancel_res.status_code, 200)
            cancelled_order = cancel_res.json()["order"]
            self.assertEqual(cancelled_order["status"], "cancelled")
            self.assertFalse(cancelled_order["canCancel"])
            self.assertEqual(cancelled_order["tracking"]["status"], "cancelled")
            self.assertEqual(
                cancelled_order["tracking"]["estimateLabel"],
                "Order cancelled · Stock restored",
            )
            self.assertTrue(all(m["completed"] is False for m in cancelled_order["tracking"]["timeline"]))

            stock_after_cancel = app.state.db.execute(
                "SELECT stock_qty FROM variants WHERE variant_id = ?",
                ("prod-drumstick-crushed-it-regular",),
            ).fetchone()[0]
            self.assertEqual(stock_after_cancel, 2000)

            # Double-cancellation must fail with 409 and not restore stock twice.
            second_cancel = client.post(f"/api/orders/{order_id}/cancel")
            self.assertEqual(second_cancel.status_code, 409)
            stock_after_second = app.state.db.execute(
                "SELECT stock_qty FROM variants WHERE variant_id = ?",
                ("prod-drumstick-crushed-it-regular",),
            ).fetchone()[0]
            self.assertEqual(stock_after_second, 2000)

            # Place a second order (stock 2000 -> 1999) and backdate created_at by 125 seconds.
            self.assertEqual(
                client.post(
                    "/api/cart",
                    json={"items": [{"variantId": "prod-drumstick-crushed-it-regular", "quantity": 1}]},
                ).status_code,
                200,
            )
            late_order_id = client.post(
                "/api/orders",
                json={"paymentMethod": "upi", "paymentDetails": {"upiId": "naman@okaxis"}},
            ).json()["order"]["orderId"]

            # Another user cannot cancel someone else's order.
            other_client = TestClient(app)
            other_client.post(
                "/api/auth/register",
                json={"email": "other@example.com", "name": "Other", "password": "password123"},
            )
            self.assertEqual(other_client.post(f"/api/orders/{late_order_id}/cancel").status_code, 409)

            expired_placed_at = (
                (datetime.now(timezone.utc) - timedelta(seconds=125))
                .isoformat(timespec="milliseconds")
                .replace("+00:00", "Z")
            )
            app.state.db.execute(
                "UPDATE orders SET created_at = ? WHERE order_id = ?",
                (expired_placed_at, late_order_id),
            )
            app.state.db.commit()

            late_cancel = client.post(f"/api/orders/{late_order_id}/cancel")
            self.assertEqual(late_cancel.status_code, 409)
            stock_after_late = app.state.db.execute(
                "SELECT stock_qty FROM variants WHERE variant_id = ?",
                ("prod-drumstick-crushed-it-regular",),
            ).fetchone()[0]
            self.assertEqual(stock_after_late, 1999)

            listed = {o["orderId"]: o for o in client.get("/api/orders").json()["orders"]}
            self.assertFalse(listed[late_order_id]["canCancel"])
            self.assertEqual(listed[late_order_id]["status"], "demo_confirmed")
            self.assertFalse(listed[order_id]["canCancel"])
            self.assertEqual(listed[order_id]["status"], "cancelled")
        finally:
            app.state.db.close()

    def test_initialize_store_migrates_legacy_orders_schema(self) -> None:
        legacy_db = sqlite3.connect(":memory:")
        try:
            legacy_db.execute("PRAGMA foreign_keys = ON")
            legacy_db.executescript(
                """
                CREATE TABLE categories (
                    category_id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    description TEXT NOT NULL,
                    is_demo INTEGER NOT NULL CHECK (is_demo = 1)
                );
                CREATE TABLE products (
                    product_id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    category_id TEXT NOT NULL REFERENCES categories(category_id),
                    price_inr INTEGER NOT NULL CHECK (price_inr > 0),
                    description TEXT NOT NULL,
                    flavor_profile TEXT NOT NULL,
                    ingredients_json TEXT NOT NULL,
                    allergens_json TEXT NOT NULL,
                    dietary_tags_json TEXT NOT NULL,
                    synonyms_json TEXT NOT NULL,
                    search_text TEXT NOT NULL,
                    seasonal INTEGER NOT NULL DEFAULT 0,
                    is_demo INTEGER NOT NULL CHECK (is_demo = 1),
                    demo_note TEXT NOT NULL
                );
                CREATE TABLE variants (
                    variant_id TEXT PRIMARY KEY,
                    product_id TEXT NOT NULL REFERENCES products(product_id) ON DELETE CASCADE,
                    sku TEXT NOT NULL UNIQUE,
                    size_label TEXT NOT NULL,
                    quantity_ml INTEGER NOT NULL CHECK (quantity_ml > 0),
                    price_inr INTEGER NOT NULL CHECK (price_inr > 0),
                    stock_qty INTEGER NOT NULL CHECK (stock_qty >= 0),
                    is_demo INTEGER NOT NULL CHECK (is_demo = 1)
                );
                CREATE TABLE users (
                    user_id TEXT PRIMARY KEY,
                    email TEXT NOT NULL COLLATE NOCASE UNIQUE,
                    password_hash TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );
                CREATE TABLE orders (
                    order_id TEXT PRIMARY KEY,
                    user_id TEXT NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
                    status TEXT NOT NULL CHECK (status = 'demo_confirmed'),
                    total_inr INTEGER NOT NULL CHECK (total_inr >= 0),
                    created_at TEXT NOT NULL
                );
                CREATE TABLE order_items (
                    order_item_id INTEGER PRIMARY KEY,
                    order_id TEXT NOT NULL REFERENCES orders(order_id) ON DELETE CASCADE,
                    product_id TEXT NOT NULL REFERENCES products(product_id),
                    variant_id TEXT NOT NULL REFERENCES variants(variant_id),
                    product_name TEXT NOT NULL,
                    size_label TEXT NOT NULL,
                    quantity INTEGER NOT NULL CHECK (quantity BETWEEN 1 AND 20),
                    unit_price_inr INTEGER NOT NULL CHECK (unit_price_inr > 0),
                    line_total_inr INTEGER NOT NULL CHECK (line_total_inr > 0)
                );
                """
            )
            legacy_db.execute("INSERT INTO categories VALUES ('classic', 'Classic', 'desc', 1)")
            legacy_db.execute(
                "INSERT INTO products VALUES ('p1', 'Vanilla', 'classic', 149, 'd', 'f', '[]', '[]', '[]', '[]', 'vanilla', 0, 1, 'demo')"
            )
            legacy_db.execute(
                "INSERT INTO variants VALUES ('v1', 'p1', 'SKU1', 'Regular', 250, 149, 10, 1)"
            )
            legacy_db.execute(
                "INSERT INTO users VALUES ('u1', 'legacy@example.com', 'hash', '2026-12-01T10:00:00.000Z')"
            )
            now_iso = datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")
            legacy_db.execute(
                "INSERT INTO orders VALUES ('ord-1', 'u1', 'demo_confirmed', 149, ?)",
                (now_iso,),
            )
            legacy_db.execute(
                "INSERT INTO order_items VALUES (1, 'ord-1', 'p1', 'v1', 'Vanilla', 'Regular', 1, 149, 149)"
            )
            legacy_db.commit()

            initialize_store(legacy_db)
            initialize_store(legacy_db)  # Idempotent second run.

            self.assertEqual(legacy_db.execute("PRAGMA foreign_key_check").fetchall(), [])
            cols = {col[1] for col in legacy_db.execute("PRAGMA table_info(orders)").fetchall()}
            self.assertIn("delivery_fee_inr", cols)
            self.assertIn("payment_method", cols)
            self.assertIn("customer_phone", cols)
            self.assertIn("delivery_otp", cols)
            self.assertIn("otp_verified", cols)
            self.assertIn("delivered_at", cols)

            orders = list_orders(legacy_db, "u1")
            self.assertEqual(len(orders), 1)
            self.assertEqual(orders[0]["deliveryFeeInr"], 0)
            self.assertEqual(orders[0]["subtotalInr"], 149)

            cancelled = cancel_order(legacy_db, "u1", "ord-1")
            self.assertEqual(cancelled["status"], "cancelled")
            self.assertEqual(
                legacy_db.execute("SELECT stock_qty FROM variants WHERE variant_id = 'v1'").fetchone()[0],
                11,
            )
        finally:
            legacy_db.close()

    def test_ai_engine_recommendations_and_allergen_filtering(self) -> None:
        chunks = chunk_items(list(range(35)), chunk_size=16)
        self.assertEqual([len(c) for c in chunks], [16, 16, 3])

        app = create_app(self.db_path)
        try:
            client = TestClient(app)

            # 1) Vegan + fruity + price cap via direct engine and POST /api/ai/recommend
            direct_vegan = recommend_products(app.state.db, "vegan fruity under 400")
            post_vegan = client.post("/api/ai/recommend", json={"query": "vegan fruity under 400"})
            self.assertEqual(post_vegan.status_code, 200)
            for payload in (direct_vegan, post_vegan.json()):
                self.assertGreater(payload["chunksProcessed"], 1)
                self.assertIsInstance(payload["reply"], str)
                self.assertGreater(len(payload["reply"]), 0)
                self.assertIsInstance(payload["elapsedMs"], (int, float))
                self.assertGreaterEqual(payload["elapsedMs"], 0.0)
                self.assertGreater(len(payload["recommendations"]), 0)
                self.assertLessEqual(len(payload["recommendations"]), 4)
                self.assertGreater(len(payload["ragHints"]), 0)
                self.assertLessEqual(len(payload["ragHints"]), 2)
                for product in payload["recommendations"]:
                    self.assertLessEqual(product["price_inr"], 400)
                    self.assertEqual(product["allergens"], [])
                    self.assertTrue(
                        "vegan" in product["dietary_tags"] or product["category_id"] == "vegan",
                        f"Expected vegan product, got {product['product_id']}",
                    )
                    fruity_text = " ".join(
                        [
                            product["name"],
                            product["category_id"],
                            product["flavor_profile"],
                            *product["ingredients"],
                        ]
                    ).lower()
                    self.assertTrue(
                        any(
                            kw in fruity_text
                            for kw in (
                                "fruit",
                                "mango",
                                "berry",
                                "strawberry",
                                "raspberry",
                                "banana",
                                "pear",
                                "passion",
                                "sorbet",
                            )
                        ),
                        f"Expected fruity product, got {product['product_id']}",
                    )

            # 2) Nut-free chocolate via GET /api/ai/recommend
            get_nut_free = client.get("/api/ai/recommend", params={"query": "nut free chocolate"})
            self.assertEqual(get_nut_free.status_code, 200)
            nut_free_payload = get_nut_free.json()
            self.assertGreater(nut_free_payload["chunksProcessed"], 1)
            self.assertGreater(len(nut_free_payload["recommendations"]), 0)
            self.assertLessEqual(len(nut_free_payload["recommendations"]), 4)
            self.assertGreater(len(nut_free_payload["ragHints"]), 0)
            self.assertLessEqual(len(nut_free_payload["ragHints"]), 2)
            self.assertIn(
                "doc-faq-allergens",
                [hint["documentId"] for hint in nut_free_payload["ragHints"]],
            )
            nut_words = (
                "almond",
                "cashew",
                "hazelnut",
                "macadamia",
                "pecan",
                "pistachio",
                "walnut",
                "peanut",
            )
            for product in nut_free_payload["recommendations"]:
                self.assertNotIn("tree nuts", product["allergens"])
                self.assertNotIn("peanuts", product["allergens"])
                self.assertNotIn("contains-nuts", product["dietary_tags"])
                self.assertNotEqual(product["category_id"], "nut")
                combined = " ".join([product["name"], *product["ingredients"]]).lower()
                for nut_word in nut_words:
                    self.assertNotIn(nut_word, combined, f"Unexpected nut match in {product['product_id']}")
                self.assertTrue(
                    product["category_id"] == "chocolate"
                    or "chocolate" in combined
                    or "cocoa" in combined,
                    f"Expected chocolate product, got {product['product_id']}",
                )

            # 3) Cones format intent
            cones_res = client.post("/api/ai/recommend", json={"query": "cones"})
            self.assertEqual(cones_res.status_code, 200)
            cones_payload = cones_res.json()
            self.assertGreater(cones_payload["chunksProcessed"], 1)
            self.assertGreater(len(cones_payload["recommendations"]), 0)
            self.assertLessEqual(len(cones_payload["recommendations"]), 4)
            self.assertGreater(len(cones_payload["ragHints"]), 0)
            self.assertLessEqual(len(cones_payload["ragHints"]), 2)
            for product in cones_payload["recommendations"]:
                cone_blob = " ".join(
                    [product["name"], product["description"], *product["synonyms"]]
                ).lower()
                self.assertIn("cone", cone_blob)

            # 4) Additional allergen & dietary bounds (peanut allergy, no dairy, eggless bars)
            peanut_res = recommend_products(app.state.db, "peanut allergy below ₹350")
            self.assertGreater(len(peanut_res["recommendations"]), 0)
            for product in peanut_res["recommendations"]:
                self.assertLessEqual(product["price_inr"], 350)
                self.assertNotIn("peanuts", product["allergens"])
                self.assertNotIn("peanut", " ".join([product["name"], *product["ingredients"]]).lower())

            dairy_res = recommend_products(app.state.db, "no dairy")
            self.assertGreater(len(dairy_res["recommendations"]), 0)
            for product in dairy_res["recommendations"]:
                self.assertNotIn("milk", product["allergens"])

            eggless_bars_res = recommend_products(app.state.db, "eggless bars")
            self.assertEqual(
                [p["product_id"] for p in eggless_bars_res["recommendations"]],
                ["prod-haagen-dazs-mini-dulce-de-leche"],
            )

            bad_type_res = client.post("/api/ai/recommend", json={"query": 12345})
            self.assertEqual(bad_type_res.status_code, 400)
        finally:
            app.state.db.close()

    def test_concurrent_multi_request_stress(self) -> None:
        tracked_variant = "prod-vanilla-bean-regular"
        initial_stock = 100
        self.db.execute(
            "UPDATE variants SET stock_qty = ? WHERE variant_id = ?",
            (initial_stock, tracked_variant),
        )
        self.db.commit()

        app = create_app(self.db_path)
        try:
            journal_mode = app.state.db.execute("PRAGMA journal_mode").fetchone()[0]
            self.assertEqual(journal_mode.lower(), "wal")

            # Pre-register 10 independent test clients (4 for concurrent cart updates, 6 for concurrent orders)
            cart_clients: list[TestClient] = []
            for idx in range(4):
                c = TestClient(app)
                reg = c.post(
                    "/api/auth/register",
                    json={
                        "email": f"cart_stress_{idx}@example.com",
                        "name": f"Cart User {idx}",
                        "password": "password123",
                    },
                )
                self.assertEqual(reg.status_code, 201)
                cart_clients.append(c)

            order_clients: list[TestClient] = []
            order_qty_per_user = 2
            for idx in range(6):
                c = TestClient(app)
                reg = c.post(
                    "/api/auth/register",
                    json={
                        "email": f"order_stress_{idx}@example.com",
                        "name": f"Order User {idx}",
                        "password": "password123",
                    },
                )
                self.assertEqual(reg.status_code, 201)
                cart_res = c.post(
                    "/api/cart",
                    json={"items": [{"variantId": tracked_variant, "quantity": order_qty_per_user}]},
                )
                self.assertEqual(cart_res.status_code, 200)
                order_clients.append(c)

            public_client = TestClient(app)

            # Build 24 simultaneous operations:
            # 5 /api/products + 5 /api/ai/recommend + 4 /api/health + 4 /api/cart* + 6 /api/orders = 24 requests
            def run_operation(task_idx: int) -> tuple[str, int]:
                if task_idx < 5:
                    categories = ["classic", "fruit", "chocolate", "vegan", "seasonal"]
                    res = public_client.get(
                        "/api/products",
                        params={"category": categories[task_idx], "limit": "12"},
                    )
                    return ("products", res.status_code)
                if task_idx < 10:
                    ai_queries = [
                        "vegan fruity under 400",
                        "nut free chocolate",
                        "cones",
                        "no dairy",
                        "party",
                    ]
                    query = ai_queries[task_idx - 5]
                    if task_idx % 2 == 0:
                        res = public_client.post("/api/ai/recommend", json={"query": query})
                    else:
                        res = public_client.get("/api/ai/recommend", params={"query": query})
                    return ("ai", res.status_code)
                if task_idx < 14:
                    res = public_client.get("/api/health")
                    return ("health", res.status_code)
                if task_idx < 18:
                    c_idx = task_idx - 14
                    endpoint = "/api/cart/merge" if c_idx % 2 == 0 else "/api/cart"
                    res = cart_clients[c_idx].post(
                        endpoint,
                        json={"items": [{"variantId": "prod-salted-caramel-regular", "quantity": 1}]},
                    )
                    return ("cart", res.status_code)
                o_idx = task_idx - 18
                res = order_clients[o_idx].post(
                    "/api/orders",
                    json={"paymentMethod": "upi", "paymentDetails": {"upiId": f"stress{o_idx}@okaxis"}},
                )
                return ("order", res.status_code)

            with ThreadPoolExecutor(max_workers=12) as pool:
                outcomes = list(pool.map(run_operation, range(24)))

            self.assertEqual(len(outcomes), 24)
            for op_name, status in outcomes:
                if op_name == "order":
                    self.assertEqual(status, 201, f"Order operation returned {status}")
                else:
                    self.assertEqual(status, 200, f"{op_name} operation returned {status}")

            final_stock = app.state.db.execute(
                "SELECT stock_qty FROM variants WHERE variant_id = ?",
                (tracked_variant,),
            ).fetchone()[0]
            expected_stock = initial_stock - (len(order_clients) * order_qty_per_user)
            self.assertEqual(final_stock, expected_stock)
        finally:
            app.state.db.close()

    def test_delivery_otp_generation_and_verification(self) -> None:
        self.assertEqual(normalize_phone("9876543210"), "9876543210")
        self.assertEqual(normalize_phone(" 98765-43210 "), "9876543210")
        self.assertEqual(normalize_phone("+91 98765 43210"), "9876543210")
        self.assertEqual(normalize_phone("+91-9876543210"), "9876543210")
        self.assertEqual(normalize_phone("919876543210"), "9876543210")
        self.assertEqual(normalize_phone("9123456789"), "9123456789")

        for bad_phone in ["", "   ", "1234567890", "5987654321", "987654321", "98765432101", "98765abcde", None, 9876543210]:
            with self.assertRaises(StoreError) as phone_ctx:
                normalize_phone(bad_phone)
            self.assertEqual(phone_ctx.exception.status_code, 400)
            self.assertEqual(str(phone_ctx.exception), "Enter a valid 10-digit mobile number.")

        # Also verify ALTER TABLE migration on an orders table that already has 'cancelled' but lacks OTP columns.
        partial_db = sqlite3.connect(":memory:")
        try:
            partial_db.executescript(
                """
                CREATE TABLE users (
                    user_id TEXT PRIMARY KEY,
                    email TEXT NOT NULL COLLATE NOCASE UNIQUE,
                    password_hash TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );
                CREATE TABLE orders (
                    order_id TEXT PRIMARY KEY,
                    user_id TEXT NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
                    status TEXT NOT NULL CHECK (status IN ('demo_confirmed', 'cancelled')),
                    payment_method TEXT NOT NULL DEFAULT 'upi',
                    delivery_fee_inr INTEGER NOT NULL DEFAULT 0,
                    total_inr INTEGER NOT NULL CHECK (total_inr >= 0),
                    created_at TEXT NOT NULL
                );
                """
            )
            initialize_store(partial_db)
            migrated_cols = {col[1] for col in partial_db.execute("PRAGMA table_info(orders)").fetchall()}
            for col in ("customer_phone", "delivery_otp", "otp_verified", "delivered_at"):
                self.assertIn(col, migrated_cols)
        finally:
            partial_db.close()

        user = register_user(
            self.db,
            {"email": "otp_direct@example.com", "name": "OTP User", "password": "password123"},
        )
        merge_cart(self.db, user["id"], [{"variantId": "prod-vanilla-bean-regular", "quantity": 1}])
        direct_order = create_order(
            self.db,
            user["id"],
            payment_details={"upiId": "otp@okaxis"},
            customer_phone="+91 98765-43210",
        )
        self.assertEqual(direct_order["customerPhone"], "9876543210")
        self.assertRegex(direct_order["deliveryOtp"], r"^[0-9]{4}$")
        self.assertFalse(direct_order["otpVerified"])
        self.assertNotEqual(direct_order["tracking"]["status"], "delivered")

        app = create_app(self.db_path)
        try:
            client = TestClient(app)
            self.assertEqual(
                client.post(
                    "/api/auth/register",
                    json={"email": "otp_api@example.com", "name": "API OTP", "password": "password123"},
                ).status_code,
                201,
            )
            self.assertEqual(
                client.post(
                    "/api/cart",
                    json={"items": [{"variantId": "prod-vanilla-bean-regular", "quantity": 1}]},
                ).status_code,
                200,
            )

            # Invalid customerPhone in POST /api/orders returns 400 and preserves cart.
            bad_phone_res = client.post(
                "/api/orders",
                json={
                    "paymentMethod": "upi",
                    "paymentDetails": {"upiId": "naman@okaxis"},
                    "customerPhone": "12345",
                },
            )
            self.assertEqual(bad_phone_res.status_code, 400)
            self.assertEqual(len(client.get("/api/cart").json()["items"]), 1)

            order_res = client.post(
                "/api/orders",
                json={
                    "paymentMethod": "upi",
                    "paymentDetails": {"upiId": "naman@okaxis"},
                    "customerPhone": "+91 98765-43210",
                },
            )
            self.assertEqual(order_res.status_code, 201)
            order = order_res.json()["order"]
            self.assertEqual(order["customerPhone"], "9876543210")
            self.assertRegex(order["deliveryOtp"], r"^[0-9]{4}$")
            self.assertFalse(order["otpVerified"])
            self.assertNotEqual(order["tracking"]["status"], "delivered")

            # Backdating placed timestamp past 20 minutes must still keep status at out_for_delivery without OTP.
            old_placed = (
                (datetime.now(timezone.utc) - timedelta(minutes=25))
                .isoformat(timespec="milliseconds")
                .replace("+00:00", "Z")
            )
            app.state.db.execute(
                "UPDATE orders SET created_at = ? WHERE order_id = ?",
                (old_placed, order["orderId"]),
            )
            app.state.db.commit()
            listed_before = client.get("/api/orders").json()["orders"]
            before_order = next(o for o in listed_before if o["orderId"] == order["orderId"])
            self.assertEqual(before_order["tracking"]["status"], "out_for_delivery")
            self.assertFalse(before_order["tracking"]["timeline"][-1]["completed"])

            wrong_otp = "0000" if order["deliveryOtp"] != "0000" else "9999"
            # Cross-origin guard on verify-otp endpoint.
            self.assertEqual(
                client.post(
                    "/api/delivery/verify-otp",
                    json={"orderNumber": order["orderNumber"], "phone": "9876543210", "otp": order["deliveryOtp"]},
                    headers={"Origin": "https://evil.example"},
                ).status_code,
                403,
            )
            # Wrong phone rejected.
            self.assertEqual(
                client.post(
                    "/api/delivery/verify-otp",
                    json={"orderNumber": order["orderNumber"], "phone": "9123456789", "otp": order["deliveryOtp"]},
                ).status_code,
                400,
            )
            # Wrong OTP rejected with 400.
            wrong_res = client.post(
                "/api/delivery/verify-otp",
                json={"orderNumber": order["orderNumber"], "phone": "9876543210", "otp": wrong_otp},
            )
            self.assertEqual(wrong_res.status_code, 400)
            self.assertEqual(wrong_res.json()["error"], "Incorrect 4-digit delivery OTP.")

            # Unknown order number returns 404.
            self.assertEqual(
                client.post(
                    "/api/delivery/verify-otp",
                    json={"orderNumber": "FB-FFFFFFFF", "phone": "9876543210", "otp": order["deliveryOtp"]},
                ).status_code,
                404,
            )

            # Correct OTP verifies delivery (even with lowercase orderNumber and +91 phone).
            verify_res = client.post(
                "/api/delivery/verify-otp",
                json={
                    "orderNumber": order["orderNumber"].lower(),
                    "phone": "+91 98765 43210",
                    "otp": order["deliveryOtp"],
                },
            )
            self.assertEqual(verify_res.status_code, 200)
            verified_order = verify_res.json()["order"]
            self.assertTrue(verified_order["otpVerified"])
            self.assertTrue(verified_order["deliveredAt"])
            self.assertFalse(verified_order["canCancel"])
            self.assertEqual(verified_order["tracking"]["status"], "delivered")
            self.assertEqual(verified_order["tracking"]["estimateLabel"], "Delivered · OTP Verified ✓")
            self.assertTrue(all(m["completed"] is True for m in verified_order["tracking"]["timeline"]))

            # GET /api/orders reflects verified delivery state.
            listed_after = client.get("/api/orders").json()["orders"]
            after_order = next(o for o in listed_after if o["orderId"] == order["orderId"])
            self.assertTrue(after_order["otpVerified"])
            self.assertEqual(after_order["tracking"]["status"], "delivered")
            self.assertEqual(after_order["tracking"]["estimateLabel"], "Delivered · OTP Verified ✓")

            # Cancelled order cannot be verified via OTP.
            self.assertEqual(
                client.post(
                    "/api/cart",
                    json={"items": [{"variantId": "prod-vanilla-bean-regular", "quantity": 1}]},
                ).status_code,
                200,
            )
            cancelled_order = client.post(
                "/api/orders",
                json={
                    "paymentMethod": "upi",
                    "paymentDetails": {"upiId": "naman@okaxis"},
                    "customerPhone": "9876543210",
                },
            ).json()["order"]
            self.assertEqual(
                client.post(f"/api/orders/{cancelled_order['orderId']}/cancel").status_code,
                200,
            )
            with self.assertRaises(StoreError) as cancel_verify_ctx:
                verify_delivery_otp(
                    app.state.db,
                    cancelled_order["orderNumber"],
                    "9876543210",
                    cancelled_order["deliveryOtp"],
                )
            self.assertEqual(cancel_verify_ctx.exception.status_code, 409)
        finally:
            app.state.db.close()

    def test_saved_address_eta_persistence_and_sms_dispatch(self) -> None:
        self.assertEqual(normalize_pincode(" 400053 "), "400053")
        for bad_pin in ("", "   ", "000123", "40005", "4000531", "40005a", None, 400053):
            with self.assertRaises(StoreError) as pin_ctx:
                normalize_pincode(bad_pin)
            self.assertEqual(pin_ctx.exception.status_code, 400)
            self.assertEqual(str(pin_ctx.exception), "Enter a valid 6-digit pincode.")

        self.assertEqual(normalize_address_line("  Flat 4B, Ocean View  "), "Flat 4B, Ocean View")
        for bad_addr in ("", "1234", "a" * 201, "Line\nBreak", None):
            with self.assertRaises(StoreError):
                normalize_address_line(bad_addr)

        # Verify schema columns on fresh store and migrated store.
        fresh_db = sqlite3.connect(":memory:")
        try:
            initialize_store(fresh_db)
            user_cols = {col[1] for col in fresh_db.execute("PRAGMA table_info(users)").fetchall()}
            order_cols = {col[1] for col in fresh_db.execute("PRAGMA table_info(orders)").fetchall()}
            for col in ("phone", "address_line", "area", "pincode"):
                self.assertIn(col, user_cols)
            for col in ("delivery_address", "delivery_pincode", "eta_min_minutes", "eta_max_minutes"):
                self.assertIn(col, order_cols)
        finally:
            fresh_db.close()

        # Preview SMS dispatch vs Twilio SMS dispatch.
        with patch.dict(
            os.environ,
            {"TWILIO_ACCOUNT_SID": "", "TWILIO_AUTH_TOKEN": "", "TWILIO_FROM_NUMBER": ""},
        ):
            preview = dispatch_delivery_otp_sms("9876543210", "FB-12345678", "4321", "12–16 mins · Andheri Hub Express")
            self.assertTrue(preview["sent"])
            self.assertEqual(preview["channel"], "sms-preview")
            self.assertEqual(preview["to"], "+91 9876543210")
            self.assertIn("FB-12345678", preview["message"])
            self.assertIn("4321", preview["message"])
            self.assertIn("12–16 mins", preview["message"])

        fake_resp = MagicMock()
        fake_resp.read.return_value = b'{"sid": "SM_TEST_123"}'
        fake_resp.__enter__.return_value = fake_resp
        fake_resp.__exit__.return_value = False
        with (
            patch.dict(
                os.environ,
                {
                    "TWILIO_ACCOUNT_SID": "AC123",
                    "TWILIO_AUTH_TOKEN": "tok123",
                    "TWILIO_FROM_NUMBER": "+15550001111",
                },
            ),
            patch("backend.store.urllib.request.urlopen", return_value=fake_resp) as mock_urlopen,
        ):
            twilio_res = dispatch_delivery_otp_sms(
                "9876543210", "FB-12345678", "4321", "12–16 mins · Andheri Hub Express"
            )
            self.assertTrue(twilio_res["sent"])
            self.assertEqual(twilio_res["channel"], "twilio-sms")
            self.assertEqual(twilio_res["sid"], "SM_TEST_123")
            mock_urlopen.assert_called_once()

        app = create_app(self.db_path)
        try:
            client = TestClient(app)
            reg = client.post(
                "/api/auth/register",
                json={"email": "addr@example.com", "name": "Riya", "password": "password123"},
            )
            self.assertEqual(reg.status_code, 201)
            initial_user = reg.json()["user"]
            self.assertEqual(initial_user["phone"], "")
            self.assertEqual(initial_user["addressLine"], "")
            self.assertEqual(initial_user["area"], "")
            self.assertEqual(initial_user["pincode"], "")
            self.assertIsNone(initial_user["eta"])

            # Validation guards on POST /api/profile
            self.assertEqual(client.post("/api/profile", json={"pincode": "000123"}).status_code, 400)
            self.assertEqual(client.post("/api/profile", json={"addressLine": "abc"}).status_code, 400)
            self.assertEqual(client.post("/api/profile", json={"phone": "12345"}).status_code, 400)

            # Save address, area, phone, and pincode via POST /api/profile
            prof_res = client.post(
                "/api/profile",
                json={
                    "phone": "+91 98765 43210",
                    "addressLine": "Flat 402, Sea Breeze, Versova",
                    "area": "Andheri West",
                    "pincode": "400053",
                },
            )
            self.assertEqual(prof_res.status_code, 200)
            saved_user = prof_res.json()["user"]
            self.assertEqual(saved_user["phone"], "9876543210")
            self.assertEqual(saved_user["addressLine"], "Flat 402, Sea Breeze, Versova")
            self.assertEqual(saved_user["area"], "Andheri West")
            self.assertEqual(saved_user["pincode"], "400053")
            self.assertEqual(saved_user["eta"]["minMinutes"], 12)
            self.assertEqual(saved_user["eta"]["maxMinutes"], 16)
            self.assertEqual(saved_user["eta"]["zone"], "Andheri Hub Express")

            me_user = client.get("/api/auth/me").json()["user"]
            self.assertEqual(me_user, saved_user)

            # Place order omitting address/pincode/phone -> falls back to saved user fields
            self.assertEqual(
                client.post(
                    "/api/cart",
                    json={"items": [{"variantId": "prod-vanilla-bean-regular", "quantity": 1}]},
                ).status_code,
                200,
            )
            with patch.dict(
                os.environ,
                {"TWILIO_ACCOUNT_SID": "", "TWILIO_AUTH_TOKEN": "", "TWILIO_FROM_NUMBER": ""},
            ):
                order1_res = client.post(
                    "/api/orders",
                    json={"paymentMethod": "upi", "paymentDetails": {"upiId": "riya@okaxis"}},
                )
            self.assertEqual(order1_res.status_code, 201)
            body1 = order1_res.json()
            order1 = body1["order"]
            sms1 = body1["smsDispatch"]
            self.assertEqual(order1["customerPhone"], "9876543210")
            self.assertEqual(order1["deliveryAddress"], "Flat 402, Sea Breeze, Versova")
            self.assertEqual(order1["deliveryPincode"], "400053")
            self.assertEqual(order1["etaMinMinutes"], 12)
            self.assertEqual(order1["etaMaxMinutes"], 16)
            self.assertEqual(order1["etaZone"], "Andheri Hub Express")
            self.assertEqual(order1["tracking"]["estimateLabel"], "Arriving in 12–16 mins · −18°C Dry-Ice Express")
            self.assertTrue(sms1["sent"])
            self.assertEqual(sms1["channel"], "sms-preview")
            self.assertEqual(sms1["to"], "+91 9876543210")
            self.assertIn(order1["orderNumber"], sms1["message"])
            self.assertIn(order1["deliveryOtp"], sms1["message"])
            self.assertIn("12–16 mins", sms1["message"])

            # Place second order with new address/pincode & phone -> updates user's saved address/pincode, preserves non-empty phone
            self.assertEqual(
                client.post(
                    "/api/cart",
                    json={"items": [{"variantId": "prod-vanilla-bean-regular", "quantity": 1}]},
                ).status_code,
                200,
            )
            order2_res = client.post(
                "/api/orders",
                json={
                    "paymentMethod": "upi",
                    "paymentDetails": {"upiId": "riya@okaxis"},
                    "customerPhone": "9123456789",
                    "deliveryAddress": "18 Marine Drive, Churchgate",
                    "deliveryPincode": "400001",
                },
            )
            self.assertEqual(order2_res.status_code, 201)
            order2 = order2_res.json()["order"]
            self.assertEqual(order2["deliveryAddress"], "18 Marine Drive, Churchgate")
            self.assertEqual(order2["deliveryPincode"], "400001")
            self.assertEqual(order2["etaMinMinutes"], 25)
            self.assertEqual(order2["etaMaxMinutes"], 35)
            self.assertEqual(order2["etaZone"], "Mumbai City Cold-Chain")
            self.assertEqual(order2["tracking"]["estimateLabel"], "Arriving in 25–35 mins · −18°C Dry-Ice Express")

            me_after = client.get("/api/auth/me").json()["user"]
            self.assertEqual(me_after["addressLine"], "18 Marine Drive, Churchgate")
            self.assertEqual(me_after["pincode"], "400001")
            self.assertEqual(me_after["eta"]["minMinutes"], 25)
            self.assertEqual(me_after["phone"], "9876543210")

            # New user with empty phone/address gets phone, address, and pincode saved on first order
            client2 = TestClient(app)
            self.assertEqual(
                client2.post(
                    "/api/auth/register",
                    json={"email": "firstorder@example.com", "name": "Karan", "password": "password123"},
                ).status_code,
                201,
            )
            self.assertEqual(
                client2.post(
                    "/api/cart",
                    json={"items": [{"variantId": "prod-vanilla-bean-regular", "quantity": 1}]},
                ).status_code,
                200,
            )
            first_order_res = client2.post(
                "/api/orders",
                json={
                    "paymentMethod": "cod",
                    "paymentDetails": {"codConfirmed": True},
                    "customerPhone": "9988776655",
                    "deliveryAddress": "22 Pali Hill, Bandra West",
                    "deliveryPincode": "400050",
                },
            )
            self.assertEqual(first_order_res.status_code, 201)
            first_order = first_order_res.json()["order"]
            self.assertEqual(first_order["etaMinMinutes"], 18)
            self.assertEqual(first_order["etaMaxMinutes"], 24)
            self.assertEqual(first_order["etaZone"], "Mumbai Express")
            karan_me = client2.get("/api/auth/me").json()["user"]
            self.assertEqual(karan_me["phone"], "9988776655")
            self.assertEqual(karan_me["addressLine"], "22 Pali Hill, Bandra West")
            self.assertEqual(karan_me["pincode"], "400050")
            self.assertEqual(karan_me["eta"]["zone"], "Mumbai Express")
        finally:
            app.state.db.close()

    def test_frosty_ai_greetings_guides_and_guardrails(self) -> None:
        app = create_app(self.db_path)
        try:
            client = TestClient(app)

            # 1) Casual greetings, persona questions, and thanks
            for greeting_query in ("hi", "hello", "hey Frosty", "how are you?", "who are you?", "thanks!", "thank you"):
                res = client.post("/api/ai/recommend", json={"query": greeting_query})
                self.assertEqual(res.status_code, 200)
                payload = res.json()
                self.assertEqual(payload["intent"], "greeting", f"Expected greeting for {greeting_query!r}")
                self.assertEqual(payload["recommendations"], [])
                self.assertTrue(2 <= len(payload["followUps"]) <= 3)
                self.assertIn("Frost", payload["reply"])

            # 2) Website guides & step-by-step help
            guide_queries = (
                "how to order",
                "how does delivery otp work",
                "delivery",
                "how to cancel order",
                "payment methods",
                "how to save address",
                "pincode",
                "how to login",
                "how to change avatar",
            )
            for guide_query in guide_queries:
                res = client.post("/api/ai/recommend", json={"query": guide_query})
                self.assertEqual(res.status_code, 200)
                payload = res.json()
                self.assertEqual(payload["intent"], "guide", f"Expected guide for {guide_query!r}")
                self.assertEqual(payload["recommendations"], [])
                self.assertTrue(2 <= len(payload["followUps"]) <= 3)
                self.assertIn("1.", payload["reply"])
                self.assertIn("2.", payload["reply"])

            pin_guide = client.post("/api/ai/recommend", json={"query": "delivery eta for 400053"}).json()
            self.assertEqual(pin_guide["intent"], "guide")
            self.assertIn("12–16 mins", pin_guide["reply"])
            self.assertIn("Andheri Hub Express", pin_guide["reply"])

            # 3) Strict website-only guardrail for off-topic queries
            off_topic_queries = (
                "write a python script to sort a list",
                "solve 25 * 48",
                "help with my math homework",
                "who won the election",
                "recommend a good sci-fi movie",
                "what is the weather in Mumbai today",
                "what is the capital of France",
            )
            for off_query in off_topic_queries:
                res = client.post("/api/ai/recommend", json={"query": off_query})
                self.assertEqual(res.status_code, 200)
                payload = res.json()
                self.assertEqual(payload["intent"], "off_topic", f"Expected off_topic for {off_query!r}")
                self.assertEqual(payload["recommendations"], [])
                self.assertTrue(2 <= len(payload["followUps"]) <= 3)
                self.assertIn("FrostBite Creamery", payload["reply"])

            # 4) Product recommendations include intent & followUps and are not hijacked by greetings
            rec_payload = recommend_products(app.state.db, "hi, recommend vegan fruity under 400")
            self.assertEqual(rec_payload["intent"], "recommend")
            self.assertGreater(len(rec_payload["recommendations"]), 0)
            self.assertTrue(2 <= len(rec_payload["followUps"]) <= 3)

            order_flavor_payload = recommend_products(app.state.db, "what vegan ice cream should I order?")
            self.assertEqual(order_flavor_payload["intent"], "recommend")
            self.assertGreater(len(order_flavor_payload["recommendations"]), 0)
        finally:
            app.state.db.close()


if __name__ == "__main__":
    unittest.main()
