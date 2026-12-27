# REM-DEV-ANYWHERE

**Use an Android phone as a development workstation.** Launch OpenCode from
Termux:Widget, keep projects on the phone or work on a remote machine, and
optionally connect an OpenAI-compatible model. The first release targets a
standard Termux installation with OpenCode v2. The widget UI is German.

**[Start in ChatGPT](CHATGPT_START_HERE.md)** · [Remote setup and recovery](docs/RECOVERY.md) · [Agent skill](skills/mobile-workspace/SKILL.md)

## Choose a setup

| What you want | What runs on Android | What runs remotely |
|---|---|---|
| Phone only | Termux, OpenCode, widget | Nothing required |
| Remote development | Same tools plus SSH | OpenCode on loopback port 4096 |
| Remote development and inference | Same tools plus a model endpoint | OpenCode and a compatible model server |

The server you select in the app determines where files, commands and sessions
live. A remote model can answer a local session without moving the project.
Prompts and any included code still travel to that model.

## Try it safely

Install Termux and Termux:Widget from a compatible signing source, the OpenCode
Android client, and a working [OpenCode v2 CLI](https://opencode.ai/docs/) in
Termux. Check `opencode --version` and `opencode service --help` first.
The installer handles launchers and diagnostics. It assumes the CLI is already
compatible with your phone. No Android SDK is needed for the launcher.

```sh
pkg install git python curl
git clone https://github.com/cip/rem-dev-anywhere.git
cd rem-dev-anywhere
python setup-android.py                         # preview
python setup-android.py --stage "$TMPDIR/rem-demo"  # new directory only
```

Inspect the scripts and planned destinations. For remote access, **first**
follow [the profile guide](docs/RECOVERY.md) and add `--profile PATH` to
the preview and install commands. For phone-only use:

```sh
python setup-android.py --apply
```

Add **OpenCode** from Termux:Widget to the home screen and tap it. Select
the local server in the app and run `dev-doctor` in Termux. The launcher
expects `127.0.0.1:4096` and the official Android app. Authentication and
pairing are separate steps. No boot action, package upgrade or wake lock is
enabled. Differences from an existing installation block the entire preflight;
compare a staged copy and preserve the original before migrating.

## Diagnose an existing workspace

From a reviewed checkout, use `python3 -B dev-doctor --android` on the phone
or `python3 -B dev-doctor --host` on the host. Add `--offline` to skip HTTP
and `--json` for schema 1. Installed `dev-doctor` still defaults to Android. A host plan can compare separate CLI, desktop and listener versions without executing them.
See [diagnostics, evidence limits and exit codes](docs/DIAGNOSTICS.md).

## Part of the REM ecosystem

**REM-DEV-ANYWHERE** prepares the workspace. **[REM-APP-CREATE](https://github.com/cip/rem-app-create)**
guides Android architecture, model-based testing, CI and APK delivery. Both
work independently. To use both, open your app repository in your chosen
workspace and follow the companion's [chat guide](https://github.com/cip/rem-app-create/blob/main/CHATGPT_START_HERE.md).
Installing workspace scripts leaves project files and agent skills alone.

## Development

Use `main` for the published baseline and [develop](https://github.com/cip/rem-dev-anywhere/tree/develop)
for experiments. Submit short-lived branches to `develop`; promote reviewed
changes via PR to `main`. Run `python3 -m unittest -v` on Linux, macOS or Termux.
Record the commit and distinguish simulated tests from device checks.
This initial release has no macOS hardware certification or universal
Termux binary installer. The Mac helper checks prerequisites and optionally
starts an installed service. See [LICENSE](LICENSE) (MIT).


## Workspace architecture and host recovery

Start with [where files and inference live](docs/ARCHITECTURE.md).
Use [host recovery and diagnostics](docs/HOST-RECOVERY.md) for a replacement
or an outage. [Proposed tooling](docs/TOOLING-PLAN.md) is a roadmap.
