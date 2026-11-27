# Headless operating baseline

## Preconditions and scope

Confirm administrator SSH from another device, wired network autoconnect without a GUI login, recovery console access and the existing boot target before applying. The playbook only sets the future systemd boot target, with explicit opt-in. It does not stop the current graphical session, reboot, change UEFI boot order, alter RTC, change credentials, or enable user lingering. Never copy EFI boot entry numbers between machines.

```bash
systemctl get-default
ansible-playbook playbooks/headless.yml --syntax-check
ansible-playbook playbooks/headless.yml --check --diff -K -e wt_apply_headless=true
```

After separate administrator approval, apply without check mode. Reboot manually only after confirming no active research workload. To restore the GUI on a future boot, use `sudo systemctl set-default graphical.target` if that was the original target; a local console remains a recovery option.

## Optional personal Google Drive mount

Research workloads must not depend on Drive availability. Keep personal mounts and OAuth credentials outside the wt-agent account and Git. The reference node uses a personal user service and user lingering, not a shared team service. Enabling lingering is an explicit per-user decision.

Reference configuration (manually verified on one existing node):
- rclone upstream v1.76.0 at /usr/local/bin/rclone; APT binary preserved at /usr/bin/rclone. Verify official release signatures/checksums before installing. Upstream binary requires separate update management.
- Existing gdrive: remote and ~/GoogleDrive mount path; configuration and credentials remain local.
- Existing user service rclone-gdrive.service, enabled; Type=simple, ExecStop=/usr/bin/fusermount3 -u %h/GoogleDrive, Restart=on-failure, TimeoutStopSec=60s.
- Existing limits drop-in: StartLimitIntervalSec=10min, StartLimitBurst=3, RestartSec=60s. Effective mount command uses --vfs-cache-mode writes --dir-cache-time 1h --poll-interval 5m --tpslimit 2 --tpslimit-burst 1 --retries 1 --low-level-retries 3 --contimeout 15s --timeout 1m --log-level ERROR.
- Additional user-service drop-in network-ready.conf:

```ini
[Service]
ExecStartPre=/usr/bin/timeout 120 /bin/sh -c 'until getent hosts www.googleapis.com >/dev/null 2>&1; do sleep 5; done'
TimeoutStartSec=180
```

This checks DNS only, not API readiness. Type=simple active does not prove a mount is ready. Finite start limits can leave a failed service requiring recovery after prolonged API/network outages. Diagnose logs before resetting failed state; do not repeatedly reconnect OAuth for rate limit errors. Prefer an individual OAuth client with appropriate scopes; never commit secrets, tokens or personal configuration. The reference custom client ID was not independently confirmed.

## Acceptance

After a manual reboot, check remotely without logging in locally:

```bash
uptime
systemctl get-default
systemctl --failed --no-pager
systemctl --user --failed --no-pager
systemctl --user is-active rclone-gdrive.service
findmnt -M "$HOME/GoogleDrive"
if mountpoint -q "$HOME/GoogleDrive"; then
  timeout 60 ls "$HOME/GoogleDrive" >/dev/null && echo "Drive access: PASS"
else
  echo "Drive mount: FAIL"
fi
```

Drive checks are optional for nodes without a personal Drive mount. Do not publish folder listings or personal data in logs.

Reference result (2026-11-28 KST): manual reboot into multi-user.target, remote SSH, active rclone service, FUSE mount and directory listing succeeded; zero failed system/user units at observation. Earlier boots hit DNS, 401 and API rate limits. One successful reboot does not establish continuous availability, file content read/write, token renewal, or backup restore. BIOS AC power recovery and cross-node validation remain open. This playbook has not yet been dry-run or applied on the reference node; manual host validation is separate.
