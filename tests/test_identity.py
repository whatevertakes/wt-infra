import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / 'tools/identity/wt_identity.py'


class IdentityTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name) / 'identity.json'
        self.env = dict(os.environ, WT_IDENTITY_CONFIG=str(self.path))

    def call(self, *args):
        return subprocess.run(['python3', str(SCRIPT), *args], env=self.env, capture_output=True, text=True)

    def test_create_repeat_and_conflict(self):
        result = self.call('init', '--initial', 'CJW', '--role', 'server')
        self.assertEqual(result.returncode, 0, result.stderr)
        before = self.path.read_bytes()
        self.assertEqual(self.path.stat().st_mode & 0o777, 0o600)
        data = json.loads(before)
        self.assertEqual((data['initial'], data['role']), ('cjw', 'server'))
        self.assertIn('tag:wt-node-cjw', result.stdout)
        self.assertIn('wt-node-phs-cjw', result.stdout)
        self.assertEqual(self.call('init', '--initial', 'cjw', '--role', 'server').returncode, 0)
        self.assertEqual(self.path.read_bytes(), before)
        self.assertNotEqual(self.call('init', '--initial', 'phs', '--role', 'server').returncode, 0)
        self.assertEqual(self.path.read_bytes(), before)

    def test_client_naming_and_no_secret_fields(self):
        result = self.call('init', '--initial', 'lje', '--role', 'client')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('wt-client-lje', result.stdout)
        self.assertNotIn('서버 태그 제안:', result.stdout)
        self.assertEqual(set(json.loads(self.path.read_text())), {'version', 'initial', 'role', 'linux_user', 'hostname'})
        self.assertIn('wt-lje@wt-node-khw', self.call('show').stdout)
        self.assertIn('Host khw\n    HostName wt-node-khw\n    User wt-lje', self.call('show', '--target', 'khw').stdout)

    def test_refuse_symlink(self):
        target = self.path.with_name('other')
        target.write_text('keep')
        self.path.symlink_to(target)
        self.assertNotEqual(self.call('init', '--initial', 'khw', '--role', 'server').returncode, 0)
        self.assertEqual(target.read_text(), 'keep')


if __name__ == '__main__':
    unittest.main()
