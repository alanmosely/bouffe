"""Validate a recipe import locally. Optionally submit it as a review draft."""

import argparse
import hashlib
import json
import os
import sys
from pathlib import Path

from bouffe_client import configure_client, request


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument(
        "file", help="Path to one v1 JSON file, or - to read UTF-8 from stdin"
    )
    p.add_argument(
        "--submit",
        action="store_true",
        help="Create a draft in the configured Bouffe instance",
    )
    p.add_argument(
        "--key",
        help="Custom idempotency key for a new import of previously submitted content",
    )
    args = p.parse_args()
    from jsonschema import Draft202012Validator, FormatChecker

    schema = json.loads(
        (Path(__file__).parent / "contracts/recipe-import.v1.schema.json").read_text(
            encoding="utf8"
        )
    )
    try:
        raw = (
            sys.stdin.buffer.read(2000001)
            if args.file == "-"
            else Path(args.file).read_bytes()
        )
        if len(raw) > 2000000:
            raise ValueError("Use a single candidate under 2 MB")
        obj = json.loads(raw.decode("utf-8-sig"))
        errors = list(
            Draft202012Validator(schema, format_checker=FormatChecker()).iter_errors(
                obj
            )
        )
        if errors:
            for e in errors[:5]:
                if e.context:
                    e = max(e.context, key=lambda x: len(x.absolute_path))
                print(e.json_path, e.message[:220], file=sys.stderr)
            return 1
        body = json.dumps(
            obj,
            sort_keys=True,
            ensure_ascii=False,
            separators=(",", ":"),
            allow_nan=False,
        ).encode()
        if not args.submit:
            print("Valid v1 schema. No data submitted.")
            return 0
        configure_client()
        if not os.getenv("BOUFFE_URL"):
            raise ValueError("Set BOUFFE_URL to the target cookbook before submitting.")
        key = args.key or hashlib.sha256(body).hexdigest()
        result = request("/api/v1/imports", "IMPORT", body, key)
        print(result["review"])
        return 0
    except (ValueError, OSError) as e:
        p.error(str(e))


if __name__ == "__main__":
    sys.exit(main())
