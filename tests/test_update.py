"""Offline tests of real file updates. Only GitHub responses are simulated."""

import hashlib
import io
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import update


def payload(version):
    files = {name: (ROOT / name).read_bytes() for name in update.FILES}
    old = update.version(files["SKILL.md"])
    files["SKILL.md"] = files["SKILL.md"].replace(old.encode(), version.encode(), 1)
    files["references/plan-template.md"] += b"\n" + version.encode()
    files[update.STATE] = json.dumps(update.manifest(files)).encode()
    return files


class UpdateTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.directory = Path(tmp.name).resolve()
        self.root = self.directory / "agent one" / "plan-first"
        self.before = payload("1.9.0")
        self.after = payload("1.10.0")
        self.copy(self.root, self.before)
        self.env = patch.dict(os.environ, {"PLAN_FIRST_AUTO_UPDATE": "1"})
        self.env.start()
        self.addCleanup(self.env.stop)
        self.release()
        network = patch.object(update, "fetch", side_effect=self.fetch)
        self.network = network.start()
        self.addCleanup(network.stop)

    def copy(self, root, files):
        for name in (*update.REQUIRED, update.STATE):
            path = root / name
            path.parent.mkdir(exist_ok=True, parents=True)
            path.write_bytes(files[name])

    def release(self, tag="v1.10.0", extra=False):
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w") as z:
            for name, data in self.after.items():
                z.writestr("plan-first/" + name, data)
            if extra:
                z.writestr("../outside", b"unsafe")
        self.blob = buf.getvalue()
        self.url = f"https://github.com/{update.REPO}/releases/download/{tag}/plan-first.zip"
        self.meta = dict(tag_name=tag, prerelease=False, draft=False, assets=[dict(
            name="plan-first.zip", browser_download_url=self.url, size=len(self.blob),
            digest="sha256:" + hashlib.sha256(self.blob).hexdigest())])

    def fetch(self, url, timeout):
        if url == update.LATEST:
            return json.dumps(self.meta).encode()
        self.assertEqual(url, self.url)
        return self.blob

    def test_repo_manifest(self):
        files = {name: (ROOT / name).read_bytes() for name in update.FILES}
        self.assertEqual(json.loads((ROOT / update.STATE).read_bytes()), update.manifest(files))

    def test_upgrade_preserves_custom_files_and_other_installations(self):
        other = self.directory / "agent2" / "plan-first"
        self.copy(other, self.before)
        (self.root / "local.md").write_bytes(b"custom")
        result = update.update(self.root)
        self.assertEqual(result["status"], "updated")
        with zipfile.ZipFile(result["backup"]) as z:
            for name in (*update.REQUIRED, update.STATE):
                self.assertEqual(z.read("plan-first/" + name), self.before[name])
                self.assertEqual((self.root / name).read_bytes(), self.after[name])
                self.assertEqual((other / name).read_bytes(), self.before[name])
        self.assertEqual((self.root / "local.md").read_bytes(), b"custom")
        self.assertFalse((self.root / "README.md").exists())
        self.assertEqual(update.update(self.root)["status"], "unchanged")
        self.assertEqual(self.network.call_count, 3)

    def test_full_zip_install_and_prerelease_to_stable(self):
        for name, data in payload("1.10.0-dev.1").items():
            (self.root / name).write_bytes(data)
        self.assertEqual(update.update(self.root)["status"], "updated")
        self.assertEqual(update.snapshot(self.root), self.after)

    def test_offline_and_check_only(self):
        original = update.snapshot(self.root)
        self.assertEqual(update.update(self.root, True)["status"], "available")
        self.assertEqual(self.network.call_count, 1)
        self.network.side_effect = TimeoutError
        with self.assertRaises(TimeoutError):
            update.update(self.root)
        self.assertEqual(update.snapshot(self.root), original)

    def test_disable_checkout_and_edits(self):
        with patch.dict(os.environ, {"PLAN_FIRST_AUTO_UPDATE": "0"}):
            self.assertEqual(update.update(self.root)["status"], "disabled")
        checkout = self.directory / "repo" / "plan-first"
        self.copy(checkout, self.before)
        (checkout / ".git").mkdir()
        with self.assertRaises(update.Skip):
            update.update(checkout)
        (self.root / "SKILL.md").write_bytes(b"local edit")
        with self.assertRaises(update.Skip):
            update.update(self.root)
        self.assertEqual((self.root / "SKILL.md").read_bytes(), b"local edit")
        self.network.assert_not_called()

    def test_no_downgrade_or_prerelease(self):
        self.release("v1.8.9")
        self.assertEqual(update.update(self.root)["status"], "unchanged")
        for key in ("draft", "prerelease"):
            self.release()
            self.meta[key] = True
            with self.assertRaises(update.Skip):
                update.update(self.root)
        self.assertEqual(self.network.call_count, 3)

    def test_untrusted_archive(self):
        original = update.snapshot(self.root)
        for problem in ("hash", "tag", "path", "url", "manifest"):
            self.after = payload("1.10.0")
            if problem == "manifest":
                self.after["scripts/update.py"] += b"\n# changed"
            self.release("v1.11.0" if problem == "tag" else "v1.10.0", problem == "path")
            if problem == "hash":
                self.meta["assets"][0]["digest"] = None
            if problem == "url":
                self.meta["assets"][0]["browser_download_url"] = "https://example.org/plan-first.zip"
            with self.subTest(problem=problem), self.assertRaises(update.Skip):
                update.update(self.root)
            self.assertEqual(update.snapshot(self.root), original)
            self.assertFalse((self.root.parent / "outside").exists())

    def test_concurrent_update_or_edit(self):
        original = update.snapshot(self.root)
        lock = self.root / ".plan-first-updating"
        lock.mkdir()
        with self.assertRaises(FileExistsError):
            update.update(self.root)
        self.assertEqual(update.snapshot(self.root), original)
        lock.rmdir()
        (self.root / "LICENSE").write_bytes(b"edited")
        with self.assertRaises(update.Skip):
            update.install(self.root, original, self.after, "1.9.0")
        self.assertEqual((self.root / "LICENSE").read_bytes(), b"edited")

    def test_failed_rollback_reports_backup(self):
        archived = update.snapshot(self.root)
        replace = os.replace
        def fail_after_first(src, dest):
            if dest.name == "plan-template.md" and dest.read_bytes() != self.after["references/plan-template.md"]:
                return replace(src, dest)
            raise PermissionError("file in use")
        with patch.object(os, "replace", side_effect=fail_after_first), self.assertRaises(update.RecoveryRequired) as error:
            update.update(self.root)
        with zipfile.ZipFile(str(error.exception)) as z:
            for name, data in archived.items():
                self.assertEqual(z.read("plan-first/" + name), data)

    def test_write_failure_rolls_back(self):
        original = update.snapshot(self.root)
        replace = os.replace

        def fail_once(src, dest):
            if dest.name == "SKILL.md":
                raise PermissionError("file in use")
            return replace(src, dest)

        with patch.object(os, "replace", side_effect=fail_once), self.assertRaises(PermissionError):
            update.update(self.root)
        self.assertEqual(update.snapshot(self.root), original)
        self.assertFalse((self.root / ".plan-first-updating").exists())
