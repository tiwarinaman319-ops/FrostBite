from __future__ import annotations

import json
import math
import re
import sqlite3
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Sequence, TypeVar

from backend.catalog import InputError, edit_distance_at_most_one, load_products, normalize_text
from backend.orders import calculate_delivery_eta
from backend.store import DB_LOCK

T = TypeVar("T")

PROJECT_ROOT = Path(__file__).resolve().parent.parent
RAG_DOCUMENTS_PATH = PROJECT_ROOT / "database" / "rag_documents.jsonl"
DEFAULT_CHUNK_SIZE = 16

_RAG_CACHE_LOCK = threading.Lock()
_RAG_CACHE: dict[Path, tuple[int, list[dict[str, Any]]]] = {}

STOPWORDS = {
    "a", "an", "and", "any", "are", "best", "can", "cream", "find", "flavor",
    "flavors", "flavour", "flavours", "for", "from", "give", "good", "have",
    "i", "ice", "icecream", "in", "inr", "is", "like", "looking", "me", "my",
    "need", "of", "on", "options", "or", "please", "price", "recommend",
    "recommendation", "recommendations", "rs", "rupees", "show", "some",
    "suggest", "that", "the", "to", "want", "what", "which", "with", "you",
}

NUT_INGREDIENT_RE = re.compile(
    r"\b(?:almond|almonds|cashew|cashews|hazelnut|hazelnuts|macadamia|pecan|pecans|"
    r"pistachio|pistachios|walnut|walnuts|peanut|peanuts|tree\s*nuts?|nuts?)\b"
)
PEANUT_INGREDIENT_RE = re.compile(r"\bpeanuts?\b")
DAIRY_INGREDIENT_RE = re.compile(r"\b(?:milk|skim\s+milk|condensed\s+milk|cream|brown\s+butter|butter)\b")
EGG_INGREDIENT_RE = re.compile(r"\beggs?\b")
SOY_INGREDIENT_RE = re.compile(r"\bsoya?\b")
WHEAT_INGREDIENT_RE = re.compile(r"\bwheat\b")

FRUIT_KEYWORDS = {
    "apple", "banana", "berries", "berry", "blackberry", "blackcurrant", "blueberry",
    "cherry", "citrus", "currant", "fig", "fruit", "fruity", "guava", "jamun",
    "lemon", "lime", "lychee", "mango", "alphonso", "melon", "orange", "passion",
    "passionfruit", "peach", "pear", "pineapple", "plum", "raspberry", "sorbet",
    "strawberry", "tropical", "watermelon",
}

CHOCOLATE_KEYWORDS = {
    "brownie", "choco", "chocolate", "cocoa", "fudge", "mocha", "truffle",
}

CONE_KEYWORDS = {"cone", "cones", "drumstick", "waffle cone"}
BAR_KEYWORDS = {"bar", "bars", "stick"}

TERM_EXPANSIONS: dict[str, tuple[str, ...]] = {
    "fruity": ("fruit", "sorbet", "berry", "mango", "strawberry", "raspberry"),
    "fruit": ("fruity", "sorbet", "puree"),
    "choco": ("chocolate", "cocoa"),
    "choc": ("chocolate", "cocoa"),
    "pista": ("pistachio",),
    "cones": ("cone", "drumstick"),
    "cone": ("cones", "drumstick"),
    "bars": ("bar",),
    "bar": ("bars",),
    "berries": ("berry",),
    "nondairy": ("non", "dairy", "vegan"),
    "vegan": ("plant", "oat", "coconut", "dairy"),
    "party": ("share", "pack", "cones", "bars"),
}


@dataclass(frozen=True)
class ParsedQuery:
    raw_query: str
    min_price: int | None = None
    max_price: int | None = None
    excluded_allergens: frozenset[str] = field(default_factory=frozenset)
    required_dietary: frozenset[str] = field(default_factory=frozenset)
    preferred_dietary: frozenset[str] = field(default_factory=frozenset)
    intent_categories: frozenset[str] = field(default_factory=frozenset)
    format_intents: frozenset[str] = field(default_factory=frozenset)
    keywords: tuple[str, ...] = ()
    expanded_terms: tuple[str, ...] = ()
    has_price_constraint: bool = False


def chunk_items(items: Sequence[T], chunk_size: int = DEFAULT_CHUNK_SIZE) -> list[list[T]]:
    """Split a sequence into fixed-size chunks for parallel scoring."""
    if chunk_size < 1:
        raise ValueError("chunk_size must be at least 1.")
    return [list(items[idx : idx + chunk_size]) for idx in range(0, len(items), chunk_size)]


def load_rag_documents(rag_path: Path = RAG_DOCUMENTS_PATH) -> list[dict[str, Any]]:
    """Load synthetic RAG knowledge documents from JSONL with thread-safe mtime caching."""
    resolved = rag_path.resolve()
    if not resolved.is_file():
        return []
    mtime_ns = resolved.stat().st_mtime_ns
    with _RAG_CACHE_LOCK:
        cached = _RAG_CACHE.get(resolved)
        if cached and cached[0] == mtime_ns:
            return cached[1]

    docs: list[dict[str, Any]] = []
    for line in resolved.read_text(encoding="utf-8").splitlines():
        stripped = line.strip()
        if not stripped:
            continue
        parsed = json.loads(stripped)
        if isinstance(parsed, dict) and parsed.get("is_demo", True):
            docs.append(parsed)

    with _RAG_CACHE_LOCK:
        _RAG_CACHE[resolved] = (mtime_ns, docs)
    return docs


def _strip_span(text: str, pattern: re.Pattern[str]) -> str:
    return pattern.sub(" ", text)


def parse_query(raw_query: str) -> ParsedQuery:
    """Extract price bounds, allergen exclusions, dietary/category intents, and search terms."""
    cleaned = raw_query.strip()
    if len(cleaned) > 300:
        raise InputError("AI query must be 300 characters or fewer.")

    lower = cleaned.lower()
    residual = lower

    min_price: int | None = None
    max_price: int | None = None
    has_price_constraint = False

    between_patterns = [
        re.compile(r"\b(?:between|from)\s*(?:₹|rs\.?|inr)?\s*(\d+)\s*(?:and|to|-)\s*(?:₹|rs\.?|inr)?\s*(\d+)\b"),
    ]
    for pat in between_patterns:
        for match in pat.finditer(lower):
            lo, hi = int(match.group(1)), int(match.group(2))
            if lo > hi:
                lo, hi = hi, lo
            min_price = lo if min_price is None else max(min_price, lo)
            max_price = hi if max_price is None else min(max_price, hi)
            has_price_constraint = True
        residual = _strip_span(residual, pat)

    max_patterns = [
        re.compile(
            r"(?:\b(?:under|below|less\s+than|up\s*to|upto|max(?:imum)?|within|at\s+most|budget(?:\s+of)?)|<=)\s*"
            r"(?:₹|rs\.?|inr)?\s*(\d+)\b"
        ),
        re.compile(r"\b(\d+)\s*(?:₹|rs\.?|inr)?\s*(?:or\s+less|and\s+under|or\s+below)\b"),
    ]
    for pat in max_patterns:
        for match in pat.finditer(residual):
            val = int(match.group(1))
            max_price = val if max_price is None else min(max_price, val)
            has_price_constraint = True
        residual = _strip_span(residual, pat)

    min_patterns = [
        re.compile(
            r"(?:\b(?:over|above|more\s+than|at\s+least|min(?:imum)?)|>=)\s*"
            r"(?:₹|rs\.?|inr)?\s*(\d+)\b"
        ),
    ]
    for pat in min_patterns:
        for match in pat.finditer(residual):
            val = int(match.group(1))
            min_price = val if min_price is None else max(min_price, val)
            has_price_constraint = True
        residual = _strip_span(residual, pat)

    excluded_allergens: set[str] = set()
    preferred_dietary: set[str] = set()

    allergen_rules: list[tuple[re.Pattern[str], tuple[str, ...]]] = [
        (
            re.compile(r"\b(?:tree[\s-]*nuts?[\s-]*free|no[\s-]+tree[\s-]*nuts?|without[\s-]+tree[\s-]*nuts?)\b"),
            ("tree_nuts",),
        ),
        (
            re.compile(
                r"\b(?:peanuts?[\s-]*free|no[\s-]+peanuts?|without[\s-]+peanuts?|"
                r"peanuts?[\s-]+allergy|allergic[\s-]+to[\s-]+peanuts?)\b"
            ),
            ("peanuts",),
        ),
        (
            re.compile(
                r"\b(?:nuts?[\s-]*free|no[\s-]+nuts?|without[\s-]+nuts?|free[\s-]+of[\s-]+nuts?|"
                r"avoid[\s-]+nuts?|nuts?[\s-]+allergy|allergic[\s-]+to[\s-]+nuts?)\b"
            ),
            ("tree_nuts", "peanuts"),
        ),
        (
            re.compile(
                r"\b(?:dairy[\s-]*free|non[\s-]*dairy|nondairy|no[\s-]+dairy|without[\s-]+dairy|"
                r"dairy[\s-]+allergy|milk[\s-]*free|no[\s-]+milk|without[\s-]+milk|"
                r"milk[\s-]+allergy|lactose[\s-]*free|no[\s-]+lactose)\b"
            ),
            ("milk",),
        ),
        (
            re.compile(r"\b(?:eggless|egg[\s-]*free|no[\s-]+eggs?|without[\s-]+eggs?|eggs?[\s-]+allergy)\b"),
            ("eggs",),
        ),
        (
            re.compile(r"\b(?:soy[\s-]*free|soya[\s-]*free|no[\s-]+soy|without[\s-]+soy|soy[\s-]+allergy)\b"),
            ("soy",),
        ),
        (
            re.compile(
                r"\b(?:wheat[\s-]*free|no[\s-]+wheat|without[\s-]+wheat|wheat[\s-]+allergy|"
                r"gluten[\s-]*free|no[\s-]+gluten|without[\s-]+gluten)\b"
            ),
            ("wheat",),
        ),
    ]
    for pat, allergen_keys in allergen_rules:
        if pat.search(residual):
            excluded_allergens.update(allergen_keys)
            if "milk" in allergen_keys:
                preferred_dietary.update(("non-dairy", "dairy-free"))
            residual = _strip_span(residual, pat)

    required_dietary: set[str] = set()
    if re.search(r"\b(?:vegan|plant[\s-]*based)\b", lower):
        required_dietary.add("vegan")
        preferred_dietary.update(("vegan", "dairy-free", "non-dairy"))

    if re.search(r"\b(?:light|low[\s-]*cal(?:orie)?|skinny)\b", lower):
        preferred_dietary.add("light")

    intent_categories: set[str] = set()
    if re.search(r"\b(?:chocolate|choco|choc|cocoa|fudge|brownie|mocha)\b", residual):
        intent_categories.add("chocolate")
    if re.search(
        r"\b(?:fruit|fruity|berry|berries|sorbet|tropical|citrus|mango|strawberry|strawberries|"
        r"raspberry|raspberries|blueberry|peach|pear|passionfruit|passion[\s-]*fruit|lychee|"
        r"guava|pineapple|watermelon|orange|lemon|jamun|plum|fig|apple|banana|currant)\b",
        residual,
    ):
        intent_categories.add("fruit")
    if not ({"tree_nuts", "peanuts"} & excluded_allergens) and re.search(
        r"\b(?:nut|nuts|nutty|almond|pecan|cashew|walnut|hazelnut|macadamia|pistachio|pista|peanut)\b",
        residual,
    ):
        intent_categories.add("nut")
    if re.search(r"\b(?:classic|kulfi|vanilla|caramel|chai|coffee|cookies?)\b", residual):
        intent_categories.add("classic")
    if re.search(r"\b(?:seasonal|festive|spice|spiced|gingerbread|pumpkin|saffron)\b", residual):
        intent_categories.add("seasonal")

    format_intents: set[str] = set()
    if re.search(r"\b(?:cones?|drumstick)\b", residual):
        format_intents.add("cones")
    if re.search(r"\b(?:bars?|stick)\b", residual):
        format_intents.add("bars")
    if re.search(r"\b(?:party|parties|sharing|share|group|crowd|family|celebration|gathering|pack)\b", residual):
        format_intents.add("party")

    raw_tokens = [tok for tok in normalize_text(residual).split(" ") if tok and tok not in STOPWORDS]
    keywords = tuple(dict.fromkeys(raw_tokens))

    expanded: list[str] = list(keywords)
    for tok in keywords:
        if len(tok) > 3 and tok.endswith("s"):
            expanded.append(tok[:-1])
        for alias in TERM_EXPANSIONS.get(tok, ()):
            expanded.append(alias)
    if "vegan" in required_dietary and "vegan" not in expanded:
        expanded.append("vegan")
    expanded_terms = tuple(dict.fromkeys(expanded))

    return ParsedQuery(
        raw_query=cleaned,
        min_price=min_price,
        max_price=max_price,
        excluded_allergens=frozenset(excluded_allergens),
        required_dietary=frozenset(required_dietary),
        preferred_dietary=frozenset(preferred_dietary),
        intent_categories=frozenset(intent_categories),
        format_intents=frozenset(format_intents),
        keywords=keywords,
        expanded_terms=expanded_terms,
        has_price_constraint=has_price_constraint,
    )


def _product_has_allergen(product: dict[str, Any], allergen_key: str) -> bool:
    allergens = {str(a).lower() for a in product.get("allergens", [])}
    dietary = {str(d).lower() for d in product.get("dietary_tags", [])}
    name_and_ing = " ".join(
        [str(product.get("name", "")), *(str(i) for i in product.get("ingredients", []))]
    ).lower()

    if allergen_key == "tree_nuts":
        return (
            "tree nuts" in allergens
            or "contains-nuts" in dietary
            or product.get("category_id") == "nut"
            or bool(NUT_INGREDIENT_RE.search(name_and_ing))
        )
    if allergen_key == "peanuts":
        return "peanuts" in allergens or bool(PEANUT_INGREDIENT_RE.search(name_and_ing))
    if allergen_key == "milk":
        return "milk" in allergens or bool(DAIRY_INGREDIENT_RE.search(name_and_ing))
    if allergen_key == "eggs":
        return "eggs" in allergens or bool(EGG_INGREDIENT_RE.search(name_and_ing))
    if allergen_key == "soy":
        return "soy" in allergens or bool(SOY_INGREDIENT_RE.search(name_and_ing))
    if allergen_key == "wheat":
        return "wheat" in allergens or bool(WHEAT_INGREDIENT_RE.search(name_and_ing))
    return allergen_key in allergens


def _product_passes_constraints(product: dict[str, Any], parsed: ParsedQuery) -> bool:
    variants = product.get("variants", [])
    if not any(v.get("stock_qty", 0) > 0 for v in variants):
        return False

    price = int(product.get("price_inr", 0))
    if parsed.max_price is not None and price > parsed.max_price:
        return False
    if parsed.min_price is not None and price < parsed.min_price:
        return False

    for allergen_key in parsed.excluded_allergens:
        if _product_has_allergen(product, allergen_key):
            return False

    if "vegan" in parsed.required_dietary:
        dietary = {str(d).lower() for d in product.get("dietary_tags", [])}
        if "vegan" not in dietary and product.get("category_id") != "vegan":
            return False

    return True


def _tokenize_product(product: dict[str, Any]) -> list[str]:
    name_tokens = normalize_text(product.get("name", "")).split()
    meta_tokens = normalize_text(
        " ".join(
            [
                str(product.get("category_id", "")),
                " ".join(str(s) for s in product.get("synonyms", [])),
                " ".join(str(d) for d in product.get("dietary_tags", [])),
            ]
        )
    ).split()
    body_tokens = normalize_text(
        " ".join(
            [
                str(product.get("flavor_profile", "")),
                str(product.get("description", "")),
                " ".join(str(i) for i in product.get("ingredients", [])),
            ]
        )
    ).split()
    # Weight product name (3x) and structured metadata (2x) for sharper BM25 term frequencies.
    return (name_tokens * 3) + (meta_tokens * 2) + body_tokens


def _tokenize_rag_doc(doc: dict[str, Any]) -> list[str]:
    title_tokens = normalize_text(doc.get("title", "")).split()
    tag_tokens = normalize_text(
        " ".join(
            [
                str(doc.get("document_type", "")),
                " ".join(str(t) for t in doc.get("tags", [])),
                " ".join(str(c) for c in doc.get("related_category_ids", [])),
            ]
        )
    ).split()
    body_tokens = normalize_text(doc.get("body", "")).split()
    return (title_tokens * 2) + (tag_tokens * 2) + body_tokens


def _compute_idf(tokenized_docs: Sequence[Sequence[str]]) -> tuple[dict[str, float], float]:
    num_docs = len(tokenized_docs)
    if num_docs == 0:
        return {}, 1.0

    doc_freq: dict[str, int] = {}
    total_len = 0
    for tokens in tokenized_docs:
        total_len += len(tokens)
        for term in set(tokens):
            doc_freq[term] = doc_freq.get(term, 0) + 1

    avgdl = max(1.0, total_len / num_docs)
    idf = {
        term: math.log(1.0 + (num_docs - freq + 0.5) / (freq + 0.5))
        for term, freq in doc_freq.items()
    }
    return idf, avgdl


def _bm25_score(
    doc_tokens: Sequence[str],
    query_terms: Sequence[str],
    idf: dict[str, float],
    avgdl: float,
    k1: float = 1.5,
    b: float = 0.75,
) -> float:
    if not doc_tokens or not query_terms:
        return 0.0

    tf: dict[str, int] = {}
    for tok in doc_tokens:
        tf[tok] = tf.get(tok, 0) + 1

    doc_len = len(doc_tokens)
    score = 0.0
    unique_doc_tokens = list(tf.keys())
    for term in query_terms:
        freq = tf.get(term, 0)
        if freq > 0:
            term_idf = idf.get(term, 1.0)
            denom = freq + k1 * (1.0 - b + b * (doc_len / avgdl))
            score += term_idf * ((freq * (k1 + 1.0)) / denom)
            continue
        if len(term) >= 4:
            if any(tok.startswith(term) for tok in unique_doc_tokens):
                score += 0.65
            elif any(edit_distance_at_most_one(term, tok) for tok in unique_doc_tokens):
                score += 0.35
    return score


def _matches_intent_flags(product: dict[str, Any], doc_tokens_set: set[str]) -> dict[str, bool]:
    category_id = str(product.get("category_id", "")).lower()
    text_blob = normalize_text(
        " ".join(
            [
                str(product.get("name", "")),
                str(product.get("description", "")),
                str(product.get("flavor_profile", "")),
                " ".join(str(s) for s in product.get("synonyms", [])),
                " ".join(str(i) for i in product.get("ingredients", [])),
            ]
        )
    )
    return {
        "chocolate": category_id == "chocolate" or bool(CHOCOLATE_KEYWORDS & doc_tokens_set),
        "fruit": category_id == "fruit" or bool(FRUIT_KEYWORDS & doc_tokens_set),
        "nut": category_id == "nut" or bool(NUT_INGREDIENT_RE.search(text_blob)),
        "classic": category_id == "classic",
        "seasonal": category_id == "seasonal",
        "cones": "cone" in doc_tokens_set or "cones" in doc_tokens_set or "drumstick" in doc_tokens_set,
        "bars": "bar" in doc_tokens_set or "bars" in doc_tokens_set or "stick" in doc_tokens_set,
        "party": (
            "pack" in doc_tokens_set
            or "6" in doc_tokens_set
            or "cone" in doc_tokens_set
            or "cones" in doc_tokens_set
            or "bar" in doc_tokens_set
            or "bars" in doc_tokens_set
            or any(
                v.get("size_label") == "Share tub" and v.get("stock_qty", 0) > 0
                for v in product.get("variants", [])
            )
        ),
    }


def _score_product_chunk(
    chunk: list[tuple[dict[str, Any], list[str]]],
    parsed: ParsedQuery,
    idf: dict[str, float],
    avgdl: float,
) -> list[tuple[dict[str, Any], float, dict[str, bool]]]:
    results: list[tuple[dict[str, Any], float, dict[str, bool]]] = []
    for product, tokens in chunk:
        if not _product_passes_constraints(product, parsed):
            continue

        token_set = set(tokens)
        flags = _matches_intent_flags(product, token_set)

        if "cones" in parsed.format_intents and not flags["cones"]:
            continue
        if "bars" in parsed.format_intents and not flags["bars"]:
            continue
        if "chocolate" in parsed.intent_categories and not flags["chocolate"]:
            continue

        bm25 = _bm25_score(tokens, parsed.expanded_terms, idf, avgdl)
        score = bm25

        dietary_tags = {str(d).lower() for d in product.get("dietary_tags", [])}
        if parsed.preferred_dietary & dietary_tags:
            score += 2.0 * len(parsed.preferred_dietary & dietary_tags)

        cat = str(product.get("category_id", "")).lower()
        if cat in parsed.intent_categories:
            score += 2.5

        if "fruit" in parsed.intent_categories and flags["fruit"]:
            score += 3.5
        if "chocolate" in parsed.intent_categories and flags["chocolate"]:
            score += 2.5
        if "cones" in parsed.format_intents and flags["cones"]:
            score += 4.0
        if "bars" in parsed.format_intents and flags["bars"]:
            score += 4.0
        if "party" in parsed.format_intents and flags["party"]:
            share_stock = max(
                (v.get("stock_qty", 0) for v in product.get("variants", []) if v.get("size_label") == "Share tub"),
                default=0,
            )
            pack_bonus = 3.0 if ("pack" in token_set or flags["cones"] or flags["bars"]) else 1.5
            score += pack_bonus + min(share_stock, 20) * 0.05

        if not parsed.raw_query:
            total_stock = sum(v.get("stock_qty", 0) for v in product.get("variants", []))
            score += 1.0 + min(total_stock, 100) * 0.01

        results.append((product, score, flags))
    return results


def _score_rag_chunk(
    chunk: list[tuple[dict[str, Any], list[str]]],
    parsed: ParsedQuery,
    idf: dict[str, float],
    avgdl: float,
    excluded_product_ids: set[str],
    top_product_ids: list[str],
    top_categories: set[str],
) -> list[tuple[dict[str, Any], float]]:
    results: list[tuple[dict[str, Any], float]] = []
    for doc, tokens in chunk:
        related_pids = [str(pid) for pid in doc.get("related_product_ids", [])]
        if related_pids and any(pid in excluded_product_ids for pid in related_pids):
            continue

        score = _bm25_score(tokens, parsed.expanded_terms, idf, avgdl)
        doc_id = str(doc.get("document_id", ""))
        doc_type = str(doc.get("document_type", ""))
        related_cats = {str(c).lower() for c in doc.get("related_category_ids", [])}

        for rank_idx, pid in enumerate(top_product_ids):
            if pid in related_pids:
                score += 4.0 - rank_idx * 0.5

        if doc_type == "faq":
            if doc_id == "doc-faq-allergens" and parsed.excluded_allergens:
                score += 5.0
            if doc_id == "doc-faq-vegan" and (
                "vegan" in parsed.required_dietary or "non-dairy" in parsed.preferred_dietary
            ):
                score += 5.0
            if doc_id == "doc-faq-price" and parsed.has_price_constraint:
                score += 3.5
            if doc_id == "doc-faq-ordering" and ("party" in parsed.format_intents or not parsed.raw_query):
                score += 3.0
            if doc_id == "doc-faq-availability" and (
                parsed.format_intents or "stock" in parsed.expanded_terms or not parsed.raw_query
            ):
                score += 2.5
            if doc_id == "doc-faq-ingredients" and (
                "ingredient" in parsed.expanded_terms or "ingredients" in parsed.expanded_terms
            ):
                score += 4.0
            if doc_id == "doc-faq-storage" and any(k.startswith("stor") for k in parsed.expanded_terms):
                score += 4.5
            if score == 0.0 and (not top_categories or (top_categories & related_cats)):
                if doc_id == "doc-faq-availability":
                    score += 0.6
                elif doc_id == "doc-faq-ordering":
                    score += 0.5
                elif doc_id == "doc-faq-ingredients":
                    score += 0.4

        if score > 0.0:
            results.append((doc, score))
    return results


def _format_reply(
    parsed: ParsedQuery,
    recommendations: list[dict[str, Any]],
    rag_hints: list[dict[str, Any]],
) -> str:
    if not recommendations:
        return (
            "No active FrostBite flavours matched every constraint in your request. "
            "Try loosening a price limit or dietary filter to explore more scoops."
        )

    summary_parts: list[str] = []
    if "vegan" in parsed.required_dietary:
        summary_parts.append("vegan")
    elif "non-dairy" in parsed.preferred_dietary:
        summary_parts.append("dairy-free")
    if "tree_nuts" in parsed.excluded_allergens:
        summary_parts.append("nut-free")
    elif "peanuts" in parsed.excluded_allergens:
        summary_parts.append("peanut-free")
    if "eggs" in parsed.excluded_allergens:
        summary_parts.append("eggless")
    if parsed.intent_categories:
        summary_parts.append("/".join(sorted(parsed.intent_categories)))
    if parsed.format_intents:
        summary_parts.append("/".join(sorted(parsed.format_intents)))
    if parsed.max_price is not None:
        summary_parts.append(f"under ₹{parsed.max_price}")
    if parsed.min_price is not None:
        summary_parts.append(f"from ₹{parsed.min_price}")

    picks = ", ".join(f"{item['name']} (₹{item['price_inr']})" for item in recommendations)
    prefix = f"Top {' '.join(summary_parts)} picks: " if summary_parts else "Top FrostBite picks: "
    reply = f"{prefix}{picks}."
    if rag_hints:
        reply += f" Tip: {rag_hints[0]['title']}"
    return reply


PINCODE_IN_QUERY_RE = re.compile(r"\b([1-9][0-9]{5})\b")

OFF_TOPIC_RE = re.compile(
    r"\b(?:"
    r"python|javascript|typescript|java|c\+\+|html|css|sql|react|nodejs|django|flask|fastapi|"
    r"coding|programming|programmer|developer|algorithm|debug|regex|source\s+code|write\s+code|"
    r"software|github|docker|linux|kubernetes|machine\s+learning|neural\s+network|"
    r"math|mathematics|algebra|calculus|geometry|trigonometry|equation|integral|derivative|"
    r"homework|assignment|essay|thesis|exam|syllabus|"
    r"politics|political|election|president|prime\s+minister|parliament|government|senate|ceo|founder|"
    r"movie|movies|film|cinema|netflix|anime|series|song|songs|music|lyrics|celebrity|actor|"
    r"weather|forecast|rain|humidity|climate|cricket|football|soccer|ipl|fifa|"
    r"bitcoin|crypto|cryptocurrency|stock\s+market|forex|"
    r"physics|chemistry|biology|quantum|gravity|history|geography|capital\s+of|"
    r"poem|story|riddle|horoscope|astrology|translate|translation|"
    r"tell\s+(?:me\s+)?a\s+joke|jokes?|who\s+invented|who\s+discovered|who\s+is\s+the|"
    r"pizza|burger|biryani|sushi|pasta|iphone|laptop"
    r")\b"
)
MATH_EXPR_RE = re.compile(r"(?:^|\s)\d+\s*[+\-*/^=]\s*\d+(?:\s|$)")

THANKS_RE = re.compile(r"\b(?:thanks|thank\s+you|thx|ty|appreciated)\b")
WHO_ARE_YOU_RE = re.compile(
    r"\b(?:who\s+are\s+you|what\s+are\s+you|who\s+is\s+frosty|introduce\s+yourself|your\s+name)\b"
)
HOW_ARE_YOU_RE = re.compile(
    r"\b(?:how\s+are\s+you|how\s+r\s+u|how\s+are\s+u|how\s+is\s+it\s+going|how['’]s\s+it\s+going|what['’]?s\s+up|sup)\b"
)
GREETING_RE = re.compile(
    r"\b(?:hi|hello|hey|hiya|heya|namaste|good\s+morning|good\s+afternoon|good\s+evening|bye|goodbye)\b"
)

DOMAIN_WORDS_RE = re.compile(
    r"\b(?:"
    r"frostbite|ice\s*cream|icecream|gelato|sorbet|kulfi|scoop|scoops|tub|tubs|pint|"
    r"flavour|flavours|flavor|flavors|dessert|desserts|sweet|creamy|creamery|menu|catalog|catalogue|"
    r"allergen|allergens|allergy|allergic|ingredient|ingredients|storage|freezer|dry\s+ice|"
    r"stock|available|availability|vegetarian|vegan|dairy|milk|sugar|nut|nuts|cone|cones|bar|bars|"
    r"sundae|waffle|caramel|vanilla|chocolate|mango|berry|berries|coffee|chai|matcha|coconut|"
    r"pistachio|almond|hazelnut|brownie|fudge|cheesecake"
    r")\b"
)

PROCEDURAL_PHRASE_RE = re.compile(
    r"\b(?:how\s+to|how\s+do\s+i|how\s+does|how\s+can\s+i|how\s+long|how\s+fast|"
    r"where\s+do\s+i|where\s+is|steps?|guide|help|tutorial|works?|fee|free\s+delivery|eta|track)\b"
)

GUIDE_RULES: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("otp", re.compile(r"\b(?:otp|one[\s-]*time|verify[\s-]+delivery|delivery[\s-]+verification)\b")),
    ("cancel", re.compile(r"\b(?:cancel|cancellation|refund)\b")),
    ("payment", re.compile(r"\b(?:payment|payments|pay|upi|cod|cash\s+on\s+delivery|card\s+payment|cvv)\b")),
    ("pincode", re.compile(r"\b(?:pincode|pin\s*code|postal|zip)\b")),
    ("address", re.compile(r"\b(?:address|addresses|saved\s+address|delivery\s+address)\b")),
    ("delivery", re.compile(r"\b(?:delivery|deliver|eta|dispatch|shipping|how\s+fast|how\s+long|track|tracking|delivery\s+fee|free\s+delivery)\b")),
    ("avatar", re.compile(r"\b(?:avatar|avatars|frosty\s+mood|profile\s+icon)\b")),
    ("login", re.compile(r"\b(?:login|log\s+in|signin|sign\s+in|signup|sign\s+up|register|account|profile|google\s+login|demo\s+login|logout|password)\b")),
    ("order", re.compile(r"\b(?:how\s+to\s+order|how\s+do\s+i\s+order|place\s+(?:an\s+)?order|ordering|checkout|cart|bag|order)\b")),
    ("general_help", re.compile(r"\b(?:help|guide|website\s+guide|how\s+does\s+(?:this|frostbite|the\s+site)\s+work)\b")),
)

GUIDE_FOLLOW_UPS: dict[str, list[str]] = {
    "order": ["How does Delivery OTP work?", "What payment methods are accepted?", "Vegan fruity under ₹400"],
    "otp": ["How to cancel an order?", "Check delivery ETA for 400053", "How to save my address?"],
    "delivery": ["How does Delivery OTP work?", "How to save my address?", "Party cones & tubs"],
    "pincode": ["How to save my address?", "How does Delivery OTP work?", "Best flavours under ₹200"],
    "cancel": ["How to place an order?", "How does Delivery OTP work?", "What payment methods are accepted?"],
    "payment": ["How to place an order?", "How to cancel an order?", "Vegan fruity under ₹400"],
    "address": ["Check delivery ETA for 400053", "How does Delivery OTP work?", "How to place an order?"],
    "login": ["How to change Frosty avatar?", "How to save my address?", "How to place an order?"],
    "avatar": ["How to login or use demo?", "How to save my address?", "Nut-free chocolate"],
    "general_help": ["How to place an order?", "How does Delivery OTP work?", "Vegan fruity under ₹400"],
}


def _has_product_signal(parsed: ParsedQuery, lower: str) -> bool:
    return bool(
        parsed.excluded_allergens
        or parsed.required_dietary
        or parsed.preferred_dietary
        or parsed.intent_categories
        or parsed.format_intents
        or parsed.has_price_constraint
        or DOMAIN_WORDS_RE.search(lower)
    )


def _detect_guide_topic(parsed: ParsedQuery, lower: str) -> str | None:
    if PINCODE_IN_QUERY_RE.search(lower):
        return "pincode"
    matched_topic: str | None = None
    for topic, pattern in GUIDE_RULES:
        if pattern.search(lower):
            matched_topic = topic
            break
    if not matched_topic:
        return None

    # Allow flavour queries that casually say "order" or "delivery" (e.g. "vegan ice cream to order")
    # to still recommend products unless the user asked a procedural store question.
    if matched_topic in {"order", "delivery", "general_help"} and _has_product_signal(parsed, lower):
        if not PROCEDURAL_PHRASE_RE.search(lower):
            return None
    return matched_topic


def _build_guide_reply(topic: str, lower: str) -> str:
    if topic == "otp":
        return (
            "Here is how FrostBite Delivery OTP verification works:\n"
            "1. When you place an order, FrostBite generates a unique 4-digit Delivery OTP and dispatches an SMS to your 10-digit mobile number.\n"
            "2. You can view your Order Number (FB-XXXXXXXX) and 4-digit OTP anytime inside the Orders drawer.\n"
            "3. When our cold-chain rider arrives, share the 4-digit OTP or enter it on the Delivery OTP page with your Order Number and phone number.\n"
            "4. Once verified, your order immediately updates to Delivered · OTP Verified ✓."
        )
    if topic == "cancel":
        return (
            "Here is how to cancel a FrostBite order:\n"
            "1. Sign in and open the Orders panel from the top navigation bar.\n"
            "2. Locate your active order within 2 minutes of placing it.\n"
            "3. Click Cancel order before the 2-minute window ends and before Delivery OTP verification.\n"
            "4. Your order is marked cancelled and all scoop stock is automatically restored."
        )
    if topic == "payment":
        return (
            "Here is how payments work at FrostBite Creamery:\n"
            "1. Add your favourite scoops to the Cart and open checkout.\n"
            "2. Choose UPI (enter a valid UPI ID such as name@okaxis), Card (13–19 digit card, MM/YY expiry, CVV), or Cash on Delivery (tick the COD confirmation box).\n"
            "3. Enter your 10-digit mobile number for Delivery OTP dispatch.\n"
            "4. Subtotals of ₹499 or more unlock free cold-chain delivery; orders under ₹499 have a ₹39 delivery fee."
        )
    if topic == "pincode":
        pin_match = PINCODE_IN_QUERY_RE.search(lower)
        eta_note = ""
        if pin_match:
            eta = calculate_delivery_eta(pin_match.group(1))
            eta_note = (
                f"Estimated ETA for pincode {eta['pincode']}: {eta['minMinutes']}–{eta['maxMinutes']} mins "
                f"({eta['zone']}).\n"
            )
        return (
            f"{eta_note}"
            "How FrostBite pincode delivery ETA works:\n"
            "1. Enter your 6-digit pincode in your Account profile or during checkout.\n"
            "2. Andheri Hub Express (400053, 400057–400060, 400069, 400093, 400099) arrives in 12–16 mins.\n"
            "3. Nearby Mumbai (400049–400079, 400090–400104) arrives in 18–24 mins; South/Central Mumbai (400001–400048) arrives in 25–35 mins.\n"
            "4. Other valid 6-digit pincodes are served via Extended Cold-Chain in 40–55 mins."
        )
    if topic == "address":
        return (
            "Here is how to save and reuse your delivery address:\n"
            "1. Sign in and open your Account profile panel.\n"
            "2. Enter your street/flat Address (5–200 characters), optional Area, 6-digit Pincode, and 10-digit Phone number.\n"
            "3. Save your profile—FrostBite stores it and immediately calculates your pincode's dynamic ETA.\n"
            "4. Any new address or pincode entered at checkout is also saved automatically for future orders."
        )
    if topic == "delivery":
        return (
            "Here is how FrostBite −18°C Dry-Ice Express delivery works:\n"
            "1. Every order is sealed with dry-ice thermal insulation and dispatched from our Mumbai cold-chain dark store.\n"
            "2. Delivery ETA adjusts automatically by pincode (12–16 mins in Andheri Hub, 18–24 mins nearby Mumbai, 25–35 mins South/Central Mumbai, 40–55 mins extended zones).\n"
            "3. Delivery is FREE on orders ₹499 and above (₹39 flat fee below ₹499).\n"
            "4. Track live milestones in Orders and share your 4-digit SMS OTP when the rider arrives."
        )
    if topic == "avatar":
        return (
            "Here is how to customize your Frosty avatar:\n"
            "1. Sign in to your FrostBite account and open the Account profile panel.\n"
            "2. Pick one of the 6 Frosty moods: wave, peek, celebrate, oops, thinking, or sleepy.\n"
            "3. Save your profile to update your Frosty avatar across your session."
        )
    if topic == "login":
        return (
            "Here is how to sign in or create a FrostBite account:\n"
            "1. Click the Account / Login button in the header (or visit the Login page).\n"
            "2. Register with your email, username (3–30 characters), name, and an 8+ character password, or sign in with your email/username.\n"
            "3. For quick testing, click Demo Sign-In (or use Google Sign-In when configured).\n"
            "4. Signing in syncs your cart, saved address, pincode ETA, and live order tracking."
        )
    if topic == "order":
        return (
            "Here is how to place an order on FrostBite Creamery:\n"
            "1. Browse the menu or ask Frosty AI for flavour picks (e.g. vegan, nut-free, or under ₹400).\n"
            "2. Select a size (Mini, Regular, or Share tub) and click Add to cart.\n"
            "3. Open your Cart, sign in, and confirm your delivery address, 6-digit pincode, and 10-digit phone number.\n"
            "4. Choose UPI, Card, or Cash on Delivery and click Pay & Place Express Order (free delivery at ₹499+).\n"
            "5. Track your cold-chain milestones and share the 4-digit SMS Delivery OTP with your rider."
        )
    return (
        "Here is what I can help you with on FrostBite Creamery:\n"
        "1. Discover scoops by flavour, allergen filter (nut-free, dairy-free, eggless, vegan), or INR budget.\n"
        "2. Check pincode-based cold-chain delivery ETAs and free delivery rules (₹499+).\n"
        "3. Walk you step-by-step through ordering, UPI/Card/COD payments, saving addresses, Delivery OTP verification, and 2-minute order cancellation."
    )


def _classify_greeting_reply(lower: str) -> str | None:
    if THANKS_RE.search(lower):
        return (
            "You're very welcome! Frosty is always happy to help at FrostBite Creamery. "
            "Ask me anytime for scoop recommendations, allergy-safe picks, or delivery help!"
        )
    if WHO_ARE_YOU_RE.search(lower):
        return (
            "I'm Frosty, your FrostBite Creamery assistant! I help you find scoops by flavour, "
            "budget, or allergy filters, check Mumbai pincode delivery ETAs, and guide you through ordering and Delivery OTPs."
        )
    if HOW_ARE_YOU_RE.search(lower):
        return (
            "I'm Frosty, chilling at a crisp −18°C and feeling scoop-tastic! "
            "What FrostBite flavours are you craving today, or can I help you with an order or pincode ETA?"
        )
    if GREETING_RE.search(lower):
        return (
            "Hey there! Welcome to FrostBite Creamery — I'm Frosty! "
            "Tell me your favourite flavours, dietary preferences, or budget, or ask how ordering, pincode delivery ETA, or OTP verification works."
        )
    return None


def _build_recommend_follow_ups(parsed: ParsedQuery, query: str, recommendations: list[dict[str, Any]]) -> list[str]:
    candidates: list[str] = []
    if not recommendations:
        candidates.extend(["Vegan fruity under ₹400", "Nut-free chocolate", "Party cones & tubs"])
    else:
        if parsed.excluded_allergens:
            candidates.append("How are allergens handled?")
        if parsed.has_price_constraint:
            candidates.append("Cones & sundae packs")
        if "vegan" not in parsed.required_dietary:
            candidates.append("Vegan fruity under ₹400")
        if "chocolate" not in parsed.intent_categories:
            candidates.append("Nut-free chocolate")
        candidates.extend(["How to place an order?", "Check delivery ETA for 400053"])

    normalized_query = query.strip().lower()
    deduped: list[str] = []
    for prompt in candidates:
        if prompt.lower() != normalized_query and prompt not in deduped:
            deduped.append(prompt)
        if len(deduped) == 3:
            break
    return deduped


def _off_topic_response(started_ns: int) -> dict[str, Any]:
    elapsed_ms = round((time.perf_counter_ns() - started_ns) / 1_000_000, 2)
    return {
        "intent": "off_topic",
        "reply": (
            "I'm Frosty, the FrostBite Creamery assistant — I only help with FrostBite Creamery "
            "ice cream flavours, dietary and allergy filters, budgets, Mumbai pincode delivery ETAs, "
            "orders, OTP verification, and store guidance!"
        ),
        "recommendations": [],
        "ragHints": [],
        "followUps": [
            "Vegan fruity under ₹400",
            "How do I place an order?",
            "Check delivery ETA for 400053",
        ],
        "chunksProcessed": 0,
        "elapsedMs": elapsed_ms,
    }


def recommend_products(
    database: sqlite3.Connection,
    query: str = "",
    *,
    rag_path: Path = RAG_DOCUMENTS_PATH,
    chunk_size: int = DEFAULT_CHUNK_SIZE,
    max_recommendations: int = 4,
    max_rag_hints: int = 2,
) -> dict[str, Any]:
    """Recommend products, answer store guides, and enforce FrostBite-only guardrails."""
    started_ns = time.perf_counter_ns()
    parsed = parse_query(query)
    lower = parsed.raw_query.lower()

    if lower:
        has_product = _has_product_signal(parsed, lower)
        guide_topic = _detect_guide_topic(parsed, lower)

        if (OFF_TOPIC_RE.search(lower) or MATH_EXPR_RE.search(lower)) and not has_product:
            return _off_topic_response(started_ns)

        if guide_topic is not None:
            rag_docs = load_rag_documents(rag_path)
            guide_rag_hints: list[dict[str, Any]] = []
            doc_id_by_topic = {
                "order": "doc-faq-ordering",
                "payment": "doc-faq-ordering",
                "cancel": "doc-faq-ordering",
                "delivery": "doc-faq-storage",
                "pincode": "doc-faq-storage",
                "address": "doc-faq-storage",
            }
            target_doc_id = doc_id_by_topic.get(guide_topic)
            if target_doc_id:
                for doc in rag_docs:
                    if doc.get("document_id") == target_doc_id:
                        guide_rag_hints.append(
                            {
                                "documentId": doc["document_id"],
                                "title": doc["title"],
                                "body": doc["body"],
                                "documentType": doc["document_type"],
                                "tags": list(doc.get("tags", [])),
                                "score": 1.0,
                            }
                        )
                        break
            elapsed_ms = round((time.perf_counter_ns() - started_ns) / 1_000_000, 2)
            return {
                "intent": "guide",
                "reply": _build_guide_reply(guide_topic, lower),
                "recommendations": [],
                "ragHints": guide_rag_hints,
                "followUps": list(GUIDE_FOLLOW_UPS.get(guide_topic, GUIDE_FOLLOW_UPS["general_help"])),
                "chunksProcessed": len(chunk_items(rag_docs, chunk_size=chunk_size)),
                "elapsedMs": elapsed_ms,
            }

        if not has_product:
            greeting_reply = _classify_greeting_reply(lower)
            if greeting_reply is not None:
                elapsed_ms = round((time.perf_counter_ns() - started_ns) / 1_000_000, 2)
                return {
                    "intent": "greeting",
                    "reply": greeting_reply,
                    "recommendations": [],
                    "ragHints": [],
                    "followUps": [
                        "Vegan fruity under ₹400",
                        "How do I place an order?",
                        "Check delivery ETA for 400053",
                    ],
                    "chunksProcessed": 0,
                    "elapsedMs": elapsed_ms,
                }

    with DB_LOCK:
        products = load_products(database)

    rag_docs = load_rag_documents(rag_path)

    tokenized_products = [(product, _tokenize_product(product)) for product in products]
    product_idf, product_avgdl = _compute_idf([tokens for _, tokens in tokenized_products])
    product_chunks = chunk_items(tokenized_products, chunk_size=chunk_size)

    tokenized_rag = [(doc, _tokenize_rag_doc(doc)) for doc in rag_docs]
    rag_idf, rag_avgdl = _compute_idf([tokens for _, tokens in tokenized_rag])
    rag_chunks = chunk_items(tokenized_rag, chunk_size=chunk_size)

    scored_products: list[tuple[dict[str, Any], float, dict[str, bool]]] = []
    if product_chunks:
        workers = min(4, len(product_chunks))
        with ThreadPoolExecutor(max_workers=workers) as executor:
            for chunk_result in executor.map(
                lambda c: _score_product_chunk(c, parsed, product_idf, product_avgdl),
                product_chunks,
            ):
                scored_products.extend(chunk_result)

    if "fruit" in parsed.intent_categories:
        fruit_matches = [item for item in scored_products if item[2]["fruit"]]
        if fruit_matches:
            scored_products = fruit_matches

    if parsed.keywords and not (parsed.intent_categories or parsed.format_intents or parsed.required_dietary):
        positive_matches = [item for item in scored_products if item[1] > 0.0]
        if positive_matches:
            scored_products = positive_matches
        else:
            scored_products = []

    if lower and not scored_products and not _has_product_signal(parsed, lower):
        return _off_topic_response(started_ns)

    scored_products.sort(key=lambda item: (-item[1], int(item[0]["price_inr"]), str(item[0]["name"]).lower()))
    recommendations = [item[0] for item in scored_products[:max_recommendations]]

    excluded_product_ids = {
        str(product["product_id"])
        for product in products
        if not _product_passes_constraints(product, parsed)
    }
    top_product_ids = [str(p["product_id"]) for p in recommendations]
    top_categories = {str(p["category_id"]).lower() for p in recommendations}

    scored_rag: list[tuple[dict[str, Any], float]] = []
    if rag_chunks:
        workers = min(4, len(rag_chunks))
        with ThreadPoolExecutor(max_workers=workers) as executor:
            for chunk_result in executor.map(
                lambda c: _score_rag_chunk(
                    c,
                    parsed,
                    rag_idf,
                    rag_avgdl,
                    excluded_product_ids,
                    top_product_ids,
                    top_categories,
                ),
                rag_chunks,
            ):
                scored_rag.extend(chunk_result)

    scored_rag.sort(
        key=lambda item: (
            -item[1],
            0 if item[0].get("document_type") == "faq" else 1,
            str(item[0].get("document_id", "")),
        )
    )
    rag_hints = [
        {
            "documentId": doc["document_id"],
            "title": doc["title"],
            "body": doc["body"],
            "documentType": doc["document_type"],
            "tags": list(doc.get("tags", [])),
            "score": round(score, 4),
        }
        for doc, score in scored_rag[:max_rag_hints]
    ]

    chunks_processed = len(product_chunks) + len(rag_chunks)
    elapsed_ms = round((time.perf_counter_ns() - started_ns) / 1_000_000, 2)
    reply = _format_reply(parsed, recommendations, rag_hints)

    return {
        "intent": "recommend",
        "reply": reply,
        "recommendations": recommendations,
        "ragHints": rag_hints,
        "followUps": _build_recommend_follow_ups(parsed, parsed.raw_query, recommendations),
        "chunksProcessed": chunks_processed,
        "elapsedMs": elapsed_ms,
    }
