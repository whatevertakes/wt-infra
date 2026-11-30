#!/usr/bin/env bash
# Offline local smoke test, not a boundary for hostile research targets.
set -euo pipefail
umask 077
if [[ $# != 1 || ! -d "$1" || ! -w "$1" ]]; then
  printf 'Usage: %s WRITABLE_EXISTING_PROJECT_DIRECTORY\n' "$0" >&2
  exit 2
fi
base=$(cd -- "$1" && pwd -P)
busybox=$(command -v busybox || true)
if [[ -z "$busybox" || ! -f "$busybox" ]]; then
  printf '%s\n' 'A statically linked BusyBox executable is required.' >&2
  exit 1
fi
if ldd "$busybox" 2>&1 | grep -qvE 'not a dynamic executable|statically linked'; then
  printf '%s\n' 'BusyBox must be statically linked.' >&2
  exit 1
fi
DOCKER_HOST="unix:///run/user/$(id -u)/docker.sock"
export DOCKER_HOST
if ! docker info --format '{{json .SecurityOptions}}' | grep -q '"name=rootless"'; then
  printf '%s\n' 'A local rootless Docker daemon is required.' >&2
  exit 1
fi
image=$(docker image inspect hello-world:latest --format '{{.Id}}')
run_id="wt-smoke-$(date -u +%Y%m%dT%H%M%S)-$$"
run_dir="$base/$run_id"
mkdir -- "$run_dir"
printf 'local-only educational input\n' > "$run_dir/input.txt"
printf '%s\n' "$image" > "$run_dir/image-id.txt"
sha256sum "$busybox" > "$run_dir/busybox-sha256.txt"
if ! timeout --foreground 60s docker run --pull never --name "$run_id" --network none --read-only \
  --cap-drop ALL --security-opt no-new-privileges --cpus 0.25 --memory 64m \
  --pids-limit 16 --mount "type=bind,src=$busybox,dst=/bin/busybox,readonly" \
  --mount "type=bind,src=$run_dir,dst=/work" --entrypoint /bin/busybox "$image" \
  sh -c 'set -eu; sha256sum /work/input.txt > /work/result.txt; ls /sys/class/net' \
  > "$run_dir/container.log" 2>&1; then
  docker stop -t 3 "$run_id" >> "$run_dir/container.log" 2>&1 || true
  printf '%s\n' "Container failed or exceeded 60 seconds; evidence retained: $run_dir" >&2
  exit 1
fi
actual=$(awk '{print $1}' "$run_dir/result.txt")
expected=$(sha256sum "$run_dir/input.txt" | awk '{print $1}')
[[ "$actual" == "$expected" ]] || { printf '%s\n' 'Digest mismatch' >&2; exit 1; }
docker inspect "$run_id" --format 'exit={{.State.ExitCode}} network={{.HostConfig.NetworkMode}} readonly={{.HostConfig.ReadonlyRootfs}}' > "$run_dir/container-state.txt"
printf 'Verified local digest; retained evidence: %s\n' "$run_dir"
