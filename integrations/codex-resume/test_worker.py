import importlib.util
import fcntl
import subprocess
import sys
import json
import tempfile
import unittest
from pathlib import Path

spec = importlib.util.spec_from_file_location('worker', Path(__file__).with_name('worker.py'))
worker = importlib.util.module_from_spec(spec)
spec.loader.exec_module(worker)


class LimitTests(unittest.TestCase):
    def setUp(self):
        self.err = {'error': {'codex_error_info': 'usage_limit_exceeded'}, 'completed_at': 800}
        self.rates = {'primary': {'window_minutes': 300, 'used_percent': 100, 'resets_at': 1000},
                      'secondary': {'window_minutes': 10080, 'used_percent': 10, 'resets_at': 9000}}
        self.snapshot = {'ordinaryUsageAllowed': True, 'rateLimits': {'limitId': 'codex', 'spendControlReached': False,
            'primary': {'windowDurationMins': 300, 'usedPercent': 0, 'resetsAt': 2800},
            'secondary': {'windowDurationMins': 10080, 'usedPercent': 10, 'resetsAt': 9000}}}

    def test_waits_for_all_exhausted_windows(self):
        self.rates['secondary']['used_percent'] = 100
        self.assertEqual(worker.failure_reset(self.err, self.rates, 900), 9000)
        self.snapshot['rateLimitsByLimitId'] = {'codex': self.snapshot['rateLimits']}
        self.assertFalse(worker.quota_ready(self.snapshot, 999, 1000))
        self.assertTrue(worker.quota_ready(self.snapshot, 1001, 1000))
        self.snapshot['rateLimits']['secondary']['usedPercent'] = 100
        self.assertFalse(worker.quota_ready(self.snapshot, 1001, 1000))

    def test_rejects_other_and_unverifiable_failure(self):
        with self.assertRaises(ValueError): worker.failure_reset({'error': {'codex_error_info': 'server_error'}}, self.rates, 900)
        self.rates['primary']['resets_at'] = 799
        with self.assertRaises(ValueError): worker.failure_reset(self.err, self.rates, 900)
        self.rates['primary']['resets_at'] = 1000
        self.rates['primary']['used_percent'] = 99
        with self.assertRaises(ValueError): worker.failure_reset(self.err, self.rates, 900)
        self.assertFalse(worker.quota_ready({'ordinaryUsageAllowed': True}, 1001, 1000))

    def test_latest_turn_receipt_and_later_user_input(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'session.jsonl'
            def line(kind, payload): return json.dumps({'type': kind, 'timestamp': '2026-11-29T00:00:00Z', 'payload': payload}) + '\n'
            original = worker.session_path
            worker.session_path = lambda _: path
            try:
                path.write_text(line('event_msg', {'type':'task_started','turn_id':'t'}) +
                    line('response_item', {'type':'message','role':'user','content':[{'type':'input_text','text':'explicit task'}]}) +
                    line('event_msg', {'type':'task_complete','turn_id':'t','error':None}))
                turn, terminal, _, texts = worker.latest_result('fixture')
                self.assertEqual(turn, 't'); self.assertEqual(texts, ['explicit task'])
                with path.open('a') as f: f.write(line('response_item', {'type':'message','role':'user','content':[{'type':'input_text','text':'new task'}]}))
                with self.assertRaisesRegex(ValueError, 'user input'): worker.latest_result('fixture')
            finally:
                worker.session_path = original


    def test_exact_receipt_rejects_missing_or_duplicate_attempt(self):
        marker = 'WT_ATTEMPT_123'
        sent = 'original task\n\nExecution marker (metadata only): ' + marker + '\n'
        worker.confirm_receipt([sent], sent, marker)
        for texts in ([], [sent, sent], [sent, 'other ' + marker], ['original task']):
            with self.assertRaises(ValueError):
                worker.confirm_receipt(texts, sent, marker)

    def test_inflight_restart_stops_for_manual_review(self):
        with tempfile.TemporaryDirectory() as tmp:
            job = Path(tmp) / 'job'; job.mkdir(mode=0o700)
            (job / 'state.json').write_text(json.dumps({'phase': 'dispatching'}))
            result = subprocess.run([sys.executable, str(Path(worker.__file__)), str(job)], capture_output=True, text=True)
            self.assertEqual(result.returncode, 1)
            self.assertEqual(json.loads((job/'state.json').read_text())['phase'], 'manual')
            self.assertFalse(any(job.glob('attempt-*.jsonl')))

    def test_concurrent_worker_is_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            job = Path(tmp) / 'job'; job.mkdir(mode=0o700)
            (job / 'state.json').write_text(json.dumps({'phase':'completed','attempts':1,'thread':None}))
            with (job/'lock').open('w') as lock:
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
                result = subprocess.run([sys.executable, str(Path(worker.__file__)), str(job)], capture_output=True, text=True)
            self.assertEqual(result.returncode, 1)
            self.assertIn('already owned', result.stderr)


if __name__ == '__main__': unittest.main()
