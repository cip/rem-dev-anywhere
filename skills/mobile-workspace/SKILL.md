---
name: mobile-workspace
description: Set up, diagnose or restore a Termux OpenCode workspace with optional SSH forwarding to a remote host and model.
---
# Mobile workspace

1. Identify the target device, selected branch and commit, installed tools,
   existing shortcuts and working endpoints. Inspect names and versions only.
2. Choose local, remote or remote with inference. Map project and model
   locations explicitly. Follow `docs/RECOVERY.md` for remote prerequisites.
3. Preview `python setup-android.py` at the reviewed checkout. Add an external
   `--profile` if needed. Stage in a new directory and compare before changing
   anything. Resolve conflicts with the owner. Never copy secrets to the repo.
4. Apply only within authorized scope. Do not disconnect working sessions,
   change host trust, expose listeners or start paid services implicitly.
5. Test `dev-doctor`, widget launch and, when applicable, `macbridge check`.
   Distinguish transport, HTTP, pairing, inference and on-device execution.
   Report gaps, backup paths and rollback. Record sanitized configuration
   changes in the private recovery record with permission.


## Replace or audit a host

1. Read [architecture](../../docs/ARCHITECTURE.md) and [host recovery](../../docs/HOST-RECOVERY.md).
2. Compare CLI, desktop and active server separately. Identify the model
   worker, data roots, project owner and the last working route. Do not read
   session contents or secret values. Stop if trust or ownership is uncertain.
3. Stage the phone-only fallback before changing dependencies. For migration
   verify a spare route, app login and a disposable project on each device.
4. Record current evidence, test scope, conflicts and rollback privately.
   Preserve existing shortcuts and host trust until acceptance.
