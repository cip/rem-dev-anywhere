# Proposed implementation sequence

**Implementation update:** [Diagnostic semantics](DIAGNOSTICS.md) describes the
current doctor, including offline mode, schema 1 (uppercase states), local
host profiles and bounded probes. References below to the original doctor
and proposed output describe the design baseline. The installer, launcher
and bridge remain separate work items.

All future options below are design proposals. Keep the existing phone CLI and profile backward compatible. Use plain files and the existing Python standard library. The Mac script can retain a small shell bootstrap. Do not introduce a mandatory daemon, database or vendor API.

## P0 · distinguish discovery, reachability and access

1. Preserve setup-mac.sh with no arguments as a probe. Before any future start resolve the executable and running owner separately, identify managed, custom or unknown service, user and port, then refuse conflicts. Return a plan if Python is unavailable. Never fall back to a package installation.
2. Share a small ordered list of checks between dev-doctor and host inspection. Current dev-doctor checks local binaries, executable shortcuts, local HTTP 200/401 and optional macbridge status. Current macbridge check also tests local availability. Keep those meanings compatible. Add opt-in machine output and explicit offline mode. Never print headers, response bodies, signed URLs, raw process arguments or environment dumps. Bound timeouts, response size and redirects. Distinguish an unavailable optional feature from a broken required one.
3. Add a separate, optional host profile. Do not insert fields into the current strict Android schema. Synthetic proposal:

~~~json
{
  "schema": 1,
  "role": "host",
  "server": {"mode": "existing", "bind": "127.0.0.1", "port": 4096, "auth": "required"},
  "transport": "direct-ssh",
  "inference": {"enabled": false},
  "projects": ["example-worktree"]
}
~~~

Normalize the actual platform and selected components, with a separate observed manifest. Keep paths relative to approved roots. Record version, source, digest, supported architecture, required or optional status and evidence time per component. Unknown values stay unknown. Never capture secrets as drift inputs.

~~~json
{
  "schema": 1,
  "checks": [
    {"id": "server.http", "state": "ok", "status": 401},
    {"id": "server.login", "state": "unverified"},
    {"id": "model.catalog", "state": "skipped"}
  ]
}
~~~

Proposed exit codes: 0 required checks satisfied, 1 required failure, 2 invalid plan. Unverified required checks cannot produce a success. Report optional warnings separately. Probe authenticated state only through an approved local mechanism. Do not generate tokens, pair, execute tools or invoke models by default.

## P1 · reproducible staging, rollback and drift

- setup-android.py already previews, stages into a new tree and refuses conflicts. Add read-only comparison for provider fragments, custom roots and JSONC. Treat comments and existing values as user-owned. Report manual merge paths when round-trip preservation is uncertain. Check executable bits, stable notification identifiers and pre-existing shortcuts.
- Host plan algorithm: validate schema and paths, detect capability, resolve exact versions, compare observed with desired, classify create / identical / conflict / unsupported, stage to a new owner-only tree, present exact actions. Default to preview. Require permission per installation or live change. Separate explicit service activation from file installation.
- Write only approved paths after checking that the live digest still equals the preview. Reject symlinks in path components and shared temporary directories. Make an encrypted, tested backup for changes. Use atomic publication and a per-run journal with non-secret metadata. Reapply must make zero changes. Rollback restores only matching outputs from that run and stops on later edits.
- Keep an explicit backup allowlist. Check independent recovery factors and restore in a fresh root. Record whether each test used a fixture, a real host or an actual phone. Compare version drift by role, e.g. desktop and remote may intentionally differ. Reject an unknown fingerprint as a trust conflict. Evaluate optional inference with a capability adapter, never assume accelerator availability from CPU architecture.

## P2 · portability and maintenance

Add service-manager adapters only after a second host type has a test fixture. Keep Linux, other architectures, alternate accelerators, hosted providers and smaller models behind capability checks. A host replacement changes trust independently of the workspace. Separate connector readiness from optional applications. Make launch-at-login an explicit choice after a supervised reboot and a rollback drill. Keep remote login, firewall, DNS, authentication and licenses operator-owned.

## Acceptance matrix

| Fixture or rehearsal | Expected result |
|---|---|
| Clean local phone, no host | Local preview and stage succeed, no bridge required |
| Existing JSONC, changed widget, symlink or occupied port | Conflict before write, existing process and bytes unchanged |
| Rerun identical plan, then simulate a later user edit | Zero writes on rerun. Rollback refuses changed target |
| Fake 401, 200, redirect, timeout, malformed or oversized catalog | Distinct diagnostic outcomes and no response body in output |
| Two CLI versions and isolated server | Correct owner selected. No double start |
| No accelerator, low memory or missing package | Optional backend skipped with explicit reason |
| Direct SSH and proxy with expired login | Bounded retry for network errors, user action for authentication |
| Host-key replacement, two-device loss | Refuse unknown trust until verified. Restore independent local mode first |
| Approved spare-device drill | Verify real widget, lock, network transition, correct project owner and two distinct session roots |

Existing regression commands from a clean checkout:

~~~sh
python3 -B -m unittest -v
stage=$(mktemp -d)
python3 -B setup-android.py --stage "$stage/local"
python3 -B setup-android.py --profile profile.example.json --stage "$stage/remote"
~~~

The example pin is deliberately unusable for a live login. The proposed fixtures above extend current tests. Do not claim them as implemented.

## Specific regression targets from source review

- start-dev.sh polls the root page with curl -f while dev-doctor accepts an authentication challenge from /api/info. Add a fixture where the root challenges a client but the server is already active. Ensure the launcher cannot request another start solely because a password is required.
- The widget selects --macbridge when the profile exists. Test that remote failure keeps the phone-only workflow available and that the configured Android launch activity is installed. Preserve existing shortcuts on conflict.
- The current pin check requires an independently verified ED25519 entry in known_hosts. A profile string alone is insufficient. Report a missing enrollment and a changed key separately without enrolling either.
- The bridge CLI creates a state directory before command dispatch. A future strictly read-only doctor should avoid that side effect and parse safe structured output rather than translated messages.

## Host validation follow-up

The doctor now compares role versions, job domains and direct listener PIDs.
Keep these as observations for future drift reports. Do not select a startup
command from the default CLI or infer activation from a registered socket.
Next tests should cover other host platforms, worker-child topologies and
release metadata changes. See [current behavior](DIAGNOSTICS.md).
