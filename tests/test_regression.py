# SPDX-FileCopyrightText: 2026 Zandero
# SPDX-License-Identifier: AGPL-3.0-only
"""Black-box checks with disposable homes and no Drive access."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

GDE = Path(__file__).resolve().parents[1] / "gde"


class Regression(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.env = {k: v for k, v in os.environ.items() if not k.startswith("GDE_")}
        self.env["HOME"] = tmp.name

    def cli(self, *args, data="", cwd=None):
        return subprocess.run([sys.executable, GDE, *args], cwd=cwd or self.root,
                              env=self.env, input=data, text=True, capture_output=True,
                              timeout=20, check=True).stdout

    def rpc(self, method, params, *args):
        msg = dict(jsonrpc="2.0", id=1, method=method, params=params)
        return json.loads(self.cli("mcp", *args, data=json.dumps(msg) + "\n"))["result"]

    def test_export_policy(self):
        for value, flags, allowed in [(None, [], False), ("invalid", [], False),
                                      ("1", [], True), ("1", ["--readonly"], False)]:
            if value:
                self.env["GDE_MCP_ALLOW_EXPORT"] = value
            names = {t["name"] for t in self.rpc("tools/list", {}, *flags)["tools"]}
            if flags:
                self.assertEqual(names, {"gde_status", "gde_list"})
            self.assertEqual("gde_export_keys" in names, allowed)
            output = self.root / f"keys-{value}-{len(flags)}.json"
            result = self.rpc("tools/call", dict(name="gde_export_keys",
                              arguments={"out_path": str(output)}), *flags)
            self.assertEqual(result["isError"], not allowed, result)
            self.assertEqual(output.exists(), allowed)

    def overwrite(self, mcp):
        src = self.root / "file"
        for content in ("original", "new"):
            src.write_text(content)
            if mcp:
                result = self.rpc("tools/call", dict(name="gde_encrypt", arguments={
                    "path": str(src), "local_only": True, "force": True}))
                self.assertFalse(result["isError"], result)
            else:
                self.cli("--local", "--force", "file")
            shutil.copyfile(self.root / "file.enc", self.root / (content + ".enc"))
        for version in ("original", "new"):
            dest = self.root / version
            dest.mkdir()
            self.cli("decrypt", "../" + version + ".enc", cwd=dest)
            self.assertEqual((dest / "file").read_text(), version)

    def test_cli_keys(self):
        self.overwrite(False)

    def test_mcp_keys(self):
        self.overwrite(True)

    def test_schedule(self):
        import runpy
        from unittest.mock import patch
        (self.root / "doc").write_text("data")
        link = self.root / "doc.enc"
        link.write_text("keep")
        cwd = Path.cwd()
        self.addCleanup(os.chdir, cwd)
        os.chdir(self.root)
        with patch.dict(os.environ, self.env, clear=True), patch("time.sleep", side_effect=KeyboardInterrupt):
            schedule = runpy.run_path(str(GDE))["run_scheduled_backup"]
            for i in range(4):
                with self.assertRaises(SystemExit) as stopped:
                    schedule("doc", 60, local_only=True, force=True)
                self.assertEqual(stopped.exception.code, 0)
                if i == 0:
                    self.assertEqual(link.read_text(), "keep")
                    link.unlink()
                    link.symlink_to("unrelated")
                elif i == 1:
                    self.assertEqual(os.readlink(link), "unrelated")
                    link.unlink()
                else:
                    self.assertTrue(link.is_symlink() and link.is_file())
                    if i == 3:
                        self.assertNotEqual(last, link.resolve())
                    last = link.resolve()
            self.assertEqual(len(list(self.root.glob("doc.*.enc"))), 4)

    def test_multiblock_folder(self):
        folder = self.root / "folder"
        folder.mkdir()
        content = os.urandom(2 * 1024 * 1024 + 7)
        (folder / "data").write_bytes(content)
        self.cli("--local", "folder")
        dest = self.root / "restore"
        dest.mkdir()
        self.cli("decrypt", "../folder.enc", cwd=dest)
        self.assertEqual((dest / "folder/data").read_bytes(), content)

    def test_bad_tag_preserves_destination(self):
        src = self.root / "file"
        src.write_bytes(b"")
        self.cli("--local", "file")
        blob = self.root / "file.enc"
        data = bytearray(blob.read_bytes())
        data[-1] ^= 1
        blob.write_bytes(data)
        src.write_bytes(b"keep")
        with self.assertRaises(subprocess.CalledProcessError):
            self.cli("decrypt", "--force", "file.enc")
        self.assertEqual(src.read_bytes(), b"keep")

    def test_drive_stdio_roundtrip(self):
        runner = self.root / "npx"
        runner.write_text('''#!/usr/bin/env python3
import json, shutil, sys
from pathlib import Path
assert sys.argv[1:] == ["-y", "@piotr-agier/google-drive-mcp@2.15.0"]
remote = Path.home() / "remote"
for line in sys.stdin:
    req = json.loads(line)
    if "id" not in req:
        continue
    result = {}
    if req["method"] == "tools/call":
        params = req["params"]
        args = params["arguments"]
        path = Path(args["localPath"])
        if params["name"] == "uploadFile":
            assert args["name"].startswith("gde_")
            assert path.read_bytes().startswith(b"GDE1")
            shutil.copyfile(path, remote)
            result = {"content": [{"type": "text", "text": json.dumps({"fileId": "test-id"})}]}
        else:
            assert params["name"] == "downloadFile" and args["fileId"] == "test-id"
            shutil.copyfile(remote, path)
    print(json.dumps({"jsonrpc": "2.0", "id": req["id"], "result": result}), flush=True)
''')
        runner.chmod(0o700)
        self.env["PATH"] = str(self.root) + os.pathsep + self.env["PATH"]
        (self.root / "note").write_text("round trip")
        self.cli("note")
        dest = self.root / "restore"
        dest.mkdir()
        self.cli("download", "1", cwd=dest)
        self.assertEqual((dest / "note").read_text(), "round trip")
