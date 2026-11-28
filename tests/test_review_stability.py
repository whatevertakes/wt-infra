import csv
import importlib.util
import tempfile
import unittest
from pathlib import Path

spec = importlib.util.spec_from_file_location('review_stability', Path(__file__).resolve().parents[1] / 'tools/review_stability.py')
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class ReviewTest(unittest.TestCase):
    def test_completion_and_gaps(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)
            (path / 'start.txt').write_text('2026-11-28T01:06:14+09:00\n')
            keys = ['timestamp', 'uptime_s', 'tailscaled', 'docker', 'networkmanager', 'rclone_user', 'drive_mounted']
            with (path / 'samples.csv').open('w', newline='') as f:
                writer = csv.writer(f)
                writer.writerow(keys)
                writer.writerow(['2026-11-28T01:06:15+09:00', 100, 'active', 'active', 'active', 'active', 'True'])
                writer.writerow(['2026-11-28T01:09:15+09:00', 50, 'failed', 'active', 'active', 'active', 'False'])
            result = module.review(path)
            self.assertFalse(result['completion_marker_valid'])
            self.assertEqual(result['intervals_over_120_seconds'], 1)
            self.assertEqual(result['uptime_decreases'], 1)
            self.assertEqual(result['service_nonactive_samples']['tailscaled'], 1)
            self.assertEqual(result['drive_not_mounted_samples'], 1)
            (path / 'completed.txt').write_text('start=2026-11-28T01:06:14+09:00\nend=2026-11-29T01:06:14+09:00\nmonotonic_duration_seconds=86400\n')
            self.assertTrue(module.review(path)['completion_marker_valid'])


    def test_incomplete_sample_is_reported(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)
            (path / 'start.txt').write_text('2026-11-28T01:06:14+09:00\n')
            (path / 'samples.csv').write_text('timestamp,uptime_s,tailscaled,docker,networkmanager,rclone_user,drive_mounted\n2026-11-28T01:06:15+09:00,\n')
            with self.assertRaisesRegex(ValueError, 'incomplete sample'):
                module.review(path)


if __name__ == '__main__':
    unittest.main()
