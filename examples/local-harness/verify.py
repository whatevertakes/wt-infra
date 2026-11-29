#!/usr/bin/env python3
"""Verify retained smoke evidence offline; this does not verify isolation."""
import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

MAX_FILE = 1024 * 1024


def read_file(base: Path, name: str) -> bytes:
    path = base / name
    if path.is_symlink() or not path.is_file():
        raise ValueError(f"missing or non-regular evidence: {name}")
    if path.stat().st_size > MAX_FILE:
        raise ValueError(f"evidence too large: {name}")
    return path.read_bytes()


def verify(base: Path) -> dict:
    if base.is_symlink() or not base.is_dir():
        raise ValueError("evidence directory must exist and not be a symlink")
    content = read_file(base, "input.txt")
    result = read_file(base, "result.txt").decode("utf-8")
    match = re.fullmatch(r"([0-9a-f]{64})\s+\*?/work/input\.txt\s*", result)
    if not match or match.group(1) != hashlib.sha256(content).hexdigest():
        raise ValueError("result digest does not match input")
    image = read_file(base, "image-id.txt").decode("ascii").strip()
    if not re.fullmatch(r"sha256:[0-9a-f]{64}", image):
        raise ValueError("invalid image ID")
    busybox = read_file(base, "busybox-sha256.txt").decode("utf-8").strip()
    if not re.fullmatch(r"[0-9a-f]{64}\s+\*?.+", busybox):
        raise ValueError("invalid BusyBox digest record")
    state = read_file(base, "container-state.txt").decode("utf-8").strip()
    if state != "exit=0 network=none readonly=true":
        raise ValueError("recorded container state is not the expected smoke configuration")
    log = read_file(base, "container.log").decode("utf-8")
    if log.split() != ["lo"]:
        raise ValueError("recorded interfaces are not loopback only")
    return {"status": "evidence-consistent", "input_sha256": match.group(1),
            "image_id": image, "limitations": "recorded evidence only; no runtime or isolation proof"}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("evidence_directory", type=Path)
    args = parser.parse_args()
    try:
        print(json.dumps(verify(args.evidence_directory), sort_keys=True))
    except (ValueError, OSError, UnicodeError) as exc:
        print(f"Evidence verification failed: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
