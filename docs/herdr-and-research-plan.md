# Herdr and research harness: reference-node preparation

Status as of 2026-11-28 KST: preparation and limited local checks only. No distributed agent runtime or research sandbox has been validated.

## Herdr decision and evidence

Herdr is the preferred terminal and session layer. The [official repository](https://github.com/herdrdev/herdr) describes persistent terminal sessions, agent recognition, CLI interaction, and SSH machine profiles. Its [session documentation](https://herdr.dev/tui/docs/) distinguishes client detach from server or machine restart: old processes do not survive restart; layout and supported agent sessions may be restored. These are upstream claims, not local verification.

The official stable manifest and GitHub release agreed on v0.9.5, Linux x86-64 SHA-256 `14d9e8bc8b4a9e0118d77c32266f76d461f09b40342eb23752960bd89f59929d`. The downloaded release passed that checksum, is statically linked, and `~/.local/bin/herdr --version` returned `herdr 0.9.5` under the ordinary administrator user. The [official installer](https://herdr.dev/install.sh) defaults to this user directory and verifies the stable manifest; the equivalent release asset was installed manually to avoid the installer's temporary-file deletion. Upstream license is Apache-2.0. Checksums from the vendor's release and manifest prove consistency, not independent authenticity.

A new Codex command process confirmed `HERDR_ENV=1` and identified its own managed pane with `herdr pane current --current`. In the existing workspace, a new sibling pane was created without changing focus, and Herdr started a named Codex agent there. The agent accepted a read-only local evidence-review task, entered a recognized blocked state when its sandbox could not initialize, and returned its review after the user approved access. This exercises local task delivery and result retrieval. Recovery, resource overhead, SSH disconnect/reattach and multi-node operation still require separate verification. No existing agent or session was stopped. The installed binary is the authority for CLI syntax.

For other team nodes, evaluate Herdr's existing saved SSH machine capability over the existing Tailnet only after the peer is ready and access is authorized. Machine profiles and actual connections are not configured. Profile forwarding does not automatically install or start a remote server. Avoid exposing new listeners or changing Tailscale ACLs.

A distributed job layer, if needed after the native features are tested, must separately establish durable job IDs, ownership and leases, idempotency, bounded retries, outcome/artifact references, authorization, and recovery after node loss. Session IDs and terminal delivery alone are not durable queue semantics. No such layer is implemented or claimed here; first test Herdr on one host with harmless work and measure overhead.

## Research harness direction

The research environment is separate from Herdr. A research run needs a written scope and expiry; pinned source and build inputs; local per-run directory; bounded CPU, memory and time; network isolation; reproducible inputs; logs and crash evidence; reproduction and human review. The first target should be a locally owned educational program. Do not expose personal credentials, host Docker sockets, or Tailscale access to research jobs. Host account separation is not a sandbox.

Candidate established fuzzers include [LLVM libFuzzer](https://llvm.org/docs/LibFuzzer.html) and [AFL++](https://github.com/AFLplusplus/AFLplusplus). Neither clang nor `afl-fuzz` was available on this node at the initial check; no fuzzer installation or vulnerability testing was performed. Compare actual installation, build, licensing, overhead, and reproducibility before selecting.

A basic `bwrap` network-namespace probe and unprivileged user-namespace probe failed with `Operation not permitted` on this host. This is not a full diagnosis of Ubuntu policy or rootless Docker. Do not treat bubblewrap as a verified network sandbox or weaken host policy to make it work. Rootless Docker and KVM need separate account-level validation before use for research.

[Microsoft's primary-source analysis](https://www.microsoft.com/en-us/security/blog/2026/11/25/what-defenders-need-to-know-artex-agentic-ai-framework-threat-actors-abuse/) identifies ARTEX as an agentic penetration-testing framework and describes real-world abuse. Its current upstream provenance, release and license were not independently established here; forks and container images have not been audited. ARTEX is not installed or selected. Its fit, provenance, security and permitted-scope controls must be verified before reconsideration.
