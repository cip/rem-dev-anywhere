import argparse
import base64
import contextlib
import hashlib
import io
import json
import os
from pathlib import Path
import runpy
import socket
import tempfile
import unittest
from unittest.mock import patch

import bridge


ROOT = Path(__file__).parent
doctor = runpy.run_path(str(ROOT/"dev-doctor"))["Doctor"].__init__.__globals__
CANARY = "fixture-secret-never-print"


class Fixture(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name)
        self.bin = self.home/"prefix/bin"
        self.bin.mkdir(parents=True)
        self.profile = self.home/".config/rem-dev/profile.json"
        self.p = json.loads((ROOT/"profile.example.json").read_text())
        self.env = patch.dict(os.environ, HOME=str(self.home), PREFIX=str(self.bin.parent),
                              PATH=str(self.bin), SECRET=CANARY)
        self.env.start()
        self.addCleanup(self.env.stop)
        for tool in ("python", "opencode", "bash", "curl"):
            self.write(self.bin/tool)
        self.write(self.home/"start-dev.sh")
        self.write(self.home/".shortcuts/OpenCode")
        self.calls = []
        self.http = {4096: (401, None, "http"), 14096: (401, None, "http"),
                     28081: (200, {"data": [{"id": self.p["model"]}]}, "http")}

    def write(self, file, content=CANARY, mode=0o700):
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(content)
        file.chmod(mode)

    def remote(self, model=True):
        if not model:
            self.p["model"] = None
        self.p["cloudflare"] = False
        self.write(self.profile, json.dumps(self.p), 0o600)
        for name in ("ssh", "ssh-keygen", "macbridge"):
            self.write(self.bin/name)
        self.write(self.home/".shortcuts/Remote")
        self.write(self.home/".ssh"/self.p["key"], mode=0o600)
        self.state = self.home/".local/state/rem-dev/state.json"
        self.write(self.state, json.dumps(dict(pid=10, pidStart="1", ssh=11, sshStart="2",
                                              error=CANARY)))

    def request(self, port, catalog=False):
        self.calls.append(port)
        return self.http[port]

    def execute(self, *args, exit=0, pin="pin_matches", running=True, command=lambda *a: ""):
        out = io.StringIO()
        with patch.dict(doctor, probe=self.request, run=command, process=lambda *a: running,
                        enrollment=lambda *a: pin), contextlib.redirect_stdout(out):
            code = doctor["main"](["--json", *args])
        self.assertNotIn(CANARY, out.getvalue())
        result = json.loads(out.getvalue())
        self.assertEqual(result["schema"], 1)
        self.assertEqual(code, result["exit"])
        self.assertEqual(code, exit, result)
        rows = {r["id"]: r for r in result["checks"]}
        self.assertEqual(len(rows), len(result["checks"]))
        return rows

    def test_local_default_no_host_or_proxy(self):
        rows = self.execute()
        self.assertEqual(self.calls, [4096])
        self.assertEqual(rows["profile"]["state"], "SKIPPED")
        self.assertEqual(rows["local.http"]["reason"], "auth_challenge")
        self.assertEqual(rows["local.login"]["state"], "UNVERIFIED")
        self.assertEqual(rows["launcher.drift"]["state"], "WARNING")

    def test_missing_required_tool(self):
        (self.bin/"curl").unlink()
        self.assertEqual(self.execute(exit=1)["tool.curl"]["state"], "ERROR")

    def test_remote_no_model_optional_tools(self):
        self.remote(False)
        rows = self.execute("--android")
        self.assertEqual(self.calls, [4096, 14096])
        self.assertEqual(rows["tool.cloudflared"]["state"], "SKIPPED")
        self.assertEqual(rows["model.catalog"]["state"], "SKIPPED")
        self.p["cloudflare"] = True
        self.profile.write_text(json.dumps(self.p))
        self.assertEqual(self.execute(exit=1)["tool.cloudflared"]["state"], "ERROR")

    def test_model_and_version_disagreement(self):
        self.remote()
        for port, version in ((14096, "2.1.0"), (4096, "2.2.0")):
            self.http[port] = (200, {"version": version, "token": CANARY}, "http")
        rows = self.execute()
        self.assertEqual(rows["versions"]["state"], "WARNING")
        self.assertEqual(rows["model.catalog"]["reason"], "model_present")
        self.assertEqual(rows["model.inference"]["state"], "UNVERIFIED")

    def test_catalog_errors(self):
        self.remote()
        for data, why in (([], "invalid_catalog"), ({"data": [None]}, "invalid_catalog"),
                          ({"data": [{"id": CANARY}]}, "model_missing")):
            self.http[28081] = (200, data, "http")
            self.assertEqual(self.execute(exit=1)["model.catalog"]["reason"], why)

    def test_occupied_unmanaged_port(self):
        self.remote()
        rows = self.execute(exit=1, running=False)
        self.assertEqual(rows["remote.port"]["state"], "ERROR")
        self.assertEqual(rows["bridge.process"]["state"], "UNVERIFIED")

    def test_process_does_not_prove_reachability(self):
        self.remote()
        self.http[14096] = (None, None, "timeout")
        rows = self.execute(exit=1)
        self.assertEqual(rows["remote.http"]["reason"], "timeout")
        self.assertEqual(rows["bridge.process"]["state"], "OK")

    def test_invalid_profiles(self):
        self.remote()
        for bad in (CANARY, "[]", '{"host":"a","host":"b"}', json.dumps({**self.p, "key": "../x"})):
            self.profile.write_text(bad)
            self.assertEqual(self.execute(exit=2)["profile"]["state"], "ERROR")
        self.assertNotIn(14096, self.calls)

    def test_android_profile_compatibility(self):
        self.remote()
        for model in (None, "test-model"):
            self.profile.write_text(json.dumps({**self.p, "model": model}))
            self.assertEqual(doctor["profile"](self.profile, False), bridge.load_profile(self.profile))

    def test_pin_and_permissions(self):
        self.remote()
        for reason in ("missing_enrollment", "pin_mismatch"):
            self.assertEqual(self.execute(pin=reason, exit=1)["ssh.pin"]["reason"], reason)
        (self.home/".ssh"/self.p["key"]).chmod(0o644)
        self.assertEqual(self.execute(exit=1)["ssh.identity"]["state"], "ERROR")

    def test_pin_material(self):
        self.write(self.home/".ssh/known_hosts")
        blob = b"\0\0\0\x0bssh-ed25519\0\0\0 "+bytes(range(32))
        line = "host ssh-ed25519 " + base64.b64encode(blob).decode()
        with patch.object(Path, "is_file", return_value=True), patch.object(os, "access", return_value=True), \
                patch.dict(doctor, run=lambda *a: line):
            self.assertEqual(doctor["enrollment"](self.home, self.p), "pin_mismatch")
            self.p["fingerprint"] = "SHA256:"+base64.b64encode(hashlib.sha256(blob).digest()).decode()[:-1]
            self.assertEqual(doctor["enrollment"](self.home, self.p), "pin_matches")

    def test_offline_never_calls_http_or_connect(self):
        self.remote()
        with patch.object(socket.socket, "connect", side_effect=AssertionError):
            rows = self.execute("--offline")
            self.execute("--host", "--offline")
        self.assertEqual(self.calls, [])
        self.assertEqual(rows["remote.http"]["state"], "SKIPPED")

    def test_no_side_effects_or_secret_output(self):
        self.remote()
        self.state.unlink()
        self.state.parent.rmdir()
        def snapshot():
            return {x.relative_to(self.home): (x.stat().st_mode, x.stat().st_mtime_ns,
                    x.read_bytes() if x.is_file() else None) for x in self.home.rglob("*")}
        before = snapshot()
        self.http[4096] = (200, {"version": CANARY}, "http")
        self.execute(exit=1, command=lambda *a: CANARY)
        self.assertEqual(snapshot(), before)

    def test_host_darwin(self):
        host = dict(schema=1, role="host", server=dict(mode="existing", bind="127.0.0.1",
                    port=4096, auth="required"), inference=dict(enabled=True, port=28081,
                    model=self.p["model"]), jobs=["example.server", "example.guard"], dependencies=[[0, 1]])
        self.write(self.profile, json.dumps(host), 0o600)
        def system(*args):
            return {"sw_vers": "26.0", "sysctl": "123456", "pmset": "PreventUserIdleSystemSleep 1",
                    "launchctl": "12 0 example.server\n- 0 example.guard",
                    "lsof": "p12\ncother\nn*:4096\n"}.get(Path(args[0]).name, "")
        with patch.object(os, "uname", return_value=argparse.Namespace(sysname="Darwin", machine="arm64")):
            rows = self.execute("--host", "--profile", str(self.profile), exit=1, command=system)
            self.assertEqual(rows["host.memory"]["bytes"], 123456)
            self.assertEqual(rows["server.listener"]["state"], "ERROR")
            self.assertEqual(rows["host.dependency.0"]["state"], "WARNING")
            self.assertEqual(rows["server.owner"]["state"], "WARNING")
            self.assertEqual(rows["host.power"]["state"], "OK")
            self.http[4096] = (200, {"version":"3.1.0"}, "http")
            rows = self.execute("--host", "--profile", str(self.profile), exit=1, command=system)
            self.assertEqual(rows["server.http"]["reason"], "expected_challenge")
        host["server"]["bind"] = "example.org"
        self.profile.write_text(json.dumps(host))
        self.execute("--host", "--profile", str(self.profile), exit=2)

    def test_role_versions_and_read_only_macos_probes(self):
        executable = self.home/"Cellar/opencode/1.2.3/bin/opencode"
        self.write(executable)
        (self.bin/"opencode").unlink()
        (self.bin/"opencode").symlink_to(executable)
        self.http[4096] = (200, {"version": "2.0.0"}, "http")
        fake_os = argparse.Namespace(sysname="Darwin", machine="arm64")
        meta = doctor["plistlib"].dumps({"CFBundleShortVersionString": "1.5.0"})
        with patch.object(os, "uname", return_value=fake_os), patch.dict(doctor, small=lambda *a: meta):
            rows = self.execute("--host", command=lambda *a: "n127.0.0.1:4096" if "-Fpcn" in a else "")
        self.assertEqual([rows[r+".version"]["version"] for r in ("cli", "desktop", "server")],
                         ["1.2.3", "1.5.0", "2.0.0"])
        self.assertEqual(rows["server.listener"]["state"], "OK")
        self.assertEqual(rows["versions"]["state"], "WARNING")

    def test_offline_text_and_untrusted_files(self):
        (self.home/"start-dev.sh").chmod(0o722)
        out = io.StringIO()
        with patch.dict(doctor, run=lambda *a: CANARY), contextlib.redirect_stdout(out), \
                patch.object(socket, "getaddrinfo", side_effect=AssertionError), \
                patch.object(socket.socket, "connect", side_effect=AssertionError):
            self.assertEqual(doctor["main"](["--android", "--offline"]), 1)
        self.assertIn("ERROR launcher.permissions", out.getvalue())
        self.assertNotIn(CANARY, out.getvalue())

    def test_protocol_limits(self):
        with patch("http.client.HTTPConnection") as factory:
            conn = factory.return_value
            response = conn.getresponse.return_value.__enter__.return_value
            for code, data, reason in [(302, b"", "redirect"), (401, b"", "http"),
                                       (200, b"{", "invalid_response"), (200, b"{}", "http"),
                                       (200, b"x"*(1024*1024+1), "oversized")]:
                conn.reset_mock()
                response.status, response.length = code, None
                response.read.return_value = data
                self.assertEqual(doctor["probe"](4096)[2], reason)
                conn.request.assert_called_once_with("GET", "/api/info")
                if code != 200:
                    response.read.assert_not_called()
            conn.connect.side_effect = TimeoutError(CANARY)
            self.assertEqual(doctor["probe"](4096), (None, None, "timeout"))

    def host_plan(self, **fields):
        data = dict(schema=1, role="host",
                    server=dict(mode="existing", bind="127.0.0.1", port=4096, auth="required"))
        data.update(fields)
        self.write(self.profile, json.dumps(data), 0o600)
        return ("--host", "--profile", str(self.profile))

    def test_native_roles_and_hidden_server_version(self):
        def binary(path, ver):
            path.write_bytes(b"\xcf\xfa\xed\xfe --user-agent=opencode/latest/"+ver+b"/cli ")
            path.chmod(0o700)
        cli = self.bin/"opencode"
        server = self.home/"custom"/"opencode"
        server.parent.mkdir()
        binary(cli, b"1.0.1")
        binary(server, b"3.0.2")
        def command(*args):
            if "lsof" in args[0]:
                return "p24\ncopencode\nn127.0.0.1:4096"
            if "ps" in args[0]:
                return f"  {os.getuid()} {server}\n"
            return ""
        meta = doctor["plistlib"].dumps({"CFBundleShortVersionString": "2.0.0"})
        with patch.object(os, "uname", return_value=argparse.Namespace(sysname="Darwin", machine="arm64")), \
                patch.dict(doctor, small=lambda *a: meta):
            rows = self.execute("--host", command=command)
            self.assertEqual([rows[x+".version"]["version"] for x in ("cli","desktop","server")],
                             ["1.0.1","2.0.0","3.0.2"])
            self.assertEqual(rows["server.login"]["state"], "UNVERIFIED")
            self.assertEqual(rows["server.version"]["reason"], "listener_binary_marker")
            self.assertEqual(rows["server.owner"]["same_user"], True)
            self.assertEqual(rows["versions"]["state"], "WARNING")
            server.write_bytes(b"fixture --user-agent=opencode/latest/3.2.1/cli ")
            self.assertEqual(self.execute("--host", command=command)["server.version"]["state"], "UNVERIFIED")

    def test_mixed_domains_and_dependency_evidence(self):
        args = self.host_plan(jobs=["example.a", {"label":"example.b", "domain":"system"},
                                   {"label":"example.c", "domain":"gui", "required":False}],
                              dependencies=[[0,1]])
        def command(*a):
            if a[-1] == "list":
                return "12 0 example.a\n"
            if a[-1] == "system":
                return "\tservices = {\n\t\t 0 - example.b\n\t}\n"
            if a[-1].startswith("gui/"):
                return "\tservices = {\n\t\t 13 - example.other\n\t}\n"
            return ""
        with patch.object(os, "uname", return_value=argparse.Namespace(sysname="Darwin",machine="x86_64")):
            rows = self.execute(*args, command=command)
            self.assertEqual(rows["host.job.1"]["reason"], "registered_idle")
            self.assertEqual(rows["host.job.2"]["reason"], "not_listed")
            self.assertEqual(rows["host.dependency.0"]["state"], "WARNING")
            self.assertEqual(rows["host.hardware"]["arch"], "x86_64")
            self.assertEqual(rows["host.accelerator"]["state"], "UNVERIFIED")
            rows = self.execute(*args)
            self.assertEqual(rows["host.dependency.0"]["state"], "UNVERIFIED")
            self.assertEqual(rows["host.job.1"]["state"], "UNVERIFIED")

    def test_optional_catalog_and_job_policy(self):
        plan = dict(enabled=True, port=28081, model="demo", required=False)
        self.http[28081] = (None,None,"timeout")
        args = self.host_plan(inference=plan)
        self.assertEqual(self.execute(*args)["model.catalog"]["state"], "WARNING")
        self.http[28081] = (200, {"data":[dict(id="demo",context_length=4096,token=CANARY)]},"http")
        self.assertEqual(self.execute(*args)["model.catalog"]["context_length"], 4096)
        for jobs in [[{"label":"x","domain":"other"}], ["x","x"], [dict(label="x",required=1)]]:
            self.execute(*self.host_plan(jobs=jobs),exit=2)

    def test_darwin_hardware_offline(self):
        def system(*a):
            return {"hw.model":"Mac99,1\n", "assertions":"PreventUserIdleSystemSleep 0\n",
                    "batt":"Now drawing from 'Battery Power'\n", "1":' "gpu-core-count" = 8\n'}.get(a[-1],"")
        with patch.object(os, "uname", return_value=argparse.Namespace(sysname="Darwin",machine="arm64")), \
                patch.object(socket, "getaddrinfo", side_effect=AssertionError):
            rows = self.execute("--host","--offline", command=system)
            self.assertEqual(rows["host.power.source"]["reason"], "battery")
            self.assertEqual(rows["host.power"]["reason"], "idle_assertion_absent")
            self.assertEqual(rows["host.accelerator"]["cores"], 8)
            self.assertEqual(rows["host.machine"]["model"], "Mac99,1")
            self.assertFalse(self.calls)

    def test_owner_multiple_and_hidden(self):
        def inspect(raw, exit=0):
            return self.execute("--host",command=lambda *a: raw if "lsof" in a[0] else "",exit=exit)
        rows = inspect("p8\ncopencode\nn[::1]:4096\nn127.0.0.1:4096")
        self.assertEqual(rows["server.listener"]["listeners"], 2)
        self.assertEqual(rows["server.listener"]["owners"], 1)
        rows = inspect("p8\ncopencode\nn[::1]:4096\np9\ncopencode\nn127.0.0.1:4096")
        self.assertEqual(rows["server.owner"]["reason"],"multiple_processes")
        self.assertEqual(rows["server.version"]["state"],"UNVERIFIED")
        self.assertEqual(inspect("")["server.listener"]["state"], "UNVERIFIED")
        self.assertEqual(inspect("p2\ncother\nn[::]:4096",1)["server.listener"]["state"],"ERROR")

    def test_job_listener_conflict(self):
        args = self.host_plan(jobs=["example.a"],server=dict(mode="existing", bind="127.0.0.1",
                                                             port=4096,auth="required",job=0))
        def command(*a):
            return {"launchctl":"9 0 example.a", "lsof":"p88\ncopencode\nn127.0.0.1:4096"}.get(Path(a[0]).name,"")
        with patch.object(os,"uname",return_value=argparse.Namespace(sysname="Darwin",machine="arm64")):
            rows = self.execute(*args,command=command,exit=1)
            self.assertEqual(rows["server.job"]["reason"],"listener_job_mismatch")
            self.assertEqual(rows["server.http"]["state"],"OK")

    def test_http_statuses_and_private_errors(self):
        for status in (403,404,500,503,302):
            self.http[4096] = (status,None,"redirect" if status==302 else "http")
            rows = self.execute("--host",exit=1)
            self.assertEqual(rows["server.http"]["status"],status)
            self.assertEqual(rows["server.version"]["state"],"UNVERIFIED")
        self.http[4096] = (200,{"message":CANARY},"http")
        self.assertEqual(self.execute("--host")["server.identity"]["state"],"UNVERIFIED")
        with patch("subprocess.run",side_effect=PermissionError(CANARY)):
            self.assertEqual(doctor["run"]("/usr/sbin/lsof"),"")


    def test_on_demand_and_expected_roles(self):
        default = {"cli":"1.0.0","desktop":"2.0.0","server":"3.0.0"}
        job = dict(label="example.socket", domain="system", on_demand=True)
        def command(*a):
            return "\tservices = {\n\t 0 - example.socket\n\t}\n" if a[-1]=="system" else ""
        self.http[4096] = (200, {"version":"3.0.0"}, "http")
        args = self.host_plan(jobs=[job], versions=default,
                              server=dict(mode="existing",bind="127.0.0.1",port=4096,auth="unknown"))
        with patch.object(os,"uname",return_value=argparse.Namespace(sysname="Darwin",machine="arm64")), \
                patch.dict(doctor, native_marker=lambda *a:"1.0.0", small=lambda path,*a: self.profile.read_bytes() if path==self.profile else b""):
            rows = self.execute(*args,command=command)
            self.assertEqual(rows["host.job.0"]["reason"],"registered_on_demand")
            self.assertEqual(rows["host.job.0"]["state"],"OK")
            self.assertEqual(rows["versions"]["state"],"UNVERIFIED")
            meta = doctor["plistlib"].dumps({"CFBundleShortVersionString":"2.0.0"})
            with patch.dict(doctor, small=lambda path,*a: self.profile.read_bytes() if path==self.profile else meta):
                self.assertEqual(self.execute(*args,command=command)["versions"]["reason"],"matches_plan")
                self.http[4096] = (200, {"version":"3.0.1"}, "http")
                self.assertEqual(self.execute(*args,command=command)["versions"]["reason"],"differs_from_plan")

    def test_plan_never_substitutes_for_observations(self):
        args = self.host_plan(versions={"cli":"1.2.0","desktop":"1.2.0","server":"1.2.0"})
        with patch.dict(doctor, native_marker=lambda *a:None, small=doctor["small"]):
            rows = self.execute(*args)
            self.assertEqual(rows["server.version"]["state"], "UNVERIFIED")
            self.assertNotIn("version", rows["server.version"])
        for bad in ({"other":CANARY}, {"cli":"1.2"}, [], None):
            self.execute(*self.host_plan(versions=bad),exit=2)

    def test_no_version_from_foreign_or_mismatched_pid(self):
        args = self.host_plan(jobs=["example.a"],server=dict(mode="existing", bind="127.0.0.1",
                                                             port=4096,auth="required",job=0))
        def command(*a):
            return {"launchctl":"9 0 example.a", "lsof":"p88\ncopencode\nn127.0.0.1:4096",
                    "ps":f"{os.getuid()} /fixture/opencode"}.get(Path(a[0]).name,"")
        with patch.object(os,"uname",return_value=argparse.Namespace(sysname="Darwin",machine="arm64")), \
                patch.dict(doctor,native_marker=lambda path: "4.1.1" if str(path)=="/fixture/opencode" else None):
            rows = self.execute(*args,command=command,exit=1)
            self.assertEqual(rows["server.version"]["state"],"UNVERIFIED")
            rows = self.execute("--host",command=lambda *a: f"{os.getuid()+1} /fixture/opencode"
                                if a[0]=="/bin/ps" else command(*a))
            self.assertEqual(rows["server.owner"]["reason"],"different_user")
            self.assertEqual(rows["server.version"]["state"],"UNVERIFIED")
