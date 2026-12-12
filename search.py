"""Shared search fields for the browser, HTTP readers and offline assistants."""

import re
import unicodedata

ALIASES = [
    ("courgette", "zucchini"),
    ("aubergine", "eggplant"),
    ("coriander", "cilantro"),
    ("spring onion", "scallion", "green onion"),
    ("bell pepper", "capsicum"),
    ("prawn", "shrimp"),
    ("sweetcorn", "sweet corn"),
    ("beetroot", "beet"),
    ("icing sugar", "powdered sugar", "confectioners sugar"),
    ("caster sugar", "superfine sugar"),
    ("cornflour", "cornstarch", "corn starch"),
    ("poulet", "chicken"),
    ("boeuf", "bœuf", "beef"),
    ("beurre", "butter"),
    ("farine", "flour"),
    ("oeuf", "œuf", "egg"),
    ("sucre", "sugar"),
    ("chocolat", "chocolate"),
    ("pistache", "pistachio"),
    ("saumon", "salmon"),
    ("spatzle", "spaetzle"),
    ("chickpea", "garbanzo bean"),
]


def fold(value):
    return "".join(
        c
        for c in unicodedata.normalize("NFD", value.lower())
        if not unicodedata.combining(c)
    )


def ingredient_text(d):
    recipe = d["candidate"]["recipe"] or {}
    return fold(
        " ".join(
            line for group in recipe.get("ingredients", []) for line in group["items"]
        )
    )


def aliases(d):
    names = ingredient_text(d)
    return [
        term
        for group in ALIASES
        if any(re.search(r"\b" + re.escape(word) + r"s?\b", names) for word in group)
        for term in group
    ]


def total_minutes(d):
    """Use reported totals only. Missing or ambiguous times never count as quick."""
    if (d["candidate"]["recipe"] or {}).get("extra_time"):
        return None
    raw = ((d["candidate"]["recipe"] or {}).get("total_time") or "").strip().lower()
    match = re.fullmatch(
        r"(?:(\d+)\s*(?:hours?|hrs?|h)\s*)?(?:(\d+)\s*(?:minutes?|mins?|m))?", raw
    )
    if not match or not raw:
        return None
    return 60 * int(match[1] or 0) + int(match[2] or 0)


def matches(d, terms=(), tags=(), ingredients=(), max_minutes=None, favourite=False):
    if favourite and not d["favourite"]:
        return False
    if not {fold(t) for t in tags}.issubset(fold(t) for t in d["tags"]):
        return False
    if max_minutes is not None:
        recipe = d["candidate"]["recipe"] or {}
        if recipe.get("alternative_methods") and any(
            fold(group["heading"]) in {fold(t) for t in tags}
            for group in recipe["steps"][1:]
        ):
            return False
        total = total_minutes(d)
        if total is None or total > max_minutes:
            return False
    if not terms and not ingredients:
        return True
    items = ingredient_text(d) + " " + " ".join(aliases(d))
    if any(fold(t) not in items for t in ingredients):
        return False
    a = d["candidate"]
    r = a["recipe"] or {}
    s = a["source"]
    fields = [
        r.get("title"),
        s.get("title"),
        s.get("author"),
        s.get("publisher"),
        a.get("reference_or_note"),
        d["notes"],
        *d["tags"],
        items,
    ]
    fields.extend(line for group in r.get("steps", []) for line in group["items"])
    text = fold(" ".join(filter(None, fields)))
    return all(fold(t) in text for t in terms)
