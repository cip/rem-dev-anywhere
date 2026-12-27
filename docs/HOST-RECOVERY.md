# Recover a host without losing the working route

This is an operator procedure. Only commands explicitly described as current exist today. Prepare a spare route, trusted local access and an approved backup before changing a host. Never restart its only connector to diagnose a failure.

## Prepare and inspect

1. Select the least complicated mode in [Architecture](ARCHITECTURE.md). Phone-only users can skip all host steps. Keep direct SSH on an existing trusted network when available. A managed proxy is optional.
2. Resolve OS, architecture, tool paths, active server executable and data roots independently. Check ownership of the chosen working tree. Inventory only versions, permission flags, bind addresses and safe service labels. Shell PATH, desktop helpers and service launchers may point to different versions.
3. For an Apple host, check architecture, OS and available storage with uname -m, sw_vers and df -h. Inspect power assertions locally. Check developer tools with xcode-select -p. Recreate JDK, SDK and wrapper only for projects built on that host. Obtain tools from approved sources and validate installer signatures and licenses. On other hosts use their native service manager and socket inspection. The current Mac script explicitly requires Darwin.
4. For a fresh host, review the [OpenCode server commands](https://opencode.ai/docs/cli/web) for the installed version. Choose one server owner, isolated configuration and data roots, user-only credentials and a disposable project. Confirm support for the chosen authentication mechanism. Avoid combining a default managed service and a custom launcher on one port. No command in this procedure changes SSH, firewalls or public DNS.
5. Current: run bash setup-mac.sh without flags to check dependencies and the loopback HTTP response. It checks opencode, ssh-keygen and curl. Its optional --start requests a managed service start. It does not infer a custom launch context, assert listener ownership or validate access policy. Never use --start as a generic repair.
6. If inference is desired, select a provider and a licensed compatible export. Record publisher, revision, digest, backend, architecture, minimum OS, context, output budget and concurrency. Check RAM or unified memory, accelerator support, disk for download and rollback, and competing builds. Verify binaries and weights separately. Text-only, tool and reasoning support vary. A Metal export, another backend's quantized file and a draft model are not interchangeable. Never ship model files with this project.
7. Check the actual service bindings before enrollment. Require loopback unless a separately reviewed design says otherwise. Use a dedicated key with a verified host pin. Review both local and reverse forwarding, socket forwarding, PTY, command execution and source limitations. [OpenSSH permitopen](https://man.openbsd.org/sshd.8) limits local TCP destinations. It alone does not constrain reverse listeners. Other apps may reach unprotected phone loopback ports. Prefer application authentication when available.
8. For [Cloudflare SSH](https://developers.cloudflare.com/cloudflare-one/networks/connectors/cloudflare-tunnel/use-cases/ssh/ssh-cloudflared-authentication/), review identity policy, audience, session expiry, DNS, connector and route order independently. Verify anonymous denial before testing authorized access. Do not publish an inference listener. Prefer a separate rehearsal hostname. Browser pairing, transport identity and app credentials are separate.
9. On a replacement phone generate a new identity, compare the independently obtained host fingerprint, stage the reviewed profile and preserve JSONC. Follow [existing rollback rules](RECOVERY.md). Check phone and host with different synthetic file markers. For both devices lost, recover account access first, then phone-only, then locally verified host and fresh trust. Retire old devices only after acceptance.

## Diagnose in order

| Signal | What it establishes | Next low-impact check |
|---|---|---|
| No local CLI | PATH or installation gap | Compare interactive and service contexts |
| Refused or timeout | No response on selected path | Check power, listener, working directory and port owner before reconnecting |
| 401 on /api/info | HTTP challenge only | Use authorized app login. Never post credentials or pairing links |
| Anonymous 200 | Some endpoint responded | Verify expected auth policy and process owner before enabling remote access |
| 302 or connector ready | Redirect or local connector status | Confirm destination and Access policy separately |
| SSH host mismatch | Trust failure | Stop retries and verify identity independently |
| SSH healthy but model absent | Transport can outlive a worker | Check model selection, permissions, memory and /v1/models ID |
| Catalog present but tool fails | Catalog is weaker evidence than execution | Inspect provider fields and approval policy. Obtain consent before inference |
| No prior sessions | Possibly a different data root | Compare app, version and database path without reading conversations |
| Dropped on screen lock | Power or background policy is possible | Observe both devices with local fallback before changing settings |

## Backup boundary

Keep generic templates and tests public. Keep personal paths, versions, non-secret pins and approved deltas in a separate private record. Keep all credentials, key material, databases, logs and model artifacts outside Git. Prefer re-enrollment. Protect irreplaceable material with an approved encrypted backup, independent recovery factors and an offline copy. Stage explicit allowlisted paths, reject symlink escapes and use app-supported consistent exports for authorized data. A running SQLite database may have WAL state. See the [online backup API](https://www.sqlite.org/backup.html). Restore to an isolated profile before any cutover. Roll back only owned changes that still match the installation manifest. Never overwrite newer work.
