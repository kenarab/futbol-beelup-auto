import os
from pathlib import Path
import unittest
from unittest.mock import patch
import executor
import cli

class ExecutorTests(unittest.TestCase):
    def test_check_imports_selected_worktree(self):
        directory = Path.cwd() / 'selected-worktree'
        with patch('sys.argv', ['executor', 'tests', '--workdir', str(directory)]), patch.object(executor.subprocess, 'run') as run:
            run.return_value.returncode = 7
            self.assertEqual(executor.main(), 7)
        self.assertEqual(run.call_args.kwargs['cwd'], directory)
        self.assertEqual(run.call_args.kwargs['env']['PYTHONPATH'], str(directory / 'src'))

    def test_default_state_is_inside_workspace_and_no_daemon(self):
        with patch.dict(os.environ, {'AGETOR_BIN': '/mock/agetor'}, clear=True):
            command = cli.command()
        self.assertIn('--no-daemon', command)
        self.assertEqual(command[-1], str(Path.home() / 'home.codex/data/agetor'))

if __name__ == '__main__':
    unittest.main()
