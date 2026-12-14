"""Check the official plan-first release and update this installation only."""

import argparse
import hashlib
import io
import json
import os
from pathlib import Path
import re
import ssl
import stat
import subprocess
import tempfile
import urllib.request
import zipfile

ROOT = Path(__file__).absolute().parent.parent
REPO = "ztian11/plan-first"
LATEST = f"https://api.github.com/repos/{REPO}/releases/latest"
STATE = "scripts/manifest.json"
REQUIRED = (
    "LICENSE", "references/plan-template.md", "references/plan-files.md",
    "examples/example-plan.md", "scripts/update.py", "SKILL.md",
)
OPTIONAL = (".gitignore", "CHANGELOG.md", "CONTRIBUTING.md", "README.md")
FILES = REQUIRED + OPTIONAL
LIMIT = 2 * 1024 * 1024
NUMBER = r"(0|[1-9][0-9]*)"
SEMVER = rf"{NUMBER}\.{NUMBER}\.{NUMBER}"


class Skip(Exception):
    """Keep using the current version."""


class RecoveryRequired(Exception):
    """An interrupted update needs the verified backup."""


def version(data):
    text = data.decode("utf-8").replace("\r\n", "\n")
    start, sep, rest = text.partition("---\n")
    header, end, _ = rest.partition("\n---\n")
    match = re.search(r'^  version: "([^"]+)"$', header, re.M)
    if start or not sep or not end or "name: plan-first" not in header.splitlines() or not match:
        raise Skip("invalid SKILL.md header")
    return match[1]


def rank(value):
    match = re.fullmatch(SEMVER + r"(-[0-9A-Za-z.-]+)?", value)
    if not match:
        raise Skip("unsupported version")
    return tuple(map(int, match.groups()[:3])) + (match[4] is None,)


def manifest(files):
    # Both Git and Windows editors can convert line endings.
    return {name: hashlib.sha256(data.replace(b"\r\n", b"\n")).hexdigest()
            for name, data in files.items() if name != STATE}


def snapshot(root):
    if root.name != "plan-first" or (root / ".git").exists():
        raise Skip("source checkout or nonstandard target")
    for path in (root, root / "scripts", root / "references", root / "examples"):
        if path.resolve() != path or not path.is_dir():
            raise Skip("linked or missing installation directory")
    files = {}
    for name in (*FILES, STATE):
        path = root / name
        if name in OPTIONAL and not path.exists() and not path.is_symlink():
            continue
        if path.is_symlink() or not path.is_file() or path.stat().st_size > LIMIT:
            raise Skip("unexpected local file: " + name)
        files[name] = path.read_bytes()
    baseline = json.loads(files[STATE])
    if not isinstance(baseline, dict) or any(baseline.get(k) != v for k, v in manifest(files).items()):
        raise Skip("local changes detected")
    return files


def fetch(url, timeout):
    # Some Windows Python distributions cannot access the OS trust store.
    curl = Path(os.environ.get("SystemRoot", "C:/Windows")) / "System32" / "curl.exe"
    if os.name == "nt" and not hasattr(ssl, "enum_certificates") and curl.is_absolute() and curl.is_file():
        data = subprocess.run(
            [str(curl), "-q", "--proto", "=https", "--proto-redir", "=https", "--fail",
             "--silent", "--location", "--max-redirs", "4", "--max-time", str(timeout),
             "--max-filesize", str(LIMIT), "--user-agent", "plan-first-update", url],
            check=True, stdout=subprocess.PIPE, timeout=timeout + 1,
        ).stdout
    else:
        request = urllib.request.Request(url, headers={"User-Agent": "plan-first-update"})
        with urllib.request.urlopen(request, timeout=timeout) as response:
            data = response.read(LIMIT + 1)
    if len(data) > LIMIT:
        raise Skip("response too large")
    return data


def download(release):
    tag = release["tag_name"]
    url = f"https://github.com/{REPO}/releases/download/{tag}/plan-first.zip"
    assets = [a for a in release["assets"] if a["name"] == "plan-first.zip"]
    if len(assets) != 1 or assets[0]["browser_download_url"] != url:
        raise Skip("unexpected release asset")
    asset = assets[0]
    data = fetch(url, 8)
    digest = "sha256:" + hashlib.sha256(data).hexdigest()
    if digest != asset.get("digest") or len(data) != asset["size"]:
        raise Skip("release checksum or size mismatch")

    # Read only fixed, expected members. Archive names never become output paths.
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        members = archive.infolist()
        names = {"plan-first/" + name for name in (*FILES, STATE)}
        if len(members) != len(names) or set(archive.namelist()) != names:
            raise Skip("unexpected release layout")
        if sum(m.file_size for m in members) > LIMIT or any(
            stat.S_ISLNK(m.external_attr >> 16) for m in members
        ):
            raise Skip("invalid archive members")
        files = {name: archive.read("plan-first/" + name) for name in (*FILES, STATE)}
    if version(files["SKILL.md"]) != tag[1:] or json.loads(files[STATE]) != manifest(files):
        raise Skip("release version or manifest mismatch")
    return files


def replace(path, data):
    mode = stat.S_IMODE(path.stat().st_mode) & 0o777
    tmp = tempfile.NamedTemporaryFile(dir=path.parent, delete=False)
    try:
        with tmp:
            tmp.write(data)
        os.chmod(tmp.name, mode)
        os.replace(tmp.name, path)
    finally:
        Path(tmp.name).unlink(missing_ok=True)


def install(root, before, after, current):
    # Serialize agents sharing one copy and check for edits made during download.
    lock = root / ".plan-first-updating"
    lock.mkdir()
    try:
        if snapshot(root) != before:
            raise Skip("installation changed during download")
        backup = tempfile.NamedTemporaryFile(
            prefix=f"plan-first-{current}-", suffix=".backup.zip", dir=root.parent, delete=False
        )
        with backup, zipfile.ZipFile(backup, "w", zipfile.ZIP_DEFLATED) as z:
            for name, data in before.items():
                z.writestr("plan-first/" + name, data)
        with zipfile.ZipFile(backup.name) as z:
            if any(z.read("plan-first/" + name) != data for name, data in before.items()):
                raise Skip("backup verification failed")
        written = []
        try:
            for name, old in before.items():
                if old == after[name]:
                    continue
                path = root / name
                if path.is_symlink() or path.read_bytes() != old:
                    raise Skip("file changed during update")
                replace(path, after[name])
                written.append(name)
            snapshot(root)
        except BaseException:
            restored = True
            for name in reversed(written):
                path = root / name
                try:
                    if path.is_symlink() or path.read_bytes() != after[name]:
                        restored = False
                    else:
                        replace(path, before[name])
                except OSError:
                    restored = False
            if not restored:
                raise RecoveryRequired(backup.name)
            raise
        return backup.name
    finally:
        lock.rmdir()


def update(root, check_only=False):
    if os.environ.get("PLAN_FIRST_AUTO_UPDATE") == "0" and not check_only:
        return {"status": "disabled"}
    before = snapshot(root)
    current = version(before["SKILL.md"])
    release = json.loads(fetch(LATEST, 4))
    tag = release["tag_name"]
    if release["prerelease"] is not False or release["draft"] is not False or not re.fullmatch("v" + SEMVER, tag):
        raise Skip("not a stable release")
    result = {"current": current, "latest": tag[1:]}
    if rank(tag[1:]) <= rank(current):
        return dict(result, status="unchanged")
    if check_only:
        return dict(result, status="available")
    backup = install(root, before, download(release), current)
    return dict(result, status="updated", backup=backup)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="report version only, without writes")
    try:
        result = update(ROOT, parser.parse_args().check)
    except RecoveryRequired as exc:
        result = {"status": "recovery_required", "backup": str(exc)}
    except Skip as exc:
        result = {"status": "skipped", "reason": str(exc)}
    except Exception as exc:
        result = {"status": "skipped", "reason": type(exc).__name__}
    print(json.dumps(result))
