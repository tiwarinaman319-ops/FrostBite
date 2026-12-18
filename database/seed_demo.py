#!/usr/bin/env python3
"""
FrostBite Creamery — deterministic synthetic demo data generator.
Local testing only. Uses Python standard library; no network access.
Run: python seed_demo.py
Rebuild: python seed_demo.py --rebuild
"""
from __future__ import annotations

import argparse
import json
import random
import re
import sqlite3
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent
DATA_DIR = ROOT
DB_PATH = DATA_DIR / "frostbite_demo.db"
PRODUCTS_PATH = DATA_DIR / "products.json"
RAG_PATH = DATA_DIR / "rag_documents.jsonl"
TESTS_PATH = DATA_DIR / "search_tests.json"
SEED = 20261214
CURRENCY = "INR"
DEMO_NOTE = "Synthetic demo content only. Fictional example; verify before any real-world use."

SCHEMA_SQL = """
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
"""

CATEGORY_ROWS = [
    ("classic", "Classic", "Familiar dairy-based and timeless flavour concepts."),
    ("fruit", "Fruit", "Fruit-forward and berry-inspired flavour concepts."),
    ("chocolate", "Chocolate", "Cocoa, chocolate and dessert-inspired concepts."),
    ("nut", "Nut", "Nut-inspired flavour concepts; allergen flags are illustrative."),
    ("seasonal", "Seasonal", "Limited-season and festive flavour concepts."),
    ("vegan", "Vegan", "Plant-based recipe concepts; verify ingredients and processing."),
]

# First three entries and prices are intentionally fixed as requested.
SEED_PRODUCTS = [
    ("Vanilla Bean", "classic", 149, "A mellow vanilla profile with tiny-speck style cues.", "vanilla, creamy, mellow", ["milk", "cream", "sugar", "vanilla"], ["milk"], ["vegetarian"], ["vanilla", "plain vanilla", "classic vanilla"]),
    ("Salted Caramel", "classic", 169, "A buttery caramel concept balanced with a light salt note.", "caramel, buttery, sweet-salty", ["milk", "cream", "sugar", "caramel", "salt"], ["milk"], ["vegetarian"], ["salt caramel", "sea salt caramel", "caramel"]),
    ("Berry Swirl", "fruit", 159, "A berry-forward base with a tart fruit ripple concept.", "berry, tart, fruity", ["milk", "cream", "sugar", "mixed berries"], ["milk"], ["vegetarian"], ["mixed berry", "berries", "berry ripple"]),
]

MORE = {
"classic": [
"Belgian Waffle", "Coffee Cream", "Cookies and Cream", "Honeycomb Crunch", "Malted Milk",
"Strawberry Cheesecake", "Pistachio Kulfi", "Butterscotch Crunch", "Brown Bread", "Malai Kulfi", "Black Currant Cream", "Masala Chai"
],
"fruit": [
"Mango Sorbet", "Alphonso Mango", "Lemon Zest", "Peach Melba", "Watermelon Mint",
"Guava Chilli", "Pineapple Coconut", "Lychee Rose", "Jamun Sorbet", "Orange Cream",
"Blueberry Pancake", "Strawberry Basil"
],
"chocolate": [
"Dark Chocolate", "Chocolate Fudge", "Belgian Chocolate", "Chocolate Brownie",
"Mint Chocolate Chip", "Mocha Truffle", "Rocky Road", "Chocolate Orange",
"Choco Hazelnut", "Double Chocolate"
],
"nut": [
"Roasted Almond", "Pecan Praline", "Cashew Cream", "Walnut Maple",
"Almond Biscotti", "Hazelnut Crunch", "Macadamia Vanilla", "Peanut Butter Swirl"
],
"seasonal": [
"Pumpkin Spice", "Gingerbread", "Rose Saffron", "Tender Coconut",
"Fig Honey", "Cinnamon Apple", "Festive Plum", "Mango Sticky Rice"
],
"vegan": [
"Coconut Vanilla", "Vegan Dark Chocolate", "Strawberry Oat", "Mango Coconut Sorbet",
"Peanut Cocoa Oat", "Matcha Almond", "Raspberry Lemon Sorbet", "Banana Cinnamon", "Vegan Coffee Oat", "Vegan Pistachio"
],
}

CATEGORY_INGREDIENTS = {
"classic": ["milk", "cream", "sugar"],
"fruit": ["fruit puree", "sugar", "water"],
"chocolate": ["milk", "cream", "cocoa", "sugar"],
"nut": ["milk", "cream", "sugar", "tree nuts"],
"seasonal": ["milk", "cream", "sugar", "seasonal spice blend"],
"vegan": ["oat base", "coconut base", "sugar"],
}
CATEGORY_ALLERGENS = {
"classic": ["milk"], "fruit": [], "chocolate": ["milk"], "nut": ["milk", "tree nuts"],
"seasonal": ["milk"], "vegan": []
}
CATEGORY_TAGS = {
"classic": ["vegetarian"], "fruit": ["vegetarian"], "chocolate": ["vegetarian"],
"nut": ["vegetarian", "contains-nuts"], "seasonal": ["vegetarian"], "vegan": ["vegan", "dairy-free"]
}
ADJECTIVES = ["smooth", "bright", "toasty", "rich", "fresh", "comforting", "aromatic", "crunchy", "silky", "lively"]
SIZES = [("mini", "Mini cup", 100, 0.62), ("regular", "Regular tub", 250, 1.0), ("share", "Share tub", 500, 1.78)]

def slug(value: str) -> str:
    value = value.lower().replace("&", " and ")
    return re.sub(r"[^a-z0-9]+", "-", value).strip("-")

def build_products(rng: random.Random) -> list[dict[str, Any]]:
    raw = list(SEED_PRODUCTS)
    for category, names in MORE.items():
        for name in names:
            # A few category lists are deliberately varied, while keeping all data synthetic.
            ingredients = list(CATEGORY_INGREDIENTS[category])
            if category == "fruit":
                ingredients += [name.split()[0].lower()]
            elif category == "chocolate":
                ingredients += ["chocolate"]
            elif category == "nut":
                ingredients += [name.split()[0].lower()]
            elif category == "seasonal":
                ingredients += [name.split()[0].lower()]
            elif category == "vegan":
                ingredients += [name.split()[0].lower()]
            raw.append((name.strip(), category, rng.randrange(149, 241, 5),
                        f"A {rng.choice(ADJECTIVES)} {category} flavour concept inspired by {name.lower()}.",
                        f"{name.lower()}, {category}, {rng.choice(ADJECTIVES)}",
                        ingredients, list(CATEGORY_ALLERGENS[category]),
                        list(CATEGORY_TAGS[category]),
                        [name.lower(), name.lower().replace(" ", ""), category]))
    products = []
    for name, category, price, desc, profile, ingredients, allergens, tags, synonyms in raw:
        pid = "prod-" + slug(name)
        search_terms = [name, category, desc, profile, *synonyms, *tags, *ingredients]
        products.append({
            "product_id": pid, "name": name, "category_id": category,
            "price_inr": int(price), "currency": CURRENCY, "description": desc,
            "flavor_profile": profile, "ingredients": sorted(set(ingredients)),
            "allergens": sorted(set(allergens)), "dietary_tags": sorted(set(tags)),
            "synonyms": sorted(set(synonyms)), "search_text": " ".join(search_terms).lower(),
            "seasonal": category == "seasonal", "is_demo": True, "demo_note": DEMO_NOTE,
        })
    return products

def build_variants(products: list[dict[str, Any]], rng: random.Random) -> list[dict[str, Any]]:
    variants = []
    for p in products:
        for size_id, label, ml, multiplier in SIZES:
            # Deterministic rounded pricing; base product price is the regular-tub price.
            price = p["price_inr"] if size_id == "regular" else int(round((p["price_inr"] * multiplier) / 5) * 5)
            variants.append({
                "variant_id": f'{p["product_id"]}-{size_id}',
                "product_id": p["product_id"],
                "sku": f'FB-DEMO-{slug(p["name"]).upper()}-{size_id.upper()}',
                "size_label": label, "quantity_ml": ml, "price_inr": price,
                "currency": CURRENCY, "stock_qty": rng.randint(4, 38), "is_demo": True,
            })
    return variants

def build_rag(products: list[dict[str, Any]]) -> list[dict[str, Any]]:
    docs = []
    for p in products:
        body = (
            f'{p["name"]} is a synthetic FrostBite Creamery demo flavour in the '
            f'{p["category_id"]} category. Example description: {p["description"]} '
            f'Illustrative ingredients: {", ".join(p["ingredients"])}. '
            f'Illustrative allergen flags: {", ".join(p["allergens"]) or "none listed"}. '
            f'Dietary tags: {", ".join(p["dietary_tags"])}. '
            f'Example regular price: ₹{p["price_inr"]}. '
            f'{DEMO_NOTE} Ingredients, allergen information, recipes and suitability '
            f'are fictional examples and require verification. This document is not a safety guarantee.'
        )
        docs.append({
            "document_id": "doc-product-" + p["product_id"].removeprefix("prod-"),
            "title": f'{p["name"]} — product demo information', "body": body,
            "document_type": "product", "related_product_ids": [p["product_id"]],
            "related_category_ids": [p["category_id"]],
            "tags": sorted(set([p["category_id"], *p["dietary_tags"], *p["synonyms"]])),
            "is_demo": True, "demo_note": DEMO_NOTE,
        })

    faqs = [
        ("ingredients", "Where can I find ingredient information?",
         "Ingredient lists in this local demo are illustrative only. Check the product record for the synthetic example list. No recipe, supplier or production information is represented as verified. Replace and verify all ingredient data before real-world use.",
         ["ingredients", "product-information"]),
        ("allergens", "How should allergen information be interpreted?",
         "Allergen flags in this demo are fictional examples for interface testing. They do not describe a real product, kitchen, cross-contact process or manufacturing environment. Never use this demo data to make allergy or safety decisions; obtain verified product and facility information.",
         ["allergens", "verification", "safety"]),
        ("storage", "How should ice cream be stored?",
         "This FAQ is a placeholder for a future verified storage guide. The demo does not establish a store storage policy, temperature, shelf life or handling procedure. Add approved operational guidance before using this content outside local testing.",
         ["storage", "placeholder", "verification"]),
        ("ordering", "How does ordering work?",
         "This is a fictional ordering FAQ for interface and retrieval testing. No ordering workflow, delivery area, delivery fee, payment method, cancellation rule or fulfilment promise is defined by this demo dataset. Replace this text with verified store information if needed.",
         ["ordering", "checkout", "placeholder"]),
        ("availability", "Does the stock quantity mean the flavour is available?",
         "Stock quantities are randomly generated synthetic values intended to test stock badges and filtering. They do not represent actual inventory or guarantee availability.",
         ["stock", "availability", "synthetic"]),
        ("vegan", "What does the vegan tag mean in this demo?",
         "The vegan tag is a synthetic catalogue label used to test filtering and search. It is not a certification or a claim about shared equipment, ingredients or cross-contact. Verify the complete recipe and production process before making any real-world dietary representation.",
         ["vegan", "dietary-tags", "verification"]),
        ("price", "Are the listed prices real?",
         "All listed prices are fictional INR demo values. They are included to exercise product cards, variant selectors and sorting. They are not current store prices or an offer.",
         ["price", "INR", "synthetic"]),
        ("synonyms", "How does flavour search work?",
         "The catalogue includes synthetic synonyms and a combined search_text field. A frontend can use case-insensitive substring matching for exact and partial queries, then expand matching against synonyms, category names and dietary tags. This demo does not include embeddings.",
         ["search", "synonyms", "frontend"]),
    ]
    for key, title, body, tags in faqs:
        docs.append({
            "document_id": f"doc-faq-{key}", "title": title, "body": body,
            "document_type": "faq", "related_product_ids": [],
            "related_category_ids": ["classic", "fruit", "chocolate", "nut", "seasonal", "vegan"],
            "tags": tags, "is_demo": True, "demo_note": DEMO_NOTE,
        })
    return docs

def build_search_tests(products: list[dict[str, Any]], docs: list[dict[str, Any]]) -> list[dict[str, Any]]:
    by_name = {p["name"]: p for p in products}
    tests = []
    def add(query: str, pnames: list[str] | None = None, docids: list[str] | None = None, kind: str = "product"):
        tests.append({
            "test_id": f"search-{len(tests)+1:03d}", "query": query,
            "expected_product_ids": [by_name[n]["product_id"] for n in (pnames or [])],
            "expected_document_ids": docids or [],
            "coverage": kind, "is_demo": True,
        })
    for name in ["Vanilla Bean", "Salted Caramel", "Berry Swirl", "Dark Chocolate", "Alphonso Mango",
                 "Roasted Almond", "Coconut Vanilla", "Pumpkin Spice", "Coffee Cream", "Mango Sorbet"]:
        add(name, [name], ["doc-product-" + slug(name).removeprefix("prod-")])
    add("vanila bean", ["Vanilla Bean"], kind="misspelling")
    add("salted carmel", ["Salted Caramel"], kind="misspelling")
    add("bery swirl", ["Berry Swirl"], kind="misspelling")
    add("choclate fudge", ["Chocolate Fudge"], kind="misspelling")
    add("pistachio kulfi", ["Pistachio Kulfi"], kind="exact")
    add("plain vanilla", ["Vanilla Bean"], kind="synonym")
    add("sea salt caramel", ["Salted Caramel"], kind="synonym")
    add("mixed berry", ["Berry Swirl"], kind="synonym")
    add("chocolate", [p["name"] for p in products if p["category_id"] == "chocolate"], kind="category")
    add("fruit", [p["name"] for p in products if p["category_id"] == "fruit"], kind="category")
    add("nut", [p["name"] for p in products if p["category_id"] == "nut"], kind="category")
    add("seasonal", [p["name"] for p in products if p["category_id"] == "seasonal"], kind="category")
    add("vegan", [p["name"] for p in products if "vegan" in p["dietary_tags"]], kind="dietary")
    add("dairy-free", [p["name"] for p in products if "dairy-free" in p["dietary_tags"]], kind="dietary")
    add("contains-nuts", [p["name"] for p in products if "contains-nuts" in p["dietary_tags"]], kind="dietary")
    add("milk", [p["name"] for p in products if "milk" in p["allergens"]], kind="ingredient")
    add("cocoa", [p["name"] for p in products if "cocoa" in p["ingredients"]], kind="ingredient")
    add("mango", ["Alphonso Mango", "Mango Sorbet", "Mango Coconut Sorbet"], kind="partial")
    add("choco", [p["name"] for p in products if "choco" in p["search_text"]], kind="partial")
    add("berry", [p["name"] for p in products if "berry" in p["search_text"]], kind="partial")
    add("oat", [p["name"] for p in products if "oat" in p["search_text"]], kind="partial")
    add("caramel", ["Salted Caramel"], kind="partial")
    add("sorbet", [p["name"] for p in products if "sorbet" in p["search_text"]], kind="partial")
    add("coffee", ["Coffee Cream"], kind="synonym")
    add("mint", ["Mint Chocolate Chip"], kind="partial")
    add("pista", ["Pistachio Kulfi"], kind="partial")
    add("storage", docids=["doc-faq-storage"], kind="rag-faq")
    add("how do i order", docids=["doc-faq-ordering"], kind="rag-faq")
    add("allergy information", docids=["doc-faq-allergens"], kind="rag-faq")
    add("ingredients list", docids=["doc-faq-ingredients"], kind="rag-faq")
    add("vegan tag", docids=["doc-faq-vegan"], kind="rag-faq")
    add("stock availability", docids=["doc-faq-availability"], kind="rag-faq")
    add("price in rupees", docids=["doc-faq-price"], kind="rag-faq")
    add("search synonyms", docids=["doc-faq-synonyms"], kind="rag-faq")
    # Extra mixed queries ensure broad test coverage.
    add("fruit sorbet", ["Mango Sorbet", "Jamun Sorbet", "Raspberry Lemon Sorbet"], kind="mixed")
    add("chocolate nut", [p["name"] for p in products if p["category_id"] in ("chocolate", "nut")], kind="mixed")
    add("coconut", [p["name"] for p in products if "coconut" in p["search_text"]], kind="partial")
    add("rose", ["Lychee Rose", "Rose Saffron"], kind="partial")
    add("crunch", [p["name"] for p in products if "crunch" in p["search_text"]], kind="partial")
    add("cream", [p["name"] for p in products if "cream" in p["search_text"]], kind="partial")
    add("seasonal spice", [p["name"] for p in products if p["category_id"] == "seasonal"], kind="category")
    add("tree nuts", [p["name"] for p in products if "tree nuts" in p["allergens"]], kind="dietary")
    add("plant based", [p["name"] for p in products if "vegan" in p["dietary_tags"]], kind="dietary")
    add("regular tub", [p["name"] for p in products[:3]], kind="variant")
    add("vanilla 149", ["Vanilla Bean"], kind="price")
    add("orange", ["Orange Cream", "Chocolate Orange"], kind="partial")
    add("gingerbread", ["Gingerbread"], kind="exact")
    add("maple", ["Walnut Maple"], kind="partial")
    add("brownie", ["Chocolate Brownie"], kind="partial")
    return tests

def write_json(path: Path, obj: Any) -> None:
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

def validate(products, variants, docs, tests):
    assert len(products) >= 60, f"Expected at least 60 products, got {len(products)}"
    assert len(variants) == len(products) * len(SIZES)
    assert len(tests) >= 50, f"Expected at least 50 tests, got {len(tests)}"
    required_product = {"product_id", "name", "category_id", "price_inr", "ingredients", "allergens",
                        "dietary_tags", "synonyms", "search_text", "is_demo"}
    product_ids = {p["product_id"] for p in products}
    doc_ids = {d["document_id"] for d in docs}
    for p in products:
        assert required_product.issubset(p)
        assert p["is_demo"] is True and p["price_inr"] > 0
    for v in variants:
        assert v["product_id"] in product_ids and v["stock_qty"] >= 0 and v["is_demo"] is True
    for d in docs:
        assert all(k in d for k in ("document_id", "title", "body", "document_type",
                                     "related_product_ids", "related_category_ids", "tags", "is_demo"))
        assert d["is_demo"] is True
        assert set(d["related_product_ids"]).issubset(product_ids)
    for t in tests:
        assert t["expected_product_ids"] or t["expected_document_ids"], t
        assert set(t["expected_product_ids"]).issubset(product_ids), t
        assert set(t["expected_document_ids"]).issubset(doc_ids), t

def build_database(products, variants, docs):
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    if DB_PATH.exists():
        DB_PATH.unlink()
    with sqlite3.connect(DB_PATH) as con:
        con.executescript(SCHEMA_SQL)
        con.executemany("INSERT INTO categories VALUES (?, ?, ?, 1)",
                        [(cid, name, desc) for cid, name, desc in CATEGORY_ROWS])
        con.executemany(
            """INSERT INTO products VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1, ?)""",
            [(p["product_id"], p["name"], p["category_id"], p["price_inr"], p["description"],
              p["flavor_profile"], json.dumps(p["ingredients"]), json.dumps(p["allergens"]),
              json.dumps(p["dietary_tags"]), json.dumps(p["synonyms"]), p["search_text"],
              int(p["seasonal"]), p["demo_note"]) for p in products]
        )
        con.executemany(
            "INSERT INTO variants VALUES (?, ?, ?, ?, ?, ?, ?, 1)",
            [(v["variant_id"], v["product_id"], v["sku"], v["size_label"], v["quantity_ml"],
              v["price_inr"], v["stock_qty"]) for v in variants]
        )
        con.executemany(
            "INSERT INTO rag_documents VALUES (?, ?, ?, ?, ?, ?, ?, 1, ?)",
            [(d["document_id"], d["title"], d["body"], d["document_type"],
              json.dumps(d["related_product_ids"]), json.dumps(d["related_category_ids"]),
              json.dumps(d["tags"]), d["demo_note"]) for d in docs]
        )
        con.commit()
        assert con.execute("SELECT COUNT(*) FROM products").fetchone()[0] == len(products)
        assert con.execute("SELECT COUNT(*) FROM variants").fetchone()[0] == len(variants)
        assert con.execute("SELECT COUNT(*) FROM rag_documents").fetchone()[0] == len(docs)

def main():
    parser = argparse.ArgumentParser(description="Generate FrostBite synthetic local demo data.")
    parser.add_argument("--rebuild", action="store_true", help="Delete and recreate the SQLite database (default behaviour).")
    args = parser.parse_args()
    rng = random.Random(SEED)
    products = build_products(rng)
    variants = build_variants(products, rng)
    docs = build_rag(products)
    tests = build_search_tests(products, docs)
    validate(products, variants, docs, tests)
    build_database(products, variants, docs)
    # JSON product export nests variants for convenient frontend consumption.
    variants_by_product = {}
    for v in variants:
        variants_by_product.setdefault(v["product_id"], []).append(v)
    export_products = []
    for p in products:
        row = dict(p)
        row["variants"] = variants_by_product[p["product_id"]]
        export_products.append(row)
    write_json(PRODUCTS_PATH, {
        "dataset_name": "FrostBite Creamery Synthetic Demo Catalog",
        "currency": CURRENCY, "seed": SEED, "is_demo": True,
        "warning": DEMO_NOTE, "products": export_products,
    })
    with RAG_PATH.open("w", encoding="utf-8") as f:
        for d in docs:
            f.write(json.dumps(d, ensure_ascii=False) + "\n")
    write_json(TESTS_PATH, {
        "dataset_name": "FrostBite Creamery Search Test Cases",
        "is_demo": True, "test_count": len(tests), "tests": tests,
    })
    (ROOT / "schema.sql").write_text(SCHEMA_SQL.strip() + "\n", encoding="utf-8")
    print(f"Generated {len(products)} products, {len(variants)} variants, {len(docs)} RAG docs, {len(tests)} search tests.")
    print(f"SQLite: {DB_PATH}")
    print(f"JSON:   {PRODUCTS_PATH}")
    print(f"JSONL:  {RAG_PATH}")
    print(f"Tests:  {TESTS_PATH}")

if __name__ == "__main__":
    main()
