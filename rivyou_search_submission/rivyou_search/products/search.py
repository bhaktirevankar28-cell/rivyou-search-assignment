"""
Relevance ranking for product search.

The whole point of this assignment: when someone searches "smartphone" we
shouldn't just dump every row that has the word "smartphone" anywhere in
it. A charger that lists "smartphone" as a tag is NOT what the user wants
when actual smartphones exist in the catalog.

So results are split into three tiers and tier always wins over score:

  Tier 1 - category itself matches the query        -> highest
  Tier 2 - query appears in the tags, category does NOT match
  Tier 3 - query only appears in name/description

Within a tier, products are sub-sorted by a relevance score so the
"best" match in that tier still floats to the top.
"""

from difflib import SequenceMatcher


TIER_1_CATEGORY = "Category match"
TIER_2_TAG = "Tag match"
TIER_3_TEXT = "Text match"


def _normalize(value):
    return (value or "").strip().lower()


def _similarity(a, b):
    """Cheap fuzzy-match score between two strings, 0..1."""
    return SequenceMatcher(None, a, b).ratio()


def _term_in_text(term, text):
    """Partial, case-insensitive substring match (e.g. 'phone' in 'smartphone')."""
    return term in text


def score_product(product, query):
    """
    Returns (tier, score, rank_reason) for a single product against a
    query, or None if the product doesn't match at all.

    tier: 1 (best) / 2 / 3 (worst)
    score: 0.0 - 1.0, used to sort *within* a tier
    """
    query = _normalize(query)
    if not query:
        return None

    category = _normalize(product.category)
    tags = product.tag_list  # already lowercased in the model
    name = _normalize(product.product_name)
    description = _normalize(product.product_description)

    # --- Tier 1: category match -------------------------------------
    # Query like "smartphone" should match category "Smartphones" even
    # though it's not an exact string match (plural, etc) - use partial
    # containment both ways plus a fuzzy fallback for typos.
    category_hit = (
        query in category
        or category.rstrip("s") in query
        or _similarity(query, category) > 0.75
    )
    if category_hit:
        matching_tags = sum(1 for t in tags if query in t or _term_in_text(t, query))
        # base score 0.9, nudged up slightly per matching tag, capped at 0.99
        score = min(0.99, 0.90 + matching_tags * 0.02)
        return 1, score, TIER_1_CATEGORY

    # --- Tier 2: tag match (category did NOT match) -------------------
    exact_tag_hit = query in tags
    partial_tag_hit = any(query in t or t in query for t in tags)

    if exact_tag_hit or partial_tag_hit:
        score = 0.55 if exact_tag_hit else 0.45
        return 2, score, f"{TIER_2_TAG} ({query})"

    # --- Tier 3: name / description match ------------------------------
    name_hit = query in name
    desc_hit = query in description

    if name_hit or desc_hit:
        # name matches feel more relevant than description-only matches
        score = 0.30 if name_hit else 0.20
        return 3, score, TIER_3_TEXT

    return None


def rank_products(products, query):
    """
    Takes an iterable of Product instances and a query string.
    Returns a list of dicts (ready for SearchResultSerializer), sorted by
    tier first, then score descending.
    """
    scored = []
    for product in products:
        result = score_product(product, query)
        if result is None:
            continue
        tier, score, reason = result
        scored.append({
            "id": product.id,
            "product_name": product.product_name,
            "product_description": product.product_description,
            "category": product.category,
            "tags": product.tag_list,
            "relevance_score": round(score, 2),
            "rank_reason": reason,
            "_tier": tier,
        })

    scored.sort(key=lambda r: (r["_tier"], -r["relevance_score"]))
    for r in scored:
        r.pop("_tier")
    return scored
