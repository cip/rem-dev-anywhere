# Diagnose without starting anything

The doctor runs on the machine being assessed. Use Python 3.9+ with its
standard library. Run from a reviewed checkout to compare files. A previously
installed copy keeps its original behavior until a separately approved upgrade.

```sh
python3 -B dev-doctor                       # Android, local HTTP checks
python3 -B dev-doctor --android --offline  # no HTTP or SSH connections
python3 -B dev-doctor --host --json        # on the host, never through an SSH shell
python3 -B dev-doctor --host --offline --json
```

The standalone installed Termux command is `dev-doctor`. On macOS call
`python3 -B dev-doctor --host` from the checkout. The shebang targets Termux.
Run as the normal workspace user with a trusted PATH. Never use sudo. This
diagnostic does not start services, call the bridge, enroll keys, invoke an AI
provider for generation, authenticate, follow redirects, install or repair.
It inspects local metadata and may invoke fixed system utilities. Offline
skips **all** HTTP probes, including loopback. Local package, socket-table,
process, public key and OS queries are still allowed.

## Android

Without a profile the local tools, launcher, shortcut and local server are
checked. A stray bridge command triggers an advisory. No remote targets are
assumed. With `~/.config/rem-dev/profile.json`, the doctor also checks the
remote shortcut, bridge tools, optional proxy, SSH file permissions and
ED25519 enrollment, the supervisor and child PID/start pairs, remote endpoint
and any configured model. A null model disables its catalog check. SSH private
key contents are never inspected. A matching pin is evidence about local
enrollment only. An unknown pin requires independent verification; never
enroll a replacement just to clear a diagnostic.

For an older supervisor using the same state format, explicitly select a
reviewed profile and, if necessary, the directory containing `state.json`:

```sh
python3 -B dev-doctor --android --profile "$HOME/example/phone.json" \
  --state-dir "$HOME/example/state" --offline
```

An external profile describes the intended checks. Confirm the real manager
uses the same settings. Its menu can have a different name. The reference
menu is advisory for an external profile. The doctor never parses translated
bridge output or reads raw logs. PID and start ticks cannot prove socket
ownership. A responding forwarded port with no matching processes is a conflict
to investigate locally. Never kill its owner based on this finding.

The checkout can compare regular launcher, widget and bridge bytes. Symlinks,
missing source files and standalone installs can leave comparisons unverified.
The doctor reports multiple config layers and custom roots without reading
provider secrets or resolving effective precedence. Package visibility does
not verify that a launcher activity works. CLI version evidence comes from
versioned launcher or package paths; package metadata may describe a different
binary. A working endpoint can outlive a removed launcher.

## Host

The default server port is 4096. Use `--host --profile PATH` with a separate
diagnostic plan for alternate ports, expected auth, optional model or job
checks. Keep this file private and outside the checkout. Example:

```json
{
  "schema": 1,
  "role": "host",
  "server": {"mode": "existing", "bind": "127.0.0.1", "port": 4096, "auth": "required"},
  "inference": {"enabled": true, "model": "example-model", "port": 8080},
  "jobs": ["org.example.service", "org.example.guard"],
  "dependencies": [[0, 1]]
}
```

`server` is required in a host plan. Auth can also be `unknown`. Omit inference
or use `{"enabled":false}` to skip discovery. Ports must be distinct integers
in 1–65535. Jobs and dependencies are optional. Index pairs mean dependent,
prerequisite. Only simultaneous PID observations are reported; startup order
and readiness require separate checks. The proposed `projects` and `transport`
fields have no effect. Never pass an inventory export as an executable plan.

### Optional host plan extensions

The following example declares an independent version per role, two GUI
jobs and an optional catalog. Use only a reviewed plan on the host. A phone
profile and a descriptive hardware inventory are different formats.

~~~json
{
  "schema": 1,
  "role": "host",
  "server": {"mode": "existing", "bind": "127.0.0.1", "port": 4096, "auth": "required", "job": 0},
  "inference": {"enabled": true, "model": "example-model", "port": 8080, "required": false, "job": 1},
  "versions": {"cli": "1.1.0", "desktop": "1.2.0", "server": "1.3.0"},
  "jobs": [
    {"domain": "gui", "label": "org.example.workspace", "required": true},
    {"domain": "gui", "label": "org.example.worker"},
    {"domain": "system", "label": "org.example.socket", "on_demand": true}
  ]
}
~~~

- String entries still use the current launchctl list. Objects support
  current, gui (current UID) and system. The explicit domains use only the
  services table of launchctl print. Resource limits, permissions or format
  changes can leave evidence unverified. A missing label in a visible table
  differs from an unavailable table. Neither proves absence on the machine.
- Jobs are advisory by default. A required job must report a PID, or be
  registered with on_demand explicitly true. That flag describes intended
  behavior. It never proves activation. Dependency checks remain advisory
  observations of simultaneous PIDs. A registration alone cannot satisfy them.
- Use job indices only for a service that directly owns its socket. A
  supervisor whose child owns the socket is a different topology. Omit job
  for a manually started process or worker child. A visible PID mismatch
  fails the check. Missing PID evidence stays unverified. No PID is printed.
- The IPv4 and IPv6 loopback listener count and distinct process count
  come from numeric lsof fields on the selected TCP port. Wildcard or
  non-loopback bindings fail even for optional inference. Duplicate processes
  require review. IPv6 visibility does not change the IPv4 HTTP probe.
  ps requests UID and executable name only for a single visible process.
  Same-user and job matches cannot authenticate the application.
- Enabled inference requires catalog discovery by default. Set required to
  false for an advisory catalog failure. The doctor may include a numeric
  context_length from the matching entry. A catalog, GPU count or process
  does not measure accelerator use, free memory headroom or generation.

### Version and hardware evidence

The host never runs the discovered CLI or server. It checks versioned
paths and the standard Desktop bundle. On macOS it can also recognize a
unique OpenCode CLI user-agent marker in the final MiB of a regular executable
64-bit little-endian Mach-O file with a recognized basename. This is a build
hint, not a signature check. Universal binaries, wrappers, renamed or upgraded
files and absent markers may prevent or invalidate attribution. The CLI
and listener are evaluated independently. A listener marker requires one
same-user OpenCode process, plus a matching PID if a direct job was declared.
The observed path can change between checks. An anonymous numeric version
is another source. A conflict with a marker produces a warning. A 401 alone
provides no version. Offline mode can still report static evidence.

Without versions, distinct observed versions yield an advisory warning.
With versions, specify all three numeric role versions. Missing evidence stays
UNVERIFIED. Different values from the reviewed plan produce a warning.
Expectations never fill gaps in observations or trigger updates.

On macOS, hardware evidence includes a recognized machine identifier, CPU
count, memory, free space on the home volume, an optional Apple GPU core
count from the local registry and current power source and idle assertion.
Unsupported or hidden hardware stays unverified. Assertions can change
immediately. The doctor does not identify their owner or promise remote
access after sleep or restart. Other platforms have partial coverage.

## Evidence and output

Online requests use IPv4 loopback only: `GET /api/info` and, when selected,
`GET /v1/models`. No proxy, redirects, pairing or credentials. Connect timeout
2 seconds; response deadline approximately 3 seconds, body limit 1 MiB.
Requests can appear in the existing service's access log. An anonymous 401
shows a challenge; successful login remains unverified. A 200 JSON object is
an anonymous response and fails a required-challenge policy. A catalog needs
a valid `data` list and the selected ID. It never proves inference.

`--json` emits one object. Example excerpt:

```json
{"schema":1,"role":"android","offline":false,"exit":0,"checks":[
  {"id":"local.http","state":"OK","reason":"auth_challenge","required":true,"status":401},
  {"id":"local.login","state":"UNVERIFIED","reason":"no_credentials_sent","required":false}
]}
```

Read checks by `id`. Allow additional IDs and fields. Each has a stable
machine reason, required flag and state: `OK` observed, `WARNING` review,
`ERROR` failed, `SKIPPED` outside selected scope, `UNVERIFIED` insufficient
evidence. Exit 0 means required checks in the selected scope passed. Exit 1
includes unverified required checks. Exit 2 means invalid profile or arguments;
argument syntax errors use standard CLI stderr. Output omits paths, hosts,
account names, model IDs, process arguments, raw responses and credentials.
Treat diagnostic metadata as private.

## Verification and rollback

Run `python3 -B -m unittest -v` and stage local and remote profiles separately.
Expect an offline synthetic remote stage without keys or processes to report
missing enrollment and managed state. It must leave the tree untouched.
Verify real package visibility, service ownership and app sign-in separately.
For a checkout-only trial, return to the previous checkout; no device rollback
is needed. No profile migration is required. Upgrading an installed script
needs separate review: retain a private copy and restore only if the installed
bytes still match the approved upgrade. The installer refuses differing files.

### Host validation checklist

Run all four combinations of text or JSON with and without --offline.
Repeat with a reviewed private host plan. Compare stable IDs and reasons,
allowing for transient readings. Check socket ownership with a local operator.
Test nonstandard binaries, idle services, masked process data and error
responses using fixtures. Never provoke real service failures. For a synthetic
phone stage on a machine providing only python3, expect tool.python to fail
until a temporary test-only PATH provides python. Never add a global alias.
A remote stage without keys and manager state should fail required checks.

The Mac validation run covered 33 passing tests, both isolated stage modes
and real host output in both formats with and without a plan. The same
standalone candidate passed 33 tests and a checkout-only Android regression
in both formats, offline and online, with default and explicit profile settings.
No live installation, app login or model generation was tested. To roll back
a checkout trial return to the previous reviewed revision and omit new profile
fields. Older validators reject those additions. Keep the profile outside
the public checkout and owner-readable only.
