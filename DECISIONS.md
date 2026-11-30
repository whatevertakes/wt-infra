# Decisions

- Local NVMe is the working storage; Drive is optional sharing/backup, not a workload dependency.
- Keep current CPU power policy and monitor full-load temperature; no fixed CPU/RAM allocation or firmware change.
- Prefer Herdr for sessions. A session manager is not yet a durable distributed queue; evaluate its native capabilities before building missing task ownership, leases and recovery.
- Separate the research harness from orchestration. Do not treat account separation, an untested rootless container, or a failed bubblewrap probe as complete isolation.
- Use existing OSS fuzzers after provenance, licensing and installation review. ARTEX was not installed or selected; its provenance and fit remain unresolved.
- Team bootstrap is intentionally incremental: preflight plus an opt-in storage role, with separate personal authentication and no disk partitioning, firewall or boot changes. It is not an end-to-end installer yet.
- Prefer Herdr's native agent and machine interfaces, each CLI's session resume, Tailscale/OpenSSH transport, and systemd lifecycle controls before adding an orchestration service. The existing local SQLite queue is experimental only and is not part of the operating path; revisit durable leases only if a demonstrated requirement cannot be met by native features. It neither authenticates workers nor fences external effects.
- 2026-12: Dedicated consenting team nodes may opt into separate passwordless full-root rules for the four named administrators and, separately, wt-agent. This replaces the earlier restrictive assumption for those nodes; it gives root-equivalent access to all host credentials and requires a separate verified boundary for untrusted work. Existing accounts and sudoers remain intact. AI CLI autonomy is not claimed until effective behavior is verified.
