"""Create a repeatable source ZIP from an explicit list, independent of Git."""

import hashlib
import json
from pathlib import Path
import re
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED
from privacy import check_file

ROOT = Path(__file__).resolve().parents[1]


def sources():
    names = (ROOT / "tools/source-files.txt").read_text(encoding="utf8").splitlines()
    if names != sorted(set(names)):
        raise ValueError("The source list must be sorted and unique")
    for name in names:
        path = ROOT / name
        check_file(name, "")
        if path.resolve() != path or not path.is_relative_to(ROOT):
            raise ValueError("Unexpected release path")
        content = path.read_text(encoding="utf8")
        check_file(name, content)
        yield name, content.encode("utf8")


def build():
    version = json.loads((ROOT / "package.json").read_text(encoding="utf8"))["version"]
    if not re.fullmatch(r"\d+\.\d+\.\d+(-rc\.\d+)?", version):
        raise ValueError("Expected a semver release or release candidate")
    output = ROOT / "release"
    output.mkdir(exist_ok=True)
    target = output / f"bouffe-{version}-source.zip"
    temporary = target.with_suffix(".partial")
    with ZipFile(temporary, "w") as archive:
        for name, blob in sources():
            info = ZipInfo(name)
            info.create_system = 3
            info.external_attr = (
                0o100755
                if name.endswith(".sh") or name.startswith(".githooks/")
                else 0o100644
            ) << 16
            archive.writestr(info, blob, compress_type=ZIP_DEFLATED, compresslevel=9)
    with ZipFile(temporary) as archive:
        if archive.testzip():
            raise ValueError("Corrupt release archive")
    temporary.replace(target)
    digest = hashlib.sha256(target.read_bytes()).hexdigest()
    target.with_suffix(".zip.sha256").write_text(
        f"{digest}  {target.name}\n", encoding="ascii"
    )
    return target


if __name__ == "__main__":
    print(build())
