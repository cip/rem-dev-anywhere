# Connect a host or replace a device

## Prepare the host

1. Use a host you administer. On a Mac with OpenCode v2 already installed,
   inspect `bash setup-mac.sh`; run it without arguments to check tools and
   the local endpoint. After verifying service binding and authentication,
   `bash setup-mac.sh --start` requests a service start. Check listening
   addresses on the host. Keep OpenCode and optional inference on loopback.
2. Provide an existing, trusted SSH route on port 22, optionally through
   an already configured Cloudflare Access application. No public model or
   OpenCode listener is needed. The scripts do not configure SSH or Cloudflare.
3. Use a dedicated key with forwarding-only privileges. Limit permitted
   destinations to `127.0.0.1:4096` and the actual model port if used.
   Disable shell, PTY, agent and X11 access for that key. Test restrictions
   separately on the host. Keep an independent recovery route.
4. Verify the ED25519 fingerprint directly on the host, for example with
   `ssh-keygen -lf /etc/ssh/ssh_host_ed25519_key.pub`. Transfer the verified
   **public** host key into the phone's `~/.ssh/known_hosts` under the exact
   DNS name. Never trust a new fingerprint solely from a network scan.

## Phone

Install `openssh` and, for Access only, `cloudflared` using Termux packages.
Keep a device-specific SSH identity under `~/.ssh` with private permissions.
Only the public half goes to the host. Batch mode needs a key available
without a password prompt, for example through an unlocked SSH agent.

```sh
umask 077
mkdir -p "$HOME/.config"
cp -i profile.example.json "$HOME/.config/rem-profile.json"
```

Edit that copy. Set the DNS name, user, key **filename**, verified fingerprint
and proxy flag. Use `"model": null` for remote OpenCode alone; leave
`model_port` a valid integer. Otherwise specify the exact ID returned by
`/v1/models` and the remote model port. No credentials belong in the profile.

```sh
python setup-android.py --profile "$HOME/.config/rem-profile.json"
python setup-android.py --profile "$HOME/.config/rem-profile.json" --apply
macbridge start
macbridge check
```

Use `http://127.0.0.1:14096` for remote OpenCode, and optionally
`http://127.0.0.1:28081/v1` as the local provider base URL. Configure providers
in OpenCode separately. The model check expects an unauthenticated model
list on the forwarded port. Other Android apps may reach loopback ports;
use only trusted devices and stop forwarding when idle. HTTP 401 shows an
HTTP response; verify sign-in and the intended project in the client.

`macbridge` alone starts in the background. `status` shows history; `logs`
shows recent fixed messages. `restart` and `stop` affect the managed tunnel.
For Access, use `login` interactively if prompted. Known login failures
suspend retries. Other disconnects retry after 2–120 seconds. Android may
kill background processes. Restart from the widget after checking for
occupied ports. No automatic reboot recovery. Keep the profile in place
until `macbridge stop` completes. The **Remote** menu offers local-only launch.

## Recovery checklist

- Record reviewed commit, versions, non-secret profile, provider IDs, installation
  paths and device-specific notes in separate private storage. Keep tokens,
  private keys, session databases and encrypted recovery material outside Git.
- On a new phone restore prerequisites, issue a fresh key, authorize its public
  half, check host identity independently, then stage and install. Pair again.
  Revoke the old device key after verification. Restore project data separately.
- On a new host restore project files, services and model from trusted sources.
  Verify the new host identity before replacing the old pin. Test both servers,
  the model list, a harmless request if authorized, and stop/start. Verify
  device sleep and network changes separately.
- To roll back, stop the tunnel. Compare files against the installer preview.
  Remove only files created by this installation: `~/start-dev.sh`,
  `~/.shortcuts/OpenCode`, `$PREFIX/bin/dev-doctor` and, for remote installs,
  `~/.shortcuts/Remote`, `$PREFIX/bin/macbridge`, `~/.config/rem-dev/profile.json`.
  Archive `~/.local/state/rem-dev` privately if needed. Restore any manually
  migrated originals. Keep unrelated keys and OpenCode data intact.

For an existing host follow [the doctor guide](DIAGNOSTICS.md) before
starting anything. Omit job bindings for indirect supervisors. Use the
Android role only on the phone or in an isolated fixture.
