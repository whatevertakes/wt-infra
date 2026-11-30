#!/usr/bin/env bash
# Fixed benign program only. This is not a hostile-code containment boundary.
set -euo pipefail
umask 077
if [[ $# != 4 || $1 != sha256:* || $4 != --observation-reviewed ]]; then
  printf 'Usage: %s IMAGE_ID EXISTING_EVIDENCE_DIR OBSERVATION_DIR --observation-reviewed\n' "$0" >&2
  exit 2
fi
image=$1
[[ $image =~ ^sha256:[a-f0-9]{64}$ ]] || { printf '%s\n' 'Use an exact local image ID.' >&2; exit 2; }
[[ -d $2 && -w $2 ]] || { printf '%s\n' 'Evidence directory must already exist and be writable.' >&2; exit 2; }
base=$(cd -- "$2" && pwd -P)
[[ $base != *,* && $base != *$'\n'* ]] || { printf '%s\n' 'Evidence path cannot contain commas or newlines.' >&2; exit 2; }
script_dir=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)
# Reuse the observation gate; the flag is an operator attestation, not an overall PASS.
python3 - "$script_dir/../../tools/step10" "$3" <<'PY'
import sys
from pathlib import Path
sys.path.insert(0, sys.argv[1])
from common import require_completed_observation
try:
    require_completed_observation(Path(sys.argv[2]), True)
except (OSError, ValueError) as exc:
    raise SystemExit(str(exc))
PY
# Bound daemon calls as well as container execution. A create timeout can leave
# a stopped container whose ID was not returned; inspect the daemon before retry.
docker_cmd() { timeout --foreground --kill-after=5s 15s docker "$@"; }
unset DOCKER_CONTEXT
DOCKER_HOST="unix:///run/user/$(id -u)/docker.sock"
export DOCKER_HOST
if ! docker_cmd info --format '{{json .SecurityOptions}}' | grep -q '"name=rootless"'; then
  printf '%s\n' 'A local rootless Docker daemon is required.' >&2
  exit 1
fi
actual_image=$(docker_cmd image inspect "$image" --format '{{.Id}}')
[[ $actual_image == "$image" ]] || { printf '%s\n' 'Image ID did not match.' >&2; exit 1; }
# An image VOLUME would cause Docker to create writable anonymous storage.
docker_cmd image inspect "$image" --format '{{json .Config}}' | python3 -c '
import json, sys
try:
    config = json.load(sys.stdin)
    if not isinstance(config, dict):
        raise ValueError("invalid image config")
    volumes = config.get("Volumes")
    if volumes is not None and volumes != {}:
        raise ValueError("image declares volumes")
except (ValueError, TypeError) as exc:
    raise SystemExit("Refusing image: " + str(exc))
'
run_dir=$(mktemp -d "$base/wt-build-smoke-XXXXXXXX")
cp -- "$script_dir/local-target.c" "$run_dir/local-target.c"
chmod 0644 "$run_dir/local-target.c"
printf '%s\n' "$image" > "$run_dir/image-id.txt"
sha256sum "$run_dir/local-target.c" > "$run_dir/source-sha256.txt"
# Only the exact input file is mounted. /work and /tmp have bounded tmpfs sizes.
container_id=$(docker_cmd create --pull never --network none --read-only --cap-drop ALL \
  --security-opt no-new-privileges --user 65534:65534 --cpus 0.25 \
  --memory 256m --memory-swap 256m --pids-limit 64 --shm-size 16m --log-driver none \
  --tmpfs /work:rw,exec,nosuid,nodev,size=32m,mode=1777 \
  --tmpfs /tmp:rw,nosuid,nodev,noexec,size=16m,mode=1777 \
  --mount "type=bind,src=$run_dir/local-target.c,dst=/input/target.c,readonly" \
  --workdir /work --entrypoint /bin/sh "$image" -c \
  'set -eu; cc --version >&2; cc -std=c11 -O1 -g -Wall -Wextra -Werror -fsanitize=undefined /input/target.c -o /work/target; /work/target')
[[ $container_id =~ ^[a-f0-9]{64}$ ]] || { printf '%s\n' 'Invalid container ID returned.' >&2; exit 1; }
printf '%s\n' "$container_id" > "$run_dir/container-id.txt"
# Refuse to start if Docker added any bind or volume beyond the approved input.
# Keep an unexpected stopped container and its storage for operator inspection.
docker_cmd inspect "$container_id" --format '{{json .Mounts}}' | python3 -c '
import json, os, sys
try:
    mounts = json.load(sys.stdin)
    if not isinstance(mounts, list) or len(mounts) != 1:
        raise ValueError("expected exactly one input bind mount")
    mount = mounts[0]
    if (mount.get("Type") != "bind" or mount.get("Destination") != "/input/target.c"
            or mount.get("RW") is not False
            or os.path.realpath(mount.get("Source", "")) != os.path.realpath(sys.argv[1])):
        raise ValueError("input bind mount differs from the approved read-only source")
except (ValueError, TypeError, AttributeError) as exc:
    raise SystemExit("Refusing container start: " + str(exc))
' "$run_dir/local-target.c"
# Bound client-created regular files too; Docker's own persistent logs are disabled.
ulimit -f 4096
if ! timeout --foreground --kill-after=5s 60s docker start -a "$container_id" > "$run_dir/output.txt" 2> "$run_dir/build.log"; then
  timeout --foreground --kill-after=5s 10s docker stop -t 3 "$container_id" >> "$run_dir/build.log" 2>&1 || true
  printf 'Build/run failed or timed out; evidence retained: %s\n' "$run_dir" >&2
  exit 1
fi
printf 'WT_LOCAL_OK\n' | cmp -s - "$run_dir/output.txt" || { printf '%s\n' 'Unexpected output.' >&2; exit 1; }
docker_cmd inspect "$container_id" --format 'exit={{.State.ExitCode}} oom={{.State.OOMKilled}} network={{.HostConfig.NetworkMode}} readonly={{.HostConfig.ReadonlyRootfs}}' > "$run_dir/container-state.txt"
[[ $(cat "$run_dir/container-state.txt") == 'exit=0 oom=false network=none readonly=true' ]] || { printf '%s\n' 'Unexpected container exit or configuration.' >&2; exit 1; }
printf 'Fixed local build smoke completed; evidence retained: %s\n' "$run_dir"
