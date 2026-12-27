#!/data/data/com.termux/files/usr/bin/python
"""Termux tunnel supervisor. Persist only fixed messages and process metadata."""
import concurrent.futures
import contextlib
import fcntl
import http.client
import json
import os
import re
from pathlib import Path
import selectors
import shutil
import signal
import socket
import subprocess as sp
import sys
import time

os.umask(0o077)
HOME = Path.home()
ROOT = HOME / ".local/state/rem-dev"
PROFILE = HOME / ".config/rem-dev/profile.json"


def load_profile(path):
    p = json.loads(path.read_text())
    fields = {"host": r"[a-zA-Z0-9][a-zA-Z0-9.-]{0,252}",
              "user": r"[a-zA-Z_][a-zA-Z0-9_-]*",
              "key": r"[a-zA-Z0-9_][a-zA-Z0-9_.-]*",
              "fingerprint": r"SHA256:[a-zA-Z0-9+/]{43}",
              "model": r"[a-zA-Z0-9_.:/-]{1,160}"}
    if not isinstance(p, dict) or set(p) != {*fields, "cloudflare", "model_port"}:
        raise ValueError("Unexpected or missing profile fields")
    if p["model"] is None:
        del fields["model"]
    if any(not re.fullmatch(pattern, p[k]) for k, pattern in fields.items()):
        raise ValueError("Invalid host, user, key, fingerprint or model")
    if type(p["cloudflare"]) is not bool or type(p["model_port"]) is not int or not 1 <= p["model_port"] <= 65535:
        raise ValueError("Invalid proxy flag or model port")
    return p


PORTS = (28081, 14096)
LOGIN = "Cloudflare-Anmeldung prüfen: macbridge login"
BUSY = "Port belegt – vorhandene Verbindung bleibt unangetastet."
OFF = "getrennt"
UP = "verbunden"
START = "Verbindungsaufbau"
LOG = ROOT / "events.log"
STATE = ROOT / "state.json"
STOP = ROOT / "stop"


def lock(name, nonblock=False):
    f = (ROOT / name).open("a")
    try:
        fcntl.flock(f, fcntl.LOCK_EX | (fcntl.LOCK_NB if nonblock else 0))
    except Exception:
        f.close()
        raise
    return f


def active():
    try:
        lock("daemon", True).close()
        return False
    except BlockingIOError:
        return True


def read():
    return json.loads(STATE.read_text()) if STATE.exists() else {}


def save(data):
    tmp = ROOT / "pending"
    tmp.write_text(json.dumps(data))
    tmp.replace(STATE)


def event(text, notify=False):
    if LOG.exists() and LOG.stat().st_size >= 32768:
        LOG.replace(ROOT / "events.old")
    with LOG.open("a") as out:
        print(time.strftime("%F %T"), text, file=out)
    if notify and shutil.which("termux-notification"):
        with contextlib.suppress(OSError, sp.TimeoutExpired):
            sp.run(["termux-notification", "--id", "28081", "--title", "Remote",
                    "--content", text], timeout=3, stdout=sp.DEVNULL, stderr=sp.DEVNULL)


def identity(pid):
    try:
        return Path(f"/proc/{pid}/stat").read_text().rsplit(")", 1)[1].split()[19]
    except (OSError, IndexError):
        return None


def valid(data, name):
    return bool(data.get(name) and data.get(name+"Start")
                and identity(data[name]) == data[name+"Start"])


def probe(port):
    model = port == PORTS[0]
    if model and config["model"] is None:
        return "deaktiviert"
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=3)
    try:
        conn.request("GET", "/v1/models" if model else "/api/info")
        res = conn.getresponse()
        if model and res.status == 200:
            if any(m["id"] == config["model"] for m in json.loads(res.read(1048576))["data"]):
                return "HTTP 200 · Modell verfügbar"
            return "Modell fehlt"
        return f"HTTP {res.status}" + (" · Anmeldung erforderlich" if res.status == 401 else "")
    except (OSError, http.client.HTTPException, ValueError, KeyError, TypeError):
        return "nicht erreichbar oder ungültige Antwort"
    finally:
        conn.close()


def status(brief=False):
    with concurrent.futures.ThreadPoolExecutor(3) as pool:
        local, remote, model = pool.map(probe, [4096, PORTS[1], PORTS[0]])
    data = read()
    running = active() and valid(data, "pid")
    up = running and valid(data, "ssh") and data["phase"] == UP
    model_ok = config["model"] is None or "verfügbar" in model
    if brief:
        ok = bool(up)
        for label, result in (("OpenCode lokal", local), ("OpenCode Remote", remote)):
            reachable = result.startswith(("HTTP 200", "HTTP 401"))
            print(f"{label}: {'erreichbar' if reachable else result}")
            ok &= reachable
        print("Modell-API:", "Modell verfügbar" if "verfügbar" in model else model)
        if not up:
            print("SSH:", data["phase"] if running else OFF)
        return 0 if ok and model_ok else 1
    print("OpenCode lokal:", local, "\nOpenCode Remote:", remote, "\nModell-API:", model)
    print("SSH (verwaltet):", data["phase"] if running else OFF)
    if up:
        seconds = max(0, int(time.monotonic() - data["since"]))
        print(f"Dauer: {seconds//3600}:{seconds//60%60:02}:{seconds%60:02} · SSH-PID {data['ssh']}")
    print("Letzter Fehler (Historie):", data.get("error", "keiner"))
    return 0 if up and model_ok and remote.startswith(("HTTP 200", "HTTP 401")) else 1


def pinned():
    result = sp.run(["ssh-keygen", "-F", HOST, "-f", HOME/".ssh/known_hosts"],
                    capture_output=True)
    for line in result.stdout.splitlines():
        fields = line.split()
        if len(fields) >= 3 and fields[1] == b"ssh-ed25519":
            key = HOST.encode()+b" "+b" ".join(fields[1:3])+b"\n"
            fp = sp.run(["ssh-keygen", "-lf", "-"], input=key, capture_output=True)
            if PIN.encode() in fp.stdout.split():
                (ROOT/"host").write_bytes(key)
                return True
    return False


def forwards():
    if config["model"] is not None:
        yield PORTS[0], config["model_port"]
    yield PORTS[1], 4096


def command():
    args = ["ssh", "-F", "/dev/null", "-NT", "-i", KEY]
    if config["cloudflare"]:
        args.extend(["-o", "ProxyCommand=cloudflared access ssh --hostname %h"])
    for opt in ["IdentitiesOnly=yes", "BatchMode=yes", "StrictHostKeyChecking=yes",
                "HostKeyAlgorithms=ssh-ed25519", f"UserKnownHostsFile={ROOT}/host",
                "GlobalKnownHostsFile=/dev/null", "UpdateHostKeys=no", "ConnectTimeout=25",
                "ExitOnForwardFailure=yes", "ServerAliveInterval=30", "ServerAliveCountMax=3",
                "PermitLocalCommand=yes", "LocalCommand=echo REM_READY"]:
        args.extend(["-o", opt])
    for port, dest in forwards():
        args.extend(["-L", f"127.0.0.1:{port}:127.0.0.1:{dest}"])
    return args + [config["user"]+"@"+HOST]


def failure(raw):
    for patterns, message in [
        ((b"cloudflareaccess.com", b"cdn-cgi/access", b"browser", b"login", b"unauthorized",
          b"forbidden", b"403 forbidden", b"401 unauthorized", b"expired token",
          b"failed to get token", b"failed to fetch token", b"access denied"), LOGIN),
        ((b"permission denied", b"load key", b"identity file"), "SSH-Schlüssel nicht akzeptiert."),
        ((b"host key verification", b"host identification"), "SSH-Hostschlüssel prüfen."),
        ((b"address already in use", b"cannot listen"), BUSY),
    ]:
        if any(x in raw for x in patterns):
            return message


def session(data):
    with sp.Popen(command(), stdin=sp.DEVNULL, stdout=sp.PIPE, stderr=sp.STDOUT) as child:
        try:
            data.update(ssh=child.pid, sshStart=identity(child.pid))
            save(data)
            deadline = time.monotonic()+35
            raw = b""
            with selectors.DefaultSelector() as sel:
                sel.register(child.stdout, selectors.EVENT_READ)
                while not STOP.exists():
                    if sel.select(.25):
                        chunk = os.read(child.stdout.fileno(), 4096)
                        if not chunk:
                            break
                        raw = (raw+chunk.lower())[-8192:]
                        fatal = failure(raw)
                        if fatal:
                            return fatal
                        if data["phase"] != UP and b"rem_ready" in raw:
                            data.update(phase=UP, since=time.monotonic())
                            save(data)
                            event("SSH verbunden · Weiterleitung aktiv", True)
                    if child.poll() is not None:
                        break
                    if data["phase"] != UP and time.monotonic() > deadline:
                        return LOGIN if config["cloudflare"] else None
        finally:
            # Only the unreaped child of this supervisor can be signalled.
            if child.poll() is None:
                child.terminate()
                try:
                    child.wait(timeout=3)
                except sp.TimeoutExpired:
                    child.kill()


def supervise(fd):
    signal.signal(signal.SIGHUP, signal.SIG_IGN)
    signal.signal(signal.SIGTERM, lambda *_: STOP.touch())
    data = read()
    data.update(pid=os.getpid(), pidStart=identity(os.getpid()))
    delay = 2
    try:
        while not STOP.exists():
            data.update(phase=START, ssh=None)
            save(data)
            fatal = session(data)
            if STOP.exists():
                break
            if data["phase"] == UP and time.monotonic()-data["since"] >= 60:
                delay = 2
            msg = fatal or f"SSH unterbrochen · neuer Versuch in {delay} s"
            data.update(phase=msg, ssh=None, error=time.strftime("%F %T ")+msg)
            save(data)
            event(msg, bool(fatal) or delay == 2)
            if fatal:
                break
            until = time.monotonic()+delay
            while time.monotonic() < until and not STOP.exists():
                time.sleep(.2)
            delay = min(delay*2, 120)
    except Exception:
        data["error"] = "Startfehler · SSH, Python und cloudflared prüfen."
        event(data["error"], True)
    finally:
        data.update(phase=OFF, ssh=None)
        save(data)
        if STOP.exists():
            event("Remote getrennt", True)
        os.close(fd)


def stop():
    if active():
        STOP.touch()
        for _ in range(120):
            if not active():
                break
            time.sleep(.1)
        else:
            print("Trennung dauert noch. Status prüfen.")
            return 1
    print("Verwaltete Verbindung getrennt.")
    return 0


def start():
    if active():
        print("Remote:", read().get("phase", START))
        return 0
    try:
        for p, _ in forwards():
            with socket.socket() as sock:
                sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
                sock.bind(("127.0.0.1", p))
        if not pinned():
            raise ValueError("Gespeicherter ED25519-Hostschlüssel stimmt nicht überein.")
        if not KEY.is_file() or (config["cloudflare"] and not shutil.which("cloudflared")):
            raise ValueError("SSH-Schlüssel oder cloudflared fehlt.")
    except (OSError, ValueError) as exc:
        import errno
        msg = (BUSY if exc.errno == errno.EADDRINUSE else "SSH-Werkzeuge und Dateizugriff prüfen.") if isinstance(exc, OSError) else str(exc)
        save(dict(phase=OFF, error=time.strftime("%F %T ")+msg))
        event(msg, True)
        print(msg)
        return 1
    STOP.unlink(missing_ok=True)
    save(dict(read(), phase=START, pid=None, ssh=None))
    with lock("daemon", True) as lease:
        fd = lease.fileno()
        sp.Popen([sys.executable, Path(__file__).resolve(), "_run", str(fd)],
                 pass_fds=(fd,), start_new_session=True, cwd=HOME, stdin=sp.DEVNULL,
                 stdout=sp.DEVNULL, stderr=sp.DEVNULL)
    print("Remote-Verbindung startet im Hintergrund · macbridge status")
    return 0


def main(cmd):
    if cmd == "logs":
        if LOG.exists():
            print("\n".join(LOG.read_text().splitlines()[-40:]))
        return 0
    if cmd in ("status", "check"):
        if cmd == "check":
            for _ in range(60):
                if not active() or read().get("phase") != START:
                    break
                time.sleep(.2)
        return status(brief=cmd == "check")
    if cmd == "login":
        if not config["cloudflare"]:
            print("Cloudflare ist deaktiviert.")
            return 1
        print("Cloudflare-Anmeldung im Browser abschließen.")
        if sp.call(["cloudflared", "access", "login", "--quiet", "https://"+HOST],
                   stdout=sp.DEVNULL, stderr=sp.DEVNULL):
            print("Anmeldung fehlgeschlagen. Browser und Cloudflare Access prüfen.")
            return 1
        cmd = "start"
    if cmd not in ("start", "restart", "stop"):
        print("macbridge [start|stop|restart|status|logs|login|check]")
        return 2
    with lock("command"):
        if cmd in ("restart", "stop"):
            result = stop()
            if result or cmd == "stop":
                return result
        return start()


if __name__ == "__main__":
    ROOT.mkdir(mode=0o700, parents=True, exist_ok=True)
    try:
        config = load_profile(PROFILE)
    except (OSError, ValueError, TypeError):
        sys.exit("Check ~/.config/rem-dev/profile.json")
    HOST, PIN = config["host"], config["fingerprint"]
    KEY = HOME/".ssh"/config["key"]
    if len(sys.argv) == 3 and sys.argv[1] == "_run":
        if not os.path.samestat(os.fstat(int(sys.argv[2])), (ROOT/"daemon").stat()):
            sys.exit(2)
        fcntl.flock(int(sys.argv[2]), fcntl.LOCK_EX | fcntl.LOCK_NB)
        supervise(int(sys.argv[2]))
    else:
        sys.exit(main(sys.argv[1] if len(sys.argv)>1 else "start"))
