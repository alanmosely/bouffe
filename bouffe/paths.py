"""Shared data location for the server, maintenance commands and offline reader."""

import os
from pathlib import Path


def data_directory(root: Path = Path(__file__).resolve().parents[1]) -> Path:
    if directory := os.getenv("BOUFFE_DATA"):
        return Path(directory)
    pointer = root / ".bouffe-data"
    try:
        directory = pointer.read_text(encoding="utf-8-sig").strip()
    except FileNotFoundError:
        return root / "data"
    target = Path(directory)
    if not target.is_absolute() or not (target / "library.sqlite").is_file():
        raise RuntimeError("Check .bouffe-data. It must point to an existing library.")
    return target
