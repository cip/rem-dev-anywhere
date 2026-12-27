#!/usr/bin/env python3
"""Preview by default. Write only new files in Termux or an isolated staging tree."""
import argparse
import os
from pathlib import Path
import shutil
import sys

from bridge import load_profile

os.umask(0o077)
src = Path(__file__).resolve().parent
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--profile", type=Path, help="Enable remote access with this JSON profile")
mode = parser.add_mutually_exclusive_group()
mode.add_argument("--apply", action="store_true")
mode.add_argument("--stage", type=Path, help="Write an isolated home and usr tree")
args = parser.parse_args()
home = args.stage / "home" if args.stage else Path.home()
prefix = args.stage / "usr" if args.stage else Path(os.getenv("PREFIX", "/nonexistent"))
if args.apply and (str(prefix) != "/data/data/com.termux/files/usr" or home != prefix.parent/"home"):
    sys.exit("Apply requires a standard Termux installation.")
if args.stage and args.stage.exists():
    sys.exit("Select a new staging directory.")
files = {home/"start-dev.sh": src/"start-dev.sh",
         home/".shortcuts/OpenCode": src/"OpenCode",
         prefix/"bin/dev-doctor": src/"dev-doctor"}
required = ["bash", "curl", "opencode", "python"]
profile = home/".config/rem-dev/profile.json"
if args.profile:
    try:
        p = load_profile(args.profile)
    except (ValueError, TypeError, OSError):
        sys.exit("Invalid profile. Check profile.example.json.")
    required += ["ssh", "ssh-keygen"] + (["cloudflared"] if p["cloudflare"] else [])
    files.update({profile: args.profile, home/".shortcuts/Remote": src/"menu.sh",
                  prefix/"bin/macbridge": src/"bridge.py"})
elif profile.exists():
    sys.exit("Existing remote profile detected. Review it and pass --profile explicitly.")
missing = [tool for tool in required if not shutil.which(tool)]
if missing:
    print("Missing tools:", ", ".join(missing))
conflict = False
new = {}
for target, source in files.items():
    content = source.read_bytes()
    if target.is_symlink() or target.exists():
        same = (not target.is_symlink() and target.is_file() and target.read_bytes() == content
                and target.stat().st_mode & 0o777 == (0o600 if target == profile else 0o700))
        print("unchanged" if same else "CONFLICT", target)
        conflict |= not same
    else:
        print("create", target)
        new[target] = content
if conflict or (args.apply and missing):
    sys.exit("No files written. Review conflicts and prerequisites.")
if args.apply or args.stage:
    for path, content in new.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("xb") as f:
            f.write(content)
        path.chmod(0o600 if path == profile else 0o700)
else:
    print("Preview only. Use --apply after review.")
