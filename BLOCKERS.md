# Blockers and approvals

- **BLOCKED: Herdr control from current session.** The official agent skill requires `HERDR_ENV=1` before control commands. Current Codex is outside Herdr. Start a separate authorized agent in a Herdr pane for control and keep existing sessions intact.
- **PARTIAL: privileged memtester.** The exact 16 GiB command is approved. The queued test is unprivileged because its supervisor can terminate it if resource thresholds are exceeded; the current sudo allowlist does not provide a verified way for that supervisor to terminate a root-owned test. The unprivileged memtester reduced its allocation and locked only 3962 MiB, so it did not perform the requested 16 GiB test. A safe bounded root test needs a separately reviewed stop/watchdog mechanism and corresponding authorization.
- **BLOCKED: full KVM guest validation.** Host validation and read-only listing passed, but no approved guest image or isolated guest/snapshot environment has been verified.
- **BLOCKED: Claude inference.** The account reports logged out. Personal authentication belongs to the account owner.
- **BLOCKED: end-to-end team node deployment.** Current role covers only account/storage; firewall, personal auth, remote connectivity, rootless Docker, Herdr and research harness provisioning are not complete. No clean Ubuntu VM test has been performed.
- **BLOCKED: privileged Ansible apply/check on reference host.** The authorized exact sudo commands do not grant Ansible arbitrary become execution; do not bypass this boundary. No playbook apply was performed.
- `sudo -n -l` shows a NOPASSWD bash rule for the service identity. This is broader than a single `id` invocation, though it does not grant root to `wt-agent`; review whether temporary access should be removed when validation is complete. Do not change sudoers autonomously.

- **PARTIAL: SMART self-test log.** The approved full SMART command reports healthy overall status and zero media errors but exits 4 because the NVMe self-test log command reports Invalid Field. The file-based I/O checks completed; device self-test-log support is not verified.
- **PARTIAL: filesystem warning.** During the RAM test the kernel logged an unclean FAT filesystem warning for a separate Windows-disk partition. Its cause was not established. No repair or disk modification was attempted.
