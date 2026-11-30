#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "${BASH_SOURCE[0]}")"
mode=${1:-audit}
if [[ $# -gt 0 ]]; then shift; fi
case "$mode" in
  init) exec python3 tools/identity/wt_identity.py init "$@" ;;
  identity) exec python3 tools/identity/wt_identity.py show "$@" ;;
  identity-audit) exec python3 tools/identity/wt_identity.py audit "$@" ;;
esac
if command -v ansible-playbook >/dev/null 2>&1; then
  ansible="ansible-playbook"
elif [[ -x "$HOME/.local/bin/ansible-playbook" ]]; then
  ansible="$HOME/.local/bin/ansible-playbook"
else
  printf '%s\n' 'ansible-playbook not found. Install ansible-core 2.21 in a user environment; see docs/team-node.md.' >&2
  exit 1
fi
# Passwordless sudo should not prompt on every routine operation. Set
# WT_ASK_BECOME_PASS=1 when a remote or local target needs a password.
become_args=()
if [[ ${WT_ASK_BECOME_PASS:-auto} == 1 ]] || { [[ ${WT_ASK_BECOME_PASS:-auto} == auto ]] && ! sudo -n true 2>/dev/null; }; then
  become_args=(--ask-become-pass)
fi
case "$mode" in
  audit) exec "$ansible" playbooks/node-preflight.yml "$@" ;;
  check) exec "$ansible" playbooks/node-storage.yml --check --diff "${become_args[@]}" -e wt_apply_storage=true "$@" ;;
  apply) exec "$ansible" playbooks/node-storage.yml "${become_args[@]}" -e wt_apply_storage=true "$@" ;;
  verify) exec "$ansible" playbooks/node-verify.yml "$@" ;;
  baseline-check) exec "$ansible" playbooks/configure.yml --check --diff "${become_args[@]}" -e wt_apply_base=true "$@" ;;
  baseline-apply) exec "$ansible" playbooks/configure.yml "${become_args[@]}" -e wt_apply_base=true "$@" ;;
  packages-audit) exec "$ansible" playbooks/node-packages.yml -e wt_apply_packages=true --skip-tags wt_packages_install "$@" ;;
  packages-check) exec "$ansible" playbooks/node-packages.yml --check --diff "${become_args[@]}" -e wt_apply_packages=true "$@" ;;
  packages-apply) exec "$ansible" playbooks/node-packages.yml "${become_args[@]}" -e wt_apply_packages=true "$@" ;;
  research-audit) exec "$ansible" playbooks/research-packages.yml -e wt_apply_research_packages=true --skip-tags wt_research_install "$@" ;;
  research-check) exec "$ansible" playbooks/research-packages.yml --check --diff "${become_args[@]}" -e wt_apply_research_packages=true "$@" ;;
  research-apply) exec "$ansible" playbooks/research-packages.yml "${become_args[@]}" -e wt_apply_research_packages=true "$@" ;;
  tailscale-audit) exec "$ansible" playbooks/tailscale-package.yml -e wt_apply_tailscale_package=true --skip-tags wt_tailscale_install "$@" ;;
  tailscale-check) exec "$ansible" playbooks/tailscale-package.yml --check --diff "${become_args[@]}" -e wt_apply_tailscale_package=true "$@" ;;
  tailscale-apply) exec "$ansible" playbooks/tailscale-package.yml "${become_args[@]}" -e wt_apply_tailscale_package=true "$@" ;;
  monitoring-check) exec "$ansible" playbooks/monitoring.yml --check --diff "${become_args[@]}" -e wt_apply_monitoring=true "$@" ;;
  monitoring-apply) exec "$ansible" playbooks/monitoring.yml "${become_args[@]}" -e wt_apply_monitoring=true "$@" ;;
  headless-check) exec "$ansible" playbooks/headless.yml --check --diff "${become_args[@]}" -e wt_apply_headless=true "$@" ;;
  headless-apply) exec "$ansible" playbooks/headless.yml "${become_args[@]}" -e wt_apply_headless=true "$@" ;;
  kvm-check) exec "$ansible" playbooks/kvm-access.yml --check --diff "${become_args[@]}" -e wt_apply_kvm_access=true "$@" ;;
  kvm-apply) exec "$ansible" playbooks/kvm-access.yml "${become_args[@]}" -e wt_apply_kvm_access=true "$@" ;;
  team-check) exec "$ansible" playbooks/team-accounts.yml --check --diff "${become_args[@]}" -e wt_apply_team=true "$@" ;;
  team-apply) exec "$ansible" playbooks/team-accounts.yml "${become_args[@]}" -e wt_apply_team=true "$@" ;;
  ai-audit) exec "$ansible" playbooks/ai-profile.yml -e wt_ai_profile_action=audit "$@" ;;
  ai-check) exec "$ansible" playbooks/ai-profile.yml -e wt_ai_profile_action=check "$@" ;;
  ai-apply) exec "$ansible" playbooks/ai-profile.yml -e wt_ai_profile_action=apply "$@" ;;
  ai-restore) exec "$ansible" playbooks/ai-profile.yml -e wt_ai_profile_action=restore "$@" ;;
  herdr-check) exec "$ansible" playbooks/herdr-user.yml --check --diff -e wt_apply_herdr=true "$@" ;;
  herdr-apply) exec "$ansible" playbooks/herdr-user.yml -e wt_apply_herdr=true "$@" ;;
  *) printf 'Usage: %s [init|identity|identity-audit|audit|check|apply|verify|baseline-check|baseline-apply|packages-audit|packages-check|packages-apply|research-audit|research-check|research-apply|tailscale-audit|tailscale-check|tailscale-apply|monitoring-check|monitoring-apply|headless-check|headless-apply|kvm-check|kvm-apply|team-check|team-apply|ai-audit|ai-check|ai-apply|ai-restore|herdr-check|herdr-apply] [ansible options...]\n' "$0" >&2; exit 2 ;;
esac
