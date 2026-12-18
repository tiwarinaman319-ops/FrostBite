CREATE TABLE IF NOT EXISTS users (
    user_id TEXT PRIMARY KEY,
    email TEXT NOT NULL COLLATE NOCASE UNIQUE,
    username TEXT NOT NULL DEFAULT '',
    display_name TEXT NOT NULL DEFAULT '',
    avatar_id TEXT NOT NULL DEFAULT 'wave',
    phone TEXT NOT NULL DEFAULT '',
    address_line TEXT NOT NULL DEFAULT '',
    area TEXT NOT NULL DEFAULT '',
    pincode TEXT NOT NULL DEFAULT '',
    password_hash TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE UNIQUE INDEX IF NOT EXISTS idx_users_username_unique
    ON users(username COLLATE NOCASE) WHERE username != '';

CREATE TABLE IF NOT EXISTS store_sessions (
    session_hash TEXT PRIMARY KEY,
    user_id TEXT NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
    created_at INTEGER NOT NULL,
    expires_at INTEGER NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_store_sessions_expiry ON store_sessions(expires_at);

CREATE TABLE IF NOT EXISTS cart_items (
    user_id TEXT NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
    variant_id TEXT NOT NULL REFERENCES variants(variant_id) ON DELETE CASCADE,
    quantity INTEGER NOT NULL CHECK (quantity BETWEEN 1 AND 20),
    updated_at TEXT NOT NULL,
    PRIMARY KEY (user_id, variant_id)
);

CREATE TABLE IF NOT EXISTS orders (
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
);

CREATE INDEX IF NOT EXISTS idx_orders_user_created ON orders(user_id, created_at DESC);

CREATE TABLE IF NOT EXISTS order_items (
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

CREATE INDEX IF NOT EXISTS idx_order_items_order ON order_items(order_id);
