#!/usr/bin/env bash
# Thin wrapper around the installed Herdr agent CLI; no queue or automatic retry.
set -euo pipefail
if [[ ${HERDR_ENV:-} != 1 ]]; then
  printf '%s\n' 'HERDR_ENV=1 is required; start from a genuine Herdr pane.' >&2
  exit 2
fi
usage() {
  printf '%s\n' 'Usage: agent.sh [--machine SAVED_PROFILE] status TARGET' \
    '       agent.sh [--machine SAVED_PROFILE] read TARGET' \
    '       agent.sh [--machine SAVED_PROFILE] wait TARGET [TIMEOUT_MS]' \
    '       agent.sh [--machine SAVED_PROFILE] send TARGET PROMPT [TIMEOUT_MS]' \
    '       agent.sh [--machine SAVED_PROFILE] start NAME KIND PANE_ID' >&2
  exit 2
}
selector=()
if [[ ${1:-} == --machine ]]; then
  [[ $# -ge 2 && -n $2 ]] || usage
  selector=(--machine "$2")
  shift 2
fi
[[ $# -ge 2 ]] || usage
operation=$1 target=$2
shift 2
[[ -n $target && $target != -* ]] || usage
case "$operation" in
  start)
    [[ $# == 2 && $1 != -* && $2 != -* ]] || usage
    # Herdr verifies that this explicitly selected pane is an available shell.
    exec herdr "${selector[@]}" agent start "$target" --kind "$1" --pane "$2" ;;
  status)
    [[ $# == 0 ]] || usage
    exec herdr "${selector[@]}" agent get "$target" ;;
  read)
    [[ $# == 0 ]] || usage
    exec herdr "${selector[@]}" agent read "$target" --source recent-unwrapped --lines 120 ;;
  wait)
    [[ $# -le 1 ]] || usage
    timeout_ms=${1:-120000}
    [[ $timeout_ms =~ ^[0-9]+$ && ${#timeout_ms} -le 8 ]] || usage
    (( 10#$timeout_ms >= 1000 && 10#$timeout_ms <= 3600000 )) || usage
    # Reconcile an existing turn without submitting or retrying any prompt.
    result=$(herdr "${selector[@]}" agent wait "$target" --timeout "$timeout_ms") || {
      printf '%s\n' 'Wait failed. Inspect target state before taking further action.' >&2
      exit 1
    }
    printf '%s\n' "$result"
    result_status=$(python3 -c 'import json,sys; print(json.load(sys.stdin)["result"]["agent"].get("agent_status", "unknown"))' <<< "$result")
    if [[ $result_status != idle && $result_status != "done" ]]; then
      printf 'Agent settled in state %s; inspect it before proceeding.\n' "$result_status" >&2
      exit 3
    fi
    printf '%s\n' 'The settled state is not proof that a particular task completed.' >&2
    herdr "${selector[@]}" agent read "$target" --source recent-unwrapped --lines 120 ;;
  send)
    [[ $# -ge 1 && $# -le 2 && -n $1 ]] || usage
    prompt=$1 timeout_ms=${2:-120000}
    [[ $timeout_ms =~ ^[0-9]+$ && ${#timeout_ms} -le 8 ]] || usage
    (( 10#$timeout_ms >= 1000 && 10#$timeout_ms <= 3600000 )) || usage
    # A successful submission is not proof of completion. Herdr rejects blocked
    # prompts; its wait tracks the agent lifecycle, not a specific turn. Refuse
    # an already-working agent, so a previous turn cannot satisfy this wait.
    state=$(herdr "${selector[@]}" agent get "$target")
    python3 -c 'import json,sys
try:
 a=json.load(sys.stdin)["result"]["agent"]
 if a.get("agent_status") not in ("idle", "done") or a.get("interactive_ready") is not True:
  raise ValueError("target is not idle and interactively ready")
except (KeyError,TypeError,ValueError) as e:
 print("Refusing prompt:", e, file=sys.stderr); sys.exit(1)' <<< "$state"
    # Any error or timeout can happen after submission. Never retry blindly.
    result=$(herdr "${selector[@]}" agent prompt "$target" "$prompt" --wait --timeout "$timeout_ms") || {
      printf '%s\n' 'Prompt may have been delivered. Inspect status/read before retrying.' >&2
      exit 1
    }
    printf '%s\n' "$result"
    result_status=$(python3 -c 'import json,sys; print(json.load(sys.stdin)["result"]["agent"].get("agent_status", "unknown"))' <<< "$result")
    if [[ $result_status != idle && $result_status != "done" ]]; then
      printf 'Agent settled in state %s; inspect it before proceeding.\n' "$result_status" >&2
      exit 3
    fi
    herdr "${selector[@]}" agent read "$target" --source recent-unwrapped --lines 120 ;;
  *) usage ;;
esac
