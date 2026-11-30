import json
import os
import shutil
import selectors
from pathlib import Path
import subprocess
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / 'tools/ai-profile/profile.py'


class ProfileTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.home = Path(self.tmp.name)
        (self.home / '.codex').mkdir()
        (self.home / '.claude').mkdir()
        (self.home / '.codex/config.toml').write_text('model = "keep"\n[features]\nfoo = true\n')
        (self.home / '.claude/settings.json').write_text('{"model":"keep","permissions":{"allow":["Read"]}}')

    def run_profile(self, action, *args, ok=True):
        p = subprocess.run(['python3', str(SCRIPT), action, '--home', str(self.home), *args], capture_output=True, text=True)
        self.assertEqual(p.returncode == 0, ok, p.stderr)
        return p

    def test_apply_repeat_restore_preserves_originals(self):
        paths = [self.home / '.codex/config.toml', self.home / '.claude/settings.json']
        originals = [p.read_bytes() for p in paths]
        self.run_profile('apply', ok=False)
        self.run_profile('check')
        self.assertEqual([p.read_bytes() for p in paths], originals)
        self.run_profile('apply', '--dedicated-node-consent')
        applied = [p.read_bytes() for p in paths]
        self.assertIn(b'approval_policy = "never"', applied[0])
        settings = json.loads(applied[1])
        self.assertEqual(settings['model'], 'keep')
        self.assertEqual(settings['permissions']['allow'], ['Read'])
        self.assertEqual(settings['permissions']['defaultMode'], 'bypassPermissions')
        self.run_profile('apply', '--dedicated-node-consent')
        self.assertEqual([p.read_bytes() for p in paths], applied)
        self.run_profile('restore', '--dedicated-node-consent')
        self.assertEqual([p.read_bytes() for p in paths], originals)

    def test_restore_partial_apply(self):
        paths = [self.home / '.codex/config.toml', self.home / '.claude/settings.json']
        originals = [p.read_bytes() for p in paths]
        self.run_profile('apply', '--dedicated-node-consent')
        paths[1].write_bytes(originals[1])  # interrupted before second config write
        self.run_profile('restore', '--dedicated-node-consent')
        self.assertEqual([p.read_bytes() for p in paths], originals)

    def test_restore_does_not_overwrite_new_user_edits(self):
        self.run_profile('apply', '--dedicated-node-consent')
        path = self.home / '.claude/settings.json'
        path.write_text('{"new":"change"}')
        self.run_profile('restore', '--dedicated-node-consent', ok=False)
        self.assertEqual(path.read_text(), '{"new":"change"}')

    def test_refuses_symlink_and_disabled_policy(self):
        p = self.home / '.codex/config.toml'
        p.unlink()
        p.symlink_to(self.home / '.claude/settings.json')
        self.run_profile('apply', '--dedicated-node-consent', ok=False)
        p.unlink()
        p.write_text('')
        (self.home / '.claude/settings.json').write_text('{"permissions":{"disableBypassPermissionsMode":"disable"}}')
        self.run_profile('apply', '--dedicated-node-consent', ok=False)

    @unittest.skipUnless(shutil.which('codex'), 'Codex CLI is not installed')
    def test_codex_server_reads_selected_defaults(self):
        self.run_profile('apply', '--dedicated-node-consent')
        messages = [
            {'jsonrpc': '2.0', 'id': 1, 'method': 'initialize',
             'params': {'clientInfo': {'name': 'wt-test', 'version': '0'}}},
            {'jsonrpc': '2.0', 'method': 'initialized', 'params': {}},
            {'jsonrpc': '2.0', 'id': 2, 'method': 'config/read',
             'params': {'includeLayers': False}},
        ]
        env = dict(os.environ, CODEX_HOME=str(self.home / '.codex'))
        proc = subprocess.Popen(['codex', 'app-server'], env=env, text=True,
                                stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                stderr=subprocess.DEVNULL, bufsize=1)
        self.addCleanup(lambda: proc.poll() is None and proc.kill())
        for msg in messages:
            proc.stdin.write(json.dumps(msg) + '\n')
        proc.stdin.flush()
        selector = selectors.DefaultSelector()
        selector.register(proc.stdout, selectors.EVENT_READ)
        response = None
        for _ in range(10):
            self.assertTrue(selector.select(5), 'Codex app-server timed out')
            line = proc.stdout.readline()
            if not line:
                break
            item = json.loads(line)
            if item.get('id') == 2:
                response = item
                break
        proc.terminate()
        proc.wait(timeout=5)
        proc.stdin.close()
        proc.stdout.close()
        selector.close()
        self.assertIsNotNone(response)
        config = response['result']['config']
        self.assertEqual(config['approval_policy'], 'never')
        self.assertEqual(config['sandbox_mode'], 'danger-full-access')

    def test_missing_files_restored_to_absent(self):
        paths = [self.home / '.codex/config.toml', self.home / '.claude/settings.json']
        for p in paths:
            p.unlink()
        self.run_profile('apply', '--dedicated-node-consent')
        self.run_profile('restore', '--dedicated-node-consent')
        self.assertTrue(all(not p.exists() for p in paths))


if __name__ == '__main__':
    unittest.main()
