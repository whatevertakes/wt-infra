import concurrent.futures
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from wt_queue import Queue, QueueError

class QueueTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = str(Path(self.tmp.name) / 'queue.db')
        self.q = Queue(self.path)

    def tearDown(self):
        self.q.db.close()
        self.tmp.cleanup()

    def test_recovery_fences_stale_worker_and_preserves_checkpoint(self):
        with patch('wt_queue.time.time', return_value=100):
            job = self.q.submit('harmless local task', 2)
            first = self.q.claim('node-a', 10)
            self.q.update(job, first['token'], 'checkpoint', 'checkpoint/1')
        self.q.db.close()
        self.q = Queue(self.path)
        with patch('wt_queue.time.time', return_value=111):
            second = self.q.claim('node-b', 10)
            self.assertEqual(second['id'], job)
            self.assertEqual(second['checkpoint'], 'checkpoint/1')
            with self.assertRaises(QueueError):
                self.q.update(job, first['token'], 'complete', 'stale')
            self.q.update(job, second['token'], 'complete', 'result/1')
        self.assertEqual(self.q.get(job)['state'], 'done')
        self.assertEqual(self.q.get(job)['result'], 'result/1')

    def test_retry_limit_and_failure(self):
        job = self.q.submit('retry', 2)
        first = self.q.claim('one', 60)
        self.q.update(job, first['token'], 'fail', 'first failure')
        second = self.q.claim('two', 60)
        self.q.update(job, second['token'], 'fail', 'second failure')
        self.assertEqual(self.q.get(job)['state'], 'failed')
        self.assertIsNone(self.q.claim('three', 60))

    def test_concurrent_claim_has_one_winner(self):
        job = self.q.submit('exclusive', 2)
        def claim(worker):
            q = Queue(self.path)
            try: return q.claim(worker, 60)
            finally: q.db.close()
        with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(claim, ['a', 'b']))
        winners = [r for r in results if r is not None]
        self.assertEqual(len(winners), 1)
        self.assertEqual(winners[0]['id'], job)

if __name__ == '__main__': unittest.main()
