from __future__ import annotations

import json
import re
import sqlite3
import unicodedata
from typing import Any, Mapping

SIZE_LABELS = {"Mini cup", "Regular tub", "Share tub"}
SORT_MODES = {"relevance", "price-low", "price-high", "name"}


class InputError(Exception):
    def __init__(self, message: str, status_code: int = 400) -> None:
        super().__init__(message)
        self.status_code = status_code


def _parse_json_array(value: str, field_name: str) -> list[Any]:
    try:
        parsed = json.loads(value)
    except json.JSONDecodeError as exc:
        raise ValueError(f'Invalid JSON stored for catalog field "{field_name}".') from exc
    if not isinstance(parsed, list):
        raise ValueError(f'Catalog field "{field_name}" must contain a JSON array.')
    return parsed


def load_products(database: sqlite3.Connection) -> list[dict[str, Any]]:
    rows = database.execute(
        """
        SELECT
            p.product_id, p.name, p.category_id, p.price_inr, p.description,
            p.flavor_profile, p.ingredients_json, p.allergens_json,
            p.dietary_tags_json, p.synonyms_json, p.search_text, p.seasonal,
            v.variant_id, v.sku, v.size_label, v.quantity_ml, v.price_inr AS variant_price_inr,
            v.stock_qty
        FROM products AS p
        JOIN variants AS v ON v.product_id = p.product_id
        WHERE p.is_demo = 1 AND v.is_demo = 1
        ORDER BY p.rowid, v.quantity_ml
        """
    ).fetchall()

    products_by_id: dict[str, dict[str, Any]] = {}
    for row in rows:
        product_id = row[0]
        product = products_by_id.get(product_id)
        if product is None:
            product = {
                "product_id": product_id,
                "name": row[1],
                "category_id": row[2],
                "price_inr": row[3],
                "description": row[4],
                "flavor_profile": row[5],
                "ingredients": _parse_json_array(row[6], "ingredients_json"),
                "allergens": _parse_json_array(row[7], "allergens_json"),
                "dietary_tags": _parse_json_array(row[8], "dietary_tags_json"),
                "synonyms": _parse_json_array(row[9], "synonyms_json"),
                "search_text": row[10],
                "seasonal": bool(row[11]),
                "is_demo": True,
                "variants": [],
            }
            products_by_id[product_id] = product

        product["variants"].append(
            {
                "variant_id": row[12],
                "product_id": product_id,
                "sku": row[13],
                "size_label": row[14],
                "quantity_ml": row[15],
                "price_inr": row[16],
                "stock_qty": row[17],
                "is_demo": True,
            }
        )

    return list(products_by_id.values())


def normalize_text(value: Any) -> str:
    decomposed = unicodedata.normalize("NFD", str(value))
    stripped = "".join(ch for ch in decomposed if unicodedata.category(ch) != "Mn")
    lowered = stripped.lower()
    return re.sub(r"[^a-z0-9]+", " ", lowered).strip()


def edit_distance_at_most_one(first: str, second: str) -> bool:
    if abs(len(first) - len(second)) > 1:
        return False

    first_idx = 0
    second_idx = 0
    edits = 0
    while first_idx < len(first) and second_idx < len(second):
        if first[first_idx] == second[second_idx]:
            first_idx += 1
            second_idx += 1
            continue
        edits += 1
        if edits > 1:
            return False
        if len(first) > len(second):
            first_idx += 1
        elif len(second) > len(first):
            second_idx += 1
        else:
            first_idx += 1
            second_idx += 1

    remaining = 1 if (first_idx < len(first) or second_idx < len(second)) else 0
    return (edits + remaining) <= 1


def score_product(product: dict[str, Any], raw_query: str) -> int:
    query = normalize_text(raw_query)
    if not query:
        return 0

    parts: list[Any] = [
        product["name"],
        product["category_id"],
        product["description"],
        product["flavor_profile"],
        product["search_text"],
        product["price_inr"],
        *product["ingredients"],
        *product["allergens"],
        *product["dietary_tags"],
        *product["synonyms"],
    ]
    for variant in product["variants"]:
        parts.extend([variant["size_label"], variant["quantity_ml"], variant["price_inr"]])

    searchable_text = normalize_text(" ".join(str(p) for p in parts))
    words = searchable_text.split(" ")
    word_set = set(words)
    query_terms = set(query.split(" "))

    if re.search(r"\bplant based\b", query) or re.search(r"\bdairy free\b", query):
        query_terms.add("vegan")

    score = 12 if query in searchable_text else 0
    for term in query_terms:
        if term in word_set:
            score += 5
            continue
        if any(word.startswith(term) for word in words):
            score += 3
            continue
        if len(term) >= 4 and any(edit_distance_at_most_one(term, word) for word in words):
            score += 1
    return score


def product_name_matches_query(product: dict[str, Any], raw_query: str) -> bool:
    query_terms = [t for t in normalize_text(raw_query).split(" ") if t]
    if len(query_terms) < 2:
        return False

    name_words = normalize_text(product["name"]).split(" ")
    return all(
        any(
            word == term
            or word.startswith(term)
            or (len(term) >= 4 and edit_distance_at_most_one(term, word))
            for word in name_words
        )
        for term in query_terms
    )


def _parse_non_negative_int(value: str | None, name: str) -> int | None:
    if value is None or value == "":
        return None
    if not re.fullmatch(r"\d+", value):
        raise InputError(f"{name} must be a non-negative whole number.")
    return int(value)


def _parse_catalog_filters(params: Mapping[str, str], products: list[dict[str, Any]]) -> dict[str, Any]:
    search = (params.get("search") or params.get("q") or "").strip()
    if len(search) > 100:
        raise InputError("Search text must be 100 characters or fewer.")

    category = params.get("category") or ""
    categories = {p["category_id"] for p in products}
    if category and category not in categories:
        raise InputError("Choose a valid flavour category.")

    dietary = params.get("dietary") or ""
    dietary_tags = {tag for p in products for tag in p["dietary_tags"]}
    if dietary and dietary not in dietary_tags:
        raise InputError("Choose a valid dietary filter.")

    size = params.get("size") or ""
    if size and size not in SIZE_LABELS:
        raise InputError("Choose a valid tub size.")

    min_price = _parse_non_negative_int(params.get("minPrice"), "Minimum price")
    max_price = _parse_non_negative_int(params.get("maxPrice"), "Maximum price")
    if min_price is not None and max_price is not None and min_price > max_price:
        raise InputError("Minimum price cannot be greater than maximum price.")

    sort = params.get("sort") or "relevance"
    if sort not in SORT_MODES:
        raise InputError("Choose a valid sort order.")

    limit = _parse_non_negative_int(params.get("limit"), "Result limit") if "limit" in params else 12
    if limit is None or limit < 1 or limit > 100:
        raise InputError("Result limit must be between 1 and 100.")

    offset = _parse_non_negative_int(params.get("offset"), "Result offset") or 0

    return {
        "search": search,
        "category": category,
        "dietary": dietary,
        "size": size,
        "min_price": min_price,
        "max_price": max_price,
        "sort": sort,
        "limit": limit,
        "offset": offset,
    }


def query_catalog(database: sqlite3.Connection, params: Mapping[str, str]) -> dict[str, Any]:
    all_products = load_products(database)
    filters = _parse_catalog_filters(params, all_products)

    name_matches = (
        [p for p in all_products if product_name_matches_query(p, filters["search"])]
        if filters["search"]
        else []
    )
    search_products = name_matches if name_matches else all_products

    matches: list[tuple[dict[str, Any], int, int]] = []
    for index, product in enumerate(search_products):
        score = score_product(product, filters["search"])
        if filters["search"] and score == 0:
            continue
        if filters["category"] and product["category_id"] != filters["category"]:
            continue
        if filters["dietary"] and filters["dietary"] not in product["dietary_tags"]:
            continue
        if filters["size"] and not any(v["size_label"] == filters["size"] for v in product["variants"]):
            continue
        if filters["min_price"] is not None and product["price_inr"] < filters["min_price"]:
            continue
        if filters["max_price"] is not None and product["price_inr"] > filters["max_price"]:
            continue
        matches.append((product, index, score))

    if filters["sort"] == "price-low":
        matches.sort(key=lambda item: (item[0]["price_inr"], item[1]))
    elif filters["sort"] == "price-high":
        matches.sort(key=lambda item: (-item[0]["price_inr"], item[1]))
    elif filters["sort"] == "name":
        matches.sort(key=lambda item: (item[0]["name"].lower(), item[1]))
    else:
        matches.sort(key=lambda item: (-item[2], item[1]))

    sliced = matches[filters["offset"] : filters["offset"] + filters["limit"]]
    return {
        "products": [item[0] for item in sliced],
        "total": len(matches),
        "limit": filters["limit"],
        "offset": filters["offset"],
    }


def load_categories(database: sqlite3.Connection) -> list[dict[str, str]]:
    rows = database.execute(
        """
        SELECT category_id, name, description
        FROM categories
        WHERE is_demo = 1
        ORDER BY rowid
        """
    ).fetchall()
    return [
        {"category_id": row[0], "name": row[1], "description": row[2]}
        for row in rows
    ]
