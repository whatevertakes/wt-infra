import hashlib
import tempfile
import unittest
from pathlib import Path

from verify import verify


class EvidenceTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)
        data = b'local-only educational input\n'
        (self.base / 'input.txt').write_bytes(data)
        (self.base / 'result.txt').write_text(hashlib.sha256(data).hexdigest() + '  /work/input.txt\n')
        (self.base / 'image-id.txt').write_text('sha256:' + 'a' * 64 + '\n')
        (self.base / 'busybox-sha256.txt').write_text('b' * 64 + '  /bin/busybox\n')
        (self.base / 'container-state.txt').write_text('exit=0 network=none readonly=true\n')
        (self.base / 'container.log').write_text('lo\n')

    def test_consistent_record(self):
        self.assertEqual(verify(self.base)['status'], 'evidence-consistent')

    def test_modified_input_fails(self):
        (self.base / 'input.txt').write_text('modified')
        with self.assertRaises(ValueError):
            verify(self.base)

    def test_unexpected_network_fails(self):
        (self.base / 'container-state.txt').write_text('exit=0 network=bridge readonly=true\n')
        with self.assertRaises(ValueError):
            verify(self.base)

    def test_symlink_evidence_fails(self):
        (self.base / 'result.txt').unlink()
        (self.base / 'result.txt').symlink_to(self.base / 'input.txt')
        with self.assertRaises(ValueError):
            verify(self.base)


if __name__ == '__main__':
    unittest.main()
