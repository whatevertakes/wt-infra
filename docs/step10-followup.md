# STEP 10: observation review and deferred checks

The observer is read-only apart from its local evidence files and must not be restarted to obtain a result. After its own completion marker appears, run:

```sh
python3 tools/review_stability.py ~/wt-validation/stability/observe-20261128-010614
```

The JSON is a diagnostic summary, not a PASS. Inspect `completed.txt`, the final sample timestamp, sampling gaps, uptime, service failures and `kernel-warnings.txt` (which can contain sensitive host details). An observer marker establishes that its 24-hour timer ended, not that service uptime, remote access, storage or fault handling passed. A report updater can lag or retain stale historical notes; compare the underlying evidence. Keep local logs private. No automatic new tests are scheduled by this procedure.

## KVM accelerated guest — after observation

Use only a new disposable, network-disabled guest, a verified Ubuntu image and a uniquely named overlay; never modify an existing guest or base image. First establish that the invoking account has authorized `/dev/kvm` access, and use the approved read-only host diagnostic where applicable. If access is missing, record BLOCKED; do not bypass it or change groups. Start QEMU explicitly with `-accel kvm` and no fallback, `-nic none`, bounded memory/CPU, a runtime limit and host resource monitoring. Verify from QEMU's live configuration or QMP that acceleration actually is KVM, collect sanitized guest/host evidence, and apply only the scoped storage/baseline procedures from `validation-vm.md`. Check repeated apply and retain the original overlay. TCG results cannot establish KVM success. This procedure has not yet been executed.

## SSH from an authorized peer — after observation

On an already authorized second node, independently verify the peer and target identity and host key using the team's existing trusted channel. With the target owner's permission, run a bounded, noninteractive read-only SSH command such as `ssh -o BatchMode=yes -o ConnectTimeout=10 <verified-peer> true` and record time, exit status and sanitized failure category. Do not alter keys, authentication, ACLs or known-host records automatically, and do not publish hostnames or keys. A local loopback attempt does not establish a peer-to-node round trip. Test both directions only where separately authorized. No remote peer test has yet been performed.

## Drive independence — after observation

Do not stop, unmount, or disconnect the existing Drive service for a test. Use a separate disposable test environment and an explicitly fake Drive path or isolated test-only mount. Record a local work directory and a benign local task's input hash and output hash before, during, and after the simulated sharing-path absence. Verify it completes without network/share access and preserves its local artifacts; separately record any expected sharing failure. This tests the chosen workload's dependency, not a real Drive outage or every service. Actual outage/fault injection requires explicit scope and authorization, an isolation and recovery plan, and does not inherit permission from this procedure. No fault-injection result is claimed.

## Executable checks prepared for after observation

These commands have only been checked for argument parsing and refusal before the completion marker; the real checks have not been run. Inspect the completed observation and kernel warnings first. `--observation-reviewed` explicitly records the operator's judgment; the scripts' marker check is not an overall PASS and does not replace review.

```sh
OBS="$HOME/wt-validation/stability/observe-20261128-010614"
python3 tools/step10/check_kvm.py --observation "$OBS" --observation-reviewed
python3 tools/step10/check_ssh.py --observation "$OBS" --observation-reviewed --authorized-peer --known-hosts /path/to/verified_known_hosts user@authorized-peer
python3 tools/step10/check_drive_independence.py --observation "$OBS" --observation-reviewed --evidence-parent /path/to/local/evidence
```

The KVM command runs a paused, no-disk, no-network QEMU machine with one CPU and 256 MiB, checks QMP `query-kvm`, and terminates only the process it started, with a bounded startup and shutdown. `KVM_INITIALIZED` establishes acceleration was enabled for that instance only; there is no guest OS boot, provisioning, or recovery test. Missing `/dev/kvm` access is BLOCKED; no privilege or group change is attempted. QEMU must be installed and current-user execution permitted.

The SSH command uses the supplied independently verified known-hosts file, strict host-key checking, no SSH configuration file, noninteractive authentication, a bounded connection and `true`. It does not enroll a host, update known hosts, change credentials or connect without an explicit peer and authorization flag. Exit 0 means a single command succeeded; connection or authentication failure is a failed probe, not proof of a network-wide fault. Run from an authorized peer, never infer remote reachability from the same node.

The Drive command writes a fixed input and before/during/after SHA-256 results to a newly created private directory below the specified existing local evidence parent, while a fake sharing path is absent. It contacts no share and never changes the real Drive mount. A matching hash establishes only this fixed local workload completes with the fake path absent; there is no real outage or independent network-isolation test. Evidence is retained; review it before any later cleanup.

If a QEMU check stalls, the script terminates its own process and then kills that same process after five seconds; it never touches other guests. SSH failure and the local hash mismatch exit nonzero without altering remote configuration or Drive. These checks do not automatically retry or run a larger provisioning test.
