"""Structural safeguards for the illustrative policy; not a Tailscale validator."""
import json
from pathlib import Path
import unittest

POLICY = Path(__file__).resolve().parents[2] / 'examples/team/tailnet-policy.example.json'
INITIALS = ('cjw', 'phs', 'khw', 'lje')
TAGS = {'tag:wt-node-' + name for name in INITIALS}


class PolicyExampleTests(unittest.TestCase):
    def setUp(self):
        self.policy = json.loads(POLICY.read_text())

    def test_only_example_users_and_per_person_ssh_mapping(self):
        rules = self.policy['ssh']
        for name in INITIALS:
            rule = next(r for r in rules if r['src'] == [name + '@example.invalid'])
            self.assertEqual(rule['action'], 'check')
            self.assertEqual(rule['users'], ['wt-' + name])
            self.assertEqual(set(rule['dst']), TAGS)
            test = next(t for t in self.policy['sshTests'] if t['src'] == rule['src'][0])
            self.assertEqual(test['check'], rule['users'])
            self.assertTrue({'root', 'wt-agent'} <= set(test['deny']))
            self.assertTrue({'wt-' + other for other in INITIALS if other != name} <= set(test['deny']))

    def test_link_accounts_are_per_source_and_not_administrators(self):
        for name in INITIALS:
            tag = 'tag:wt-node-' + name
            rule = next(r for r in self.policy['ssh'] if r['src'] == [tag])
            self.assertEqual(rule['action'], 'accept')
            self.assertEqual(rule['users'], ['wt-link-' + name])
            self.assertEqual(set(rule['dst']), TAGS - {tag})
            test = next(t for t in self.policy['sshTests'] if t['src'] == tag)
            self.assertEqual(test['accept'], rule['users'])
            self.assertTrue({'root', 'wt-agent'} <= set(test['deny']))

    def test_network_access_is_device_scoped_and_port_22(self):
        acl = self.policy['acls'][0]
        self.assertEqual(set(acl['src']), {'example-client-' + n for n in INITIALS})
        self.assertEqual(set(acl['dst']), {t + ':22' for t in TAGS})
        self.assertEqual(acl['proto'], 'tcp')
        self.assertTrue(all('*' not in str(rule) for rule in self.policy['acls']))
        test = next(t for t in self.policy['tests'] if t['src'] == 'example-unapproved')
        self.assertEqual(set(test['deny']), {t + ':22' for t in TAGS})


if __name__ == '__main__':
    unittest.main()
