"""Adapter regression checks: no Agetor core or model calls."""
import argparse
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import setup


class SetupTests(unittest.TestCase):
    def setUp(self):
        self.config, self.desired = setup.desired_profiles()
        self.existing = {p['name'].casefold(): dict(p, id=role) for role, p in self.desired.items()}

    def test_sources_are_embedded_and_executor_has_no_profile(self):
        self.assertNotIn('executor', self.desired)
        for profile in self.desired.values():
            self.assertIn('Source: AGENTS.md', profile['instructions'])
            self.assertIn('SHA-256:', profile['instructions'])
            self.assertLessEqual(len(profile['instructions']), 20000)
        self.assertEqual(self.desired['reviewer']['mode'], 'ask')
        self.assertEqual(self.desired['video']['mode'], 'ask')

    def test_repeat_apply_makes_no_calls(self):
        with patch.object(setup, 'cli') as cli:
            result = setup.synchronize(self.desired, self.existing, apply=True)
        cli.assert_not_called()
        self.assertTrue(all(row['action'] == 'unchanged' for row in result))

    def test_drift_prevents_all_mutations_even_with_missing_profile(self):
        del self.existing['futbol-beelup-planner']
        self.existing['futbol-beelup-reviewer']['mode'] = 'auto'
        with patch.object(setup, 'cli') as cli, self.assertRaises(ValueError):
            setup.synchronize(self.desired, self.existing, apply=True)
        cli.assert_not_called()

    def test_plan_is_read_only(self):
        with patch.object(setup, 'cli') as cli:
            result = setup.synchronize(self.desired, {})
        cli.assert_not_called()
        self.assertEqual([x['action'] for x in result], ['create'] * 4)

    def test_apply_passes_instruction_file_and_expected_skills(self):
        observed = []
        def fake(*args):
            observed.append(args)
            profile = next(p for p in self.desired.values() if p['name'] == args[2])
            path = Path(args[args.index('--instructions-file') + 1])
            self.assertEqual(path.read_text(), profile['instructions'])
            self.assertEqual(args.count('--skill'), len(profile['skills']))
            return profile
        with patch.object(setup, 'cli', side_effect=fake):
            setup.synchronize(self.desired, {}, apply=True)
        self.assertEqual(len(observed), 4)
        self.assertTrue(all(a[:2] == ('profile', 'add') for a in observed))

    def test_task_rejects_dirty_tree_before_cli_write(self):
        args = argparse.Namespace(role='implementer', title='test', prompt_file='/missing')
        with patch.object(setup, 'git', return_value=' M source'), patch.object(setup, 'cli') as cli:
            with self.assertRaises(ValueError):
                setup.create_task(args, self.desired, self.existing)
        cli.assert_not_called()

    def test_task_embeds_contract_pins_sha_and_does_not_start(self):
        with tempfile.TemporaryDirectory() as directory:
            contract = Path(directory) / 'contract.md'
            contract.write_text('Implement the assigned change with acceptance checks.')
            args = argparse.Namespace(role='implementer', title='test', prompt_file=str(contract))
            def fake(*argv):
                self.assertNotIn('--start', argv)
                self.assertEqual(argv[argv.index('--base-ref') + 1], 'a' * 40)
                self.assertEqual(argv[argv.index('--isolation') + 1], 'worktree')
                prompt = Path(argv[argv.index('--prompt-file') + 1]).read_text()
                self.assertIn(contract.read_text(), prompt)
                self.assertIn('Profile instructions SHA-256:', prompt)
                return {'id': 'task-1'}
            with patch.object(setup, 'git', side_effect=['', 'a' * 40]), patch.object(setup, 'cli', side_effect=fake):
                self.assertEqual(setup.create_task(args, self.desired, self.existing), {'id': 'task-1'})

    def test_task_rejects_changed_profile(self):
        self.existing['futbol-beelup-implementer']['instructions'] = 'changed'
        args = argparse.Namespace(role='implementer')
        with patch.object(setup, 'cli') as cli, self.assertRaises(ValueError):
            setup.create_task(args, self.desired, self.existing)
        cli.assert_not_called()


if __name__ == '__main__':
    unittest.main()
