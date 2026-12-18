PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS categories (
    category_id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    description TEXT NOT NULL,
    is_demo INTEGER NOT NULL CHECK (is_demo = 1)
);

CREATE TABLE IF NOT EXISTS products (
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

CREATE TABLE IF NOT EXISTS variants (
    variant_id TEXT PRIMARY KEY,
    product_id TEXT NOT NULL REFERENCES products(product_id) ON DELETE CASCADE,
    sku TEXT NOT NULL UNIQUE,
    size_label TEXT NOT NULL,
    quantity_ml INTEGER NOT NULL CHECK (quantity_ml > 0),
    price_inr INTEGER NOT NULL CHECK (price_inr > 0),
    stock_qty INTEGER NOT NULL CHECK (stock_qty >= 0),
    is_demo INTEGER NOT NULL CHECK (is_demo = 1)
);

CREATE TABLE IF NOT EXISTS rag_documents (
    document_id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    body TEXT NOT NULL,
    document_type TEXT NOT NULL,
    related_product_ids_json TEXT NOT NULL,
    related_category_ids_json TEXT NOT NULL,
    tags_json TEXT NOT NULL,
    is_demo INTEGER NOT NULL CHECK (is_demo = 1),
    demo_note TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_products_category ON products(category_id);
CREATE INDEX IF NOT EXISTS idx_products_name ON products(name COLLATE NOCASE);
CREATE INDEX IF NOT EXISTS idx_variants_product ON variants(product_id);
CREATE INDEX IF NOT EXISTS idx_rag_type ON rag_documents(document_type);
