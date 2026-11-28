#!/usr/bin/env python3
"""Summarize an existing observation without changing it or declaring node PASS."""
import argparse
import csv
import datetime as dt
import json
from pathlib import Path


def review(directory: Path):
    start = dt.datetime.fromisoformat((directory / 'start.txt').read_text().strip())
    if start.utcoffset() is None:
        raise ValueError('start timestamp lacks timezone')
    with (directory / 'samples.csv').open(newline='') as f:
        rows = list(csv.DictReader(f))
    required = {'timestamp', 'uptime_s', 'tailscaled', 'docker', 'networkmanager', 'rclone_user', 'drive_mounted'}
    if not rows or not required.issubset(rows[0]):
        raise ValueError('missing samples or required columns')
    if any(None in row or any(row.get(key) is None or not row[key].strip() for key in required) for row in rows):
        raise ValueError('incomplete sample row; retry after the observer finishes writing')
    times = [dt.datetime.fromisoformat(row['timestamp']) for row in rows]
    if any(t.utcoffset() is None for t in times):
        raise ValueError('sample timestamp lacks timezone')
    intervals = [(b-a).total_seconds() for a, b in zip(times, times[1:])]
    uptimes = [float(row['uptime_s']) for row in rows]
    complete_file = directory / 'completed.txt'
    completion = {}
    if complete_file.exists():
        for line in complete_file.read_text().splitlines():
            if '=' in line:
                k, v = line.split('=', 1)
                completion[k] = v
    try:
        end = dt.datetime.fromisoformat(completion['end'])
        duration = float(completion['monotonic_duration_seconds'])
        complete = (end.utcoffset() is not None and duration >= 86400 and
                    (end-start).total_seconds() >= 86400 and
                    dt.datetime.fromisoformat(completion['start']) == start)
    except (KeyError, ValueError, TypeError):
        complete = False
    return {
        'completion_marker_valid': complete,
        'samples': len(rows), 'start': start.isoformat(), 'last_sample': times[-1].isoformat(),
        'last_sample_elapsed_seconds': (times[-1]-start).total_seconds(),
        'first_sample_delay_seconds': (times[0]-start).total_seconds(),
        'max_interval_seconds': max(intervals, default=None),
        'intervals_over_120_seconds': sum(x > 120 for x in intervals),
        'nonpositive_intervals': sum(x <= 0 for x in intervals),
        'uptime_decreases': sum(b < a for a, b in zip(uptimes, uptimes[1:])),
        'service_nonactive_samples': {key: sum(r[key] != 'active' for r in rows) for key in ('tailscaled', 'docker', 'networkmanager', 'rclone_user')},
        'drive_not_mounted_samples': sum(r['drive_mounted'] != 'True' for r in rows),
        'kernel_warnings_file_present': (directory / 'kernel-warnings.txt').is_file(),
        'interpretation': 'Evidence summary only; review warnings, failures, coverage and external tests. Not a PASS.'
    }


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('observation_dir', type=Path)
    args = p.parse_args()
    try:
        print(json.dumps(review(args.observation_dir), indent=2))
    except (OSError, ValueError, csv.Error) as exc:
        p.exit(2, f'Cannot review observation: {exc}\n')


if __name__ == '__main__':
    main()
