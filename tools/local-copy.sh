#!/usr/bin/env bash
# Explicit local, non-destructive snapshot/restore via rsync. No automatic cleanup.
set -euo pipefail
umask 077
if [[ $# -ne 3 || ( $1 != backup && $1 != restore ) ]]; then
  printf 'Usage: %s backup|restore SOURCE_DIRECTORY NEW_DESTINATION\n' "$0" >&2
  exit 2
fi
mode=$1 source_path=$2 destination=$3
command -v rsync >/dev/null || { printf 'rsync is required\n' >&2; exit 1; }
[[ -d $source_path && ! -L $source_path ]] || { printf 'Source must be an existing non-symlink directory\n' >&2; exit 1; }
[[ ! -e $destination && ! -L $destination ]] || { printf 'Destination already exists; refusing overwrite\n' >&2; exit 1; }
source_dir=$(realpath -e -- "$source_path")
[[ $source_dir != / ]] || { printf 'Refusing filesystem root as source\n' >&2; exit 1; }
destination_parent=$(realpath -e -- "$(dirname -- "$destination")")
destination_name=$(basename -- "$destination")
[[ -d $destination_parent && $destination_name != . && $destination_name != .. && $destination_name != / ]] || { printf 'Invalid destination\n' >&2; exit 1; }
destination_path="$destination_parent/$destination_name"
if [[ $destination_parent == "$source_dir" || $destination_parent == "$source_dir/"* || $source_dir == "$destination_path" || $source_dir == "$destination_path/"* ]]; then
  printf 'Source and destination must not overlap\n' >&2
  exit 1
fi
# Do not silently include separate filesystems such as Drive or FUSE mounts.
python3 - "$source_dir" <<'PYCODE'
import os, re, sys
source = sys.argv[1]
with open('/proc/self/mountinfo', encoding='utf-8') as f:
    for line in f:
        mount = re.sub(r'\\([0-7]{3})', lambda m: chr(int(m.group(1), 8)), line.split()[4])
        if mount.startswith(source.rstrip('/') + '/'):
            raise SystemExit('Source contains a nested mount; select a different source or review it manually.')
PYCODE
# mkdir fails atomically if another process created the destination.
mkdir -m 700 -- "$destination_path"
if ! rsync -a --one-file-system --no-perms -- "$source_dir/" "$destination_path/"; then
  printf 'Copy failed; partial evidence retained at %s\n' "$destination_path" >&2
  exit 1
fi
printf '%s copy completed: %s\n' "$mode" "$destination_path"
printf '%s\n' 'Verify the copy independently; application-consistent snapshots and off-host backups are not provided.'
