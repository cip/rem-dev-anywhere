# Choose the machine that owns the work

Start with two decisions. Which server may edit the checkout? Which model may receive its contents? Switching the model changes where inference runs. Switching the server changes the filesystem, tool permissions and session store. A phone is sufficient for the local workflow.

**Evidence.** “Current” describes code in this source tree. “Plan” describes design targets. A successful preview or staged installation is not an on-device test. The phone, host, transport and model may have independent release cycles.

## System and data flow

~~~mermaid
flowchart LR
  UI[Phone app] --> T[Local server]
  T --> F[Phone files and sessions]
  T --> P[Selected provider]
  T --> M[Optional model forward]
  UI --> R[Optional server forward]
  R --> H[Host workspace server]
  H --> D[Host files and session store]
  H --> P
  M --> I[Host inference]
  H --> I
  L[Host desktop] --> W[Desktop workspace and store]
  L --> I
~~~

| Mode | Files, tools and history | Inference and egress | Failure boundary |
|---|---|---|---|
| Phone and cloud | Local server in Termux | Selected provider receives request context | No host needed. Network, provider access and quota still matter |
| Phone plus host model | Local server, same phone files and tools | Prompts, selected code and tool outputs travel through the model forward | If the model drops, choose another approved provider or continue editing |
| Phone controls host | Host server and its working directory | Phone sends commands and receives results. Host selects model | Host unavailable means no access to its unpushed state |
| Direct host work | Desktop or CLI project and configured store | Host or permitted provider | No phone required. Separate server roots can have separate histories |
| No host | Independent local checkout and local tools | Optional external provider or supported on-device model | Offline work can continue without an agent. Sync through reviewed Git changes |

Only active tools require their own dependencies. A phone shell does not supply a host SDK. Choosing a local model does not disable networked tools, analytics or Git uploads. Treat every model input, attachment and tool result as data disclosure to that endpoint. Check effective project policy before the first write. Use one writer per checkout or separate worktrees. Never synchronize running session databases.

## Network paths

~~~mermaid
flowchart LR
  subgraph Android
    Client[App] --> Local[Local 4096]
    Client --> Remote[Loopback 14096]
    Local --> Model[Loopback 28081]
    Remote --> SSH[Managed SSH client]
    Model --> SSH
  end
  SSH --> Direct[Trusted network]
  SSH --> Proxy[Optional Access proxy]
  Direct --> HostSSH[Host SSH]
  Proxy --> HostSSH
  HostSSH --> Server[Host loopback 4096]
  HostSSH --> Engine[Host model port]
~~~

Current: profile.example.json supplies the destination, user, public host pin, key filename, optional proxy and model. Keep the profile outside the public checkout. Use a real independently verified pin, never the placeholder. The two 4096 listeners are on different machines. A null model disables its forward while the current schema still expects a valid model_port. Omit the profile for local-only installation. The existing managed remote mode always includes the server forward. A model-only supervisor would be a separate feature.

Current: bridge.py pins ED25519, uses batch-mode SSH, checks managed process identity and binds IPv4 loopback. A transient failure backs off from 2 to 120 seconds. A stable minute resets the delay. Authentication failures need attention. Monitor macbridge status and check. Use macbridge login only for the configured optional identity provider. Phone process survival depends on Android background policy. An authenticated app connection must be tested separately.

## Data flow for a phone-owned request

~~~mermaid
sequenceDiagram
    participant App
    participant Phone as Phone server
    participant Model as Selected inference endpoint
    participant Files as Phone checkout
    App->>Phone: Select local project
    Phone->>Model: Permitted context
    Model-->>Phone: Proposed tool call
    Phone->>App: Ask if policy requires approval
    App-->>Phone: Decision
    opt Authorized action
      Phone->>Files: Run local tool
      Files-->>Phone: Result
      Phone->>Model: Permitted tool result
    end
    Phone-->>App: Response in local session
~~~

## Process dependencies and startup

~~~mermaid
flowchart TD
  Widget --> Launcher[Local launcher]
  Launcher --> Local[Phone server]
  Profile[Optional external profile] --> Manager[Bridge supervisor]
  Manager --> Tunnel[SSH forwards]
  Key[Local key and verified host identity] --> Tunnel
  Network[Direct route or Access] --> Tunnel
  Login[Host service context] --> Host[Host server]
  Login --> Budget[Optional resource checks]
  Budget --> Worker[Optional model worker]
  Host --> AppAuth[App authentication]
  Tunnel --> AppAuth
  Worker --> Catalog[Model discovery]
  Tunnel --> Catalog
~~~

~~~mermaid
sequenceDiagram
    participant O as Operator
    participant H as Host
    participant T as Phone
    O->>T: Start or verify local tools
    opt Remote profile
      O->>H: Inspect listener ownership and permissions
      H-->>O: Verify auth and optional model readiness
      O->>T: Check route and approved host pin
      T->>H: Establish forwards
      T->>H: Authenticate remote app separately
      H-->>T: Verify selected project and model
    end
~~~

Plan: keep optional inference and the operator's recovery route independent of server startup. A desktop login job and a system daemon have different lifetimes. Confirm the network after locking, changing networks and a supervised restart. Do not assume a closed notebook stays reachable.

## Replacing devices

~~~mermaid
flowchart TD
  Start[Verify independent identity recovery] --> Which{Lost device}
  Which -->|Phone| A[Stage phone and retain host]
  Which -->|Host| B[Prepare host and retain phone]
  Which -->|Both| C[Phone only first]
  C --> B
  B --> Local[Verify services locally]
  A --> Trust[Verify public identity out of band]
  Local --> Trust
  Trust --> Test[Check both modes on a spare route]
  Test --> Pass{Accepted}
  Pass -->|No| Keep[Keep old path and resolve drift]
  Pass -->|Yes| Switch[Approve cutover then retire old identity]
~~~

Follow [host recovery](HOST-RECOVERY.md), [phone recovery](RECOVERY.md) and [implementation plan](TOOLING-PLAN.md). Application architecture, testing and release practice belong to [REM-APP-CREATE](https://github.com/cip/rem-app-create). No host choice or paid inference is required to use that toolkit.
