# Herdr agent handoff

This integrates the installed Herdr CLI rather than implementing a second session manager or queue. On the reference host the installed client and server both reported 0.9.5 and protocol 22. Its `agent start`, `get`, `prompt --wait`, and `read` commands support one agent's task and follow-up; `agent wait` reports lifecycle state, not completion of an identified job. `herdr api schema --json` exposes a protocol event schema and `herdr api snapshot` shows state, but this adapter does not subscribe to or retain events. No durable job ownership, result storage or exactly-once execution is provided. SQLite's separate local prototype is not required for this path and is not a deployed distributed coordinator.

From an actual Herdr pane (`HERDR_ENV=1`), after reading the installed `herdr --skill`, create an available sibling pane using Herdr's documented commands. Keep `--no-focus` and preserve existing user panes. Use its returned explicit pane ID to start a uniquely named agent, then deliver work:

```sh
integrations/herdr/agent.sh start AGENT_NAME codex EXPLICIT_PANE_ID
integrations/herdr/agent.sh status AGENT_NAME
integrations/herdr/agent.sh send AGENT_NAME 'A bounded task and expected result' 120000
integrations/herdr/agent.sh read AGENT_NAME
# After a timeout or disconnect, wait without resending:
integrations/herdr/agent.sh wait AGENT_NAME 120000
integrations/herdr/agent.sh send AGENT_NAME 'Follow-up task' 120000
```

The wrapper delegates agent startup to the installed CLI, which requires an available shell pane. It refuses outside-pane use and requires an explicit agent name or pane ID. It checks for idle/done and interactive readiness before submitting, waits using Herdr, and reads recent output after an idle/done result. Output may include earlier turns and is not a structured, authenticated or durable result; verify the result and save approved artifacts separately. The target is supplied by the operator; inspect its pane and foreground process before use. Retained agent identity and an idle indication do not guarantee the agent is in the foreground. Do not dispatch concurrently to the same target: state inspection and submission are not atomic. The `wait` operation observes an existing agent turn without sending input and then reads its output if it settles idle/done; a blocked state is reported without answering it. A wait on an already idle agent can return immediately, so it does not identify or prove completion of the earlier task. No prompts are retried automatically. A timeout, disconnect or stalled submission may mean the prompt already arrived: inspect the actual agent and effects before deciding whether to retry. `blocked` requires human inspection; never answer a permission dialog automatically. Treat `unknown`, usage-limit messages and unrecognized screens as requiring human review. Prompts on the command line and output can be visible to other local processes or terminal logs; do not pass credentials.

For a separately authorized saved Herdr machine, the same CLI supports `--machine SAVED_PROFILE` before the operation; it uses OpenSSH's existing credentials and Herdr's machine forwarding. Configure the profile only through the documented interactive setup with the remote owner; confirm the remote server and compatible versions. Discover targets on that machine and do not reuse local pane IDs. This wrapper's remote path has **not** been tested; the local machine list was empty and no peer was contacted. Never use raw SSH hostnames as saved profile selectors or automatically provision accounts or keys.

For a disconnected client, reconnect through Herdr and inspect the existing session and task before dispatching anything else. Herdr sessions survive client detach, but process or host restart is not equivalent; supported sessions may require manual resume. The installed `codex resume SESSION_ID` and `claude --resume SESSION_ID` expose native conversation resume; inspect ownership and any running instance first, and preserve writer locks. Do not assume a session survived or replay unverified work. Usage exhaustion requires the account owner to wait for reset or choose another authorized account under its terms; do not purchase usage or copy credentials. Claude is currently unauthenticated and was not tested.

## Local execution evidence

A new sibling pane was created without changing focus; Herdr started a new Codex agent there. The wrapper retrieved its idle status, delivered a no-tools prompt, observed `done`, and read the expected response. A second prompt in the same agent produced the expected follow-up response. The agent and pane remain present. These are real local CLI and Codex interactions; they do not validate remote delivery, disconnect recovery, session restart, usage limits, Claude, or resilience to concurrent dispatch. No external machine or target was contacted.

## Reference-node local session recovery

On 2026-11-29, a separate test-only Herdr session retained a shell PID and a variable across client detach and reattach. A test Codex agent also retained its completed response across local client detach and reattach. The agent was then exited normally with `/exit` and resumed through Herdr using the same Codex session ID; the previous response was visible and the resumed agent reproduced its marker. Existing user sessions, daemon and locks were not stopped. These observations do not prove the agent was working at the instant of detach, that forced agent termination or server restart recovers in-flight work, or that SSH disconnect and remote nodes work. The test session was retained for inspection.

## Machines review: installed 0.9.5

The installed client and server reported 0.9.5, protocol 22 and compatible endpoints. On 2026-11-29 the local `herdr machine` and `herdr agent` help confirmed `machine add`, `list`, `status`, `reconnect`, and `--machine <saved-label-or-id>` with agent `list`, `start`, `prompt`, `wait`, and `read`. The local machine list was empty. Help establishes command availability, not successful remote execution. Use the installed help and `herdr --skill` before use; [connecting machines](https://herdr.dev/tui/docs/connecting-machines/), [CLI reference](https://herdr.dev/tui/docs/cli-reference/), [agent automation](https://herdr.dev/tui/docs/agent-automation/) and [socket API](https://herdr.dev/tui/docs/socket-api/) describe the upstream interface. The socket documentation recommends CLI first; raw sockets are for requirements such as persistent event subscriptions.

Herdr Machines and OpenSSH are the intended transport and agent control path. Authenticate an explicitly authorized owner and host key first. Machine add may prepare or start software on the remote host and may require interactive approval; do not run it against an unapproved peer. Remote `agent start` requires an existing available remote shell pane. Discover remote identifiers afresh. A disconnect or prompt timeout is ambiguous; inspect state and task effects before retrying. Herdr lifecycle state is not a durable task receipt or proof that a side effect ran exactly once.

| Existing component | Decision and reasoning |
| --- | --- |
| `integrations/herdr/agent.sh` | Retain as an optional thin local CLI wrapper for its conservative pre-send checks and no-blind-retry behavior. Its start, status, send, wait and read are native Herdr calls, not a separate transport. Remote behavior remains untested; operators can use the native CLI directly. The check and send are not atomic. |
| Custom remote bridge | No separate bridge or remote-message implementation was identified in this repository's Herdr integration and orchestration paths. Do not add one for functionality supplied by Machines. |
| Resource-aware assignment and research artifacts | Not established by the inspected Herdr agent lifecycle commands. For the first authorized integration, an operator records each node's CPU, memory and free disk, assigns a bounded task manually, and stores approved task IDs and artifact references in the team's agreed private location. Do not represent this as an automatic scheduler or verified shared storage. |

The experimental local queue and usage-limit resumption are outside this release. Remote authentication, delivery, disconnection during work, duplicate-effect handling and multi-node recovery need a real authorized peer and remain unverified. Codex usage-limit auto-resume is outside the scope of this review.
