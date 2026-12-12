"""Recipe import validation shared by HTTP, demo data and archive restore."""

import uuid
from pathlib import Path
from urllib.parse import urlparse
import json

from fastapi import HTTPException
from jsonschema import Draft202012Validator, FormatChecker
from .storage import enc

base = Path(__file__).resolve().parents[1]
schema = json.loads((base / "contracts/recipe-import.v1.schema.json").read_text())
validate = Draft202012Validator(schema, format_checker=FormatChecker())
prompt = (base / "prompts/extract-recipe.md").read_text(encoding="utf8")


def uid():
    return uuid.uuid4().hex[:16]


def check(obj):
    if len(enc(obj)) > 500000:
        raise HTTPException(413, "Entry too large")
    errors = sorted(validate.iter_errors(obj), key=lambda e: e.json_path)
    if errors:
        e = errors[0]
        if e.context:
            e = max(e.context, key=lambda x: len(x.absolute_path))
        raise HTTPException(422, e.json_path + " — " + e.message[:230])
    src = obj["source"]
    rec = obj.get("recipe") or {}
    if rec.get("alternative_methods") and (
        len(rec["steps"]) < 2 or not all(g.get("heading") for g in rec["steps"])
    ):
        raise HTTPException(
            422, "recipe.steps needs a named section for each alternative method"
        )
    for name in ["original_url", "accessed_url", "archive_url"]:
        if src.get(name):
            try:
                u = urlparse(src[name])
                valid = (
                    u.hostname
                    and not u.username
                    and not u.password
                    and (u.port is None or u.port > 0)
                    and not any(ch.isspace() for ch in src[name])
                )
            except ValueError:
                valid = False
            if not valid:
                raise HTTPException(
                    422, "source." + name + " must be a web link without credentials"
                )
    return obj


def entry(candidate, status="draft", **extra):
    return dict(
        id=uid(),
        candidate=check(candidate),
        status=status,
        notes="",
        favourite=False,
        tags=list(candidate["suggested_tags"]),
        **extra,
    )
