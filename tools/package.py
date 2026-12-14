"""Refresh the installation manifest and build a new plan-first release ZIP."""

import json
from pathlib import Path
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import update


def build(destination):
    files = {name: (ROOT / name).read_bytes() for name in update.FILES}
    version = update.version(files["SKILL.md"])
    update.rank(version)
    files[update.STATE] = (json.dumps(update.manifest(files), indent=2, sort_keys=True) + "\n").encode()
    with zipfile.ZipFile(destination, "x", zipfile.ZIP_DEFLATED) as archive:
        for name, data in files.items():
            archive.writestr("plan-first/" + name, data)
    (ROOT / update.STATE).write_bytes(files[update.STATE])
    print("plan-first", version, destination)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("Usage: python tools/package.py <new-output.zip>")
    build(Path(sys.argv[1]))
