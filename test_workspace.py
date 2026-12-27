import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import bridge


class Workspace(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.stage = self.root/"stage"
        self.example = Path("profile.example.json")

    def install(self, *args, success=True):
        r = subprocess.run([sys.executable, "setup-android.py", *args],
                           env=dict(os.environ, HOME=str(self.root), PREFIX=str(self.root/"usr")),
                           capture_output=True)
        self.assertEqual(r.returncode == 0, success, r.stderr)

    def test_preview_and_conflict(self):
        self.install()
        file = self.root/"start-dev.sh"
        self.assertFalse(file.exists())
        file.write_text("original")
        self.install(success=False)
        self.assertEqual(file.read_text(), "original")

    def test_local(self):
        self.install("--stage", self.stage)
        self.assertFalse((self.stage/"usr/bin/macbridge").exists())
        self.assertTrue(os.access(self.stage/"home/.shortcuts/OpenCode", os.X_OK))

    def test_remote(self):
        self.install("--stage", self.stage, "--profile", self.example)
        profile = self.stage/"home/.config/rem-dev/profile.json"
        self.assertEqual(profile.stat().st_mode & 0o777, 0o600)
        self.assertTrue(os.access(self.stage/"usr/bin/macbridge", os.X_OK))
        p = bridge.load_profile(profile)
        with patch.multiple(bridge, config=p, HOST=p["host"], KEY="test", create=True):
            cmd = bridge.command()
            self.assertEqual([cmd[i+1] for i,v in enumerate(cmd) if v == "-L"],
                             ["127.0.0.1:28081:127.0.0.1:8080", "127.0.0.1:14096:127.0.0.1:4096"])
            self.assertIn("StrictHostKeyChecking=yes", cmd)
            self.assertNotIn("cloudflared", str(cmd))
            p.update(model=None, cloudflare=True)
            self.assertEqual(bridge.command().count("-L"), 1)
            self.assertIn("cloudflared", str(bridge.command()))

    def test_invalid_profiles(self):
        profile = self.root/"bad.json"
        for key, value in (("host", "bad;echo"), ("key", "../other"), ("user", "-o"),
                           ("model_port", 65536), ("cloudflare", "false"), ("extra", True)):
            profile.write_text(json.dumps({**json.loads(self.example.read_text()), key: value}))
            self.install("--profile", profile, "--stage", self.stage, success=False)
            self.assertFalse(self.stage.exists())

    def test_shell_and_python(self):
        for name in ("menu.sh", "OpenCode", "setup-mac.sh", "start-dev.sh"):
            subprocess.run(["bash", "-n", name], check=True)
        compile(Path("dev-doctor").read_text(), "dev-doctor", "exec")

    def test_login_stops_retry(self):
        self.assertEqual(bridge.failure(b"please open browser"), bridge.LOGIN)
        self.assertIsNone(bridge.failure(b"network unreachable"))
