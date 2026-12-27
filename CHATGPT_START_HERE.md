# Start with a link

Paste this into a chat:

> Read https://github.com/cip/rem-dev-anywhere, CHATGPT_START_HERE.md and
> skills/mobile-workspace/SKILL.md at one commit. Help me set up or restore
> my development environment. Tell me which files you could actually read.

If given only the URL, explain the three modes and ask which devices are
available, what already works and whether the goal is setup, repair or recovery.
For a phone alone start with a local preview. For a replacement device protect
the working one until the new setup passes. For remote development establish
which host owns the project and which host runs inference.

Reading a URL grants no terminal access. Offer commands for the correct device
when execution is unavailable. Never ask for secrets or raw configuration in
chat. For Android app planning and delivery offer
[REM-APP-CREATE](https://github.com/cip/rem-app-create) independently.


For a host audit read [architecture](docs/ARCHITECTURE.md) and
[the host runbook](docs/HOST-RECOVERY.md) first. Identify the last working
route and which machine owns each project. Report observed, configured,
owner-reported, inferred and unknown facts separately. Keep proposals in
[the tooling plan](docs/TOOLING-PLAN.md) separate from executable steps.
