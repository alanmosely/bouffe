"""Check public source files without printing sensitive matches."""

import argparse
from functools import lru_cache
from pathlib import Path, PurePosixPath
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = "tools/source-files.txt"
BLOCKED = {
    ".private",
    ".git",
    ".bouffe-data",
    "data",
    "backups",
    "node_modules",
    "dist",
    "release",
    ".venv",
    "demo-data",
}
PATTERNS = {
    "personal path": r"(?i)(?:[a-z]:[\\/]+(?:users|dev|documents and settings)[\\/]+|/(?:users|home)/)[^\s/\\]+",
    "private network": r"(?i)\b(?:192\.168|10\.\d{1,3}|172\.(?:1[6-9]|2\d|3[01])|100\.(?:6[4-9]|[7-9]\d|1[01]\d|12[0-7]))\.\d{1,3}\.\d{1,3}\b|[\w-]+\.(?:ts\.net|lan|home\.arpa|local)\b",
    "credential": r"-----BEGIN [A-Z0-9 ]*PRIVATE KEY-----|\b(?:gh[pousr]_|github_pat_|sk-)[\w-]{20,}|\bAKIA[A-Z0-9]{16}\b|(?i:Bearer\s+[\w.-]{20,})",
    "embedded credentials": r"(?i)https?://[^/\s@]+:[^/\s@]+@(?!example\.(?:org|com|net)\b)",
    "configured secret": r"""(?im)^\s*(?:export\s+)?BOUFFE_(?:PASSWORD|\w+_TOKEN)[ \t]*=[ \t]*(?!secrets\.token_hex\()["']?[\w./+=-]{16,}""",
    "email address": r"(?i)\b[\w.+-]+@(?!(?:example\.(?:net|com|org)|users\.noreply\.github\.com)\b)[\w.-]+\.[a-z]{2,}\b",
}


@lru_cache
def local_terms():
    try:
        lines = (
            (ROOT / ".private/privacy-terms.txt")
            .read_text(encoding="utf-8-sig")
            .splitlines()
        )
    except FileNotFoundError:
        return ()
    return tuple(line.strip().casefold() for line in lines if line.strip())


def check_file(name, content):
    path = PurePosixPath(name)
    if (
        not name
        or name != path.as_posix()
        or path.is_absolute()
        or "\\" in name
        or ":" in name
        or ".." in path.parts
        or BLOCKED.intersection(part.lower() for part in path.parts)
        or (
            name != ".env.example"
            and any(p.lower().startswith(".env") for p in path.parts)
        )
        or re.search(
            r"(?i)\.(?:zip|sqlite\w*|db|pem|key|log|bak|bundle|pfx|sql|tar|gz)(?:$|-)",
            name,
        )
    ):
        raise ValueError("Private or unsafe source path")
    if "\0" in content:
        raise ValueError("Binary content in source")
    text = name + "\n" + content
    folded = text.casefold()
    if any(term in folded for term in local_terms()):
        raise ValueError("Local privacy term in public source")
    if name == ".env.example" and any(
        line.strip()
        and not line.lstrip().startswith("#")
        and not re.fullmatch(r"BOUFFE_\w+=", line)
        for line in content.splitlines()
    ):
        raise ValueError("Keep the environment example empty")
    for label, pattern in PATTERNS.items():
        if label == "email address" and name == "THIRD_PARTY_NOTICES.md":
            continue  # Published upstream licence credits.
        if re.search(pattern, text):
            raise ValueError(f"Possible {label} in {name}")


def git(*args, data=None):
    return subprocess.run(
        ["git", *args], cwd=ROOT, input=data, stdout=subprocess.PIPE, check=True
    ).stdout


def check_tree(commit=None):
    # Read object IDs directly. An unstaged fix must never hide a staged leak.
    rows = git("ls-tree", "-rz", commit) if commit else git("ls-files", "--stage", "-z")
    files = {}
    for row in rows.split(b"\0"):
        if not row:
            continue
        meta, path = row.split(b"\t", 1)
        mode, second, third = meta.split()
        if mode not in (b"100644", b"100755") or (not commit and third != b"0"):
            raise ValueError("Only regular, resolved source files can be published")
        files[path.decode()] = third if commit else second
    if MANIFEST not in files:
        raise ValueError("Missing source manifest")
    listing = git("cat-file", "blob", files[MANIFEST].decode()).decode().splitlines()
    if sorted(files) != listing:
        raise ValueError(
            "Tracked paths differ from the sorted source manifest. Review git status."
        )
    blobs = git("cat-file", "--batch", data=b"\n".join(files.values()) + b"\n")
    pos = 0
    for name in files:
        end = blobs.index(b"\n", pos)
        size = int(blobs[pos:end].split()[-1])
        pos = end + 1
        check_file(name, blobs[pos : pos + size].decode())
        pos += size + 1
    return len(files)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--staged", action="store_true", required=True)
    parser.parse_args()
    print(f"Checked {check_tree()} staged public files.")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, subprocess.CalledProcessError) as exc:
        sys.exit(f"Privacy check failed. {exc}")
