"""Create a verified daily recovery point, keeping the last 30 successful days."""

import argparse
import datetime
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]


def snapshot(directory, command, keep=30):
    if keep < 1:
        raise ValueError("Keep at least one recovery point")
    directory.mkdir(mode=0o700, parents=True, exist_ok=True)
    today = datetime.datetime.now(datetime.timezone.utc).date()
    target = directory / f"bouffe-nightly-{today.isoformat()}.zip"
    with tempfile.NamedTemporaryFile(dir=directory, delete=False) as stream:
        temporary = Path(stream.name)
    try:
        with temporary.open("wb") as dest:
            subprocess.run([*command, "backup"], stdout=dest, cwd=ROOT, check=True)
            dest.flush()
            os.fsync(dest.fileno())
        with temporary.open("rb") as source:
            subprocess.run([*command, "verify"], stdin=source, cwd=ROOT, check=True)
        temporary.replace(target)
    finally:
        temporary.unlink(missing_ok=True)
    # Only this job's dated files participate. Manual and future backups stay put.
    previous = []
    for path in directory.iterdir():
        match = re.fullmatch(r"bouffe-nightly-(\d{4}-\d\d-\d\d)\.zip", path.name)
        if match and not path.is_symlink() and path.is_file():
            try:
                day = datetime.date.fromisoformat(match[1])
            except ValueError:
                continue
            if day < today:
                previous.append(path)
    for old in sorted(previous, reverse=True)[keep - 1 :]:
        old.unlink()
    return target


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--keep", type=int, default=30)
    parser.add_argument("--docker", action="store_true")
    args = parser.parse_args()
    command = (
        ["docker", "compose", "exec", "-T", "bouffe", "python"]
        if args.docker
        else [sys.executable]
    )
    print("Saved", snapshot(args.directory, [*command, "manage.py"], args.keep))


if __name__ == "__main__":
    main()
