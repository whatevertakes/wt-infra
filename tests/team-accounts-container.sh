#!/usr/bin/env bash
# Disposable Ubuntu container: no host mounts, no host identity or sudoers changes.
set -euo pipefail
repo_dir=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
container="wt-team-validation-$RANDOM-$$"
cleanup() { docker rm -f "$container" >/dev/null 2>&1 || true; }
trap cleanup EXIT
docker run -d --name "$container" ubuntu:24.04 sleep 3600 >/dev/null
docker exec "$container" bash -ec 'export DEBIAN_FRONTEND=noninteractive; apt-get update -qq; apt-get install -y -qq sudo ansible-core >/tmp/install.log 2>&1'
docker cp "$repo_dir/playbooks/team-accounts.yml" "$container:/tmp/team-accounts.yml"
docker exec "$container" bash -ec '
  run_play() { ansible-playbook -i localhost, -c local /tmp/team-accounts.yml -e wt_apply_team=true -e wt_dedicated_node_consent=true -e wt_confirm_team_identities=true -e wt_agent_root=true "$@"; }
  if run_play >/tmp/missing-agent.log 2>&1; then echo "missing agent accepted"; exit 1; fi
  if getent passwd wt-cjw >/dev/null; then echo "account created before preflight"; exit 1; fi
  if ansible-playbook -i localhost, -c local /tmp/team-accounts.yml -e wt_apply_team=true -e wt_dedicated_node_consent=true >/tmp/missing-consent.log 2>&1; then echo "missing identity review accepted"; exit 1; fi
  useradd -m -s /bin/bash wt-cjw
  printf keep >/home/wt-cjw/preserve
  useradd --system --create-home --shell /usr/sbin/nologin wt-agent
  mkdir /home/wt-phs
  printf preserve >/home/wt-phs/existing
  if run_play >/tmp/collision.log 2>&1; then echo "existing home accepted"; exit 1; fi
  test "$(cat /home/wt-phs/existing)" = preserve
  rm -rf /home/wt-phs
  run_play --check --diff >/tmp/check.log
  if getent passwd wt-phs >/dev/null; then echo "check mode created a user"; exit 1; fi
  run_play >/tmp/first.log
  run_play >/tmp/repeat.log
  grep -E "changed=0.*failed=0" /tmp/repeat.log
  test "$(cat /home/wt-cjw/preserve)" = keep
  test "$(stat -c %a /home/wt-phs)" = 700
  test "$(stat -c %U:%G:%a /etc/sudoers.d/90-wt-team)" = root:root:440
  test "$(stat -c %U:%G:%a /etc/sudoers.d/91-wt-agent)" = root:root:440
  for user in wt-cjw wt-phs wt-khw wt-lje wt-agent; do
    test "$(sudo -n -u "$user" sudo -n /usr/bin/id -u)" = 0
  done
  if sudo -n -u wt-link-cjw sudo -n /usr/bin/id -u 2>/dev/null; then exit 1; fi
  printf "# retained marker\n" >>/etc/sudoers.d/90-wt-team
  printf "wt-cjw ALL=(ALL:ALL) !/usr/bin/id\n" >/etc/sudoers.d/99-conflict
  chmod 440 /etc/sudoers.d/99-conflict
  sha256sum /etc/sudoers.d/90-wt-team >/tmp/expected
  if run_play >/tmp/rollback.log 2>&1; then echo "expected policy verification failure"; exit 1; fi
  sha256sum -c /tmp/expected
  visudo -c >/dev/null
  echo "team accounts container tests passed"
'
