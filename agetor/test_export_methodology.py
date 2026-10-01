import hashlib
from pathlib import Path
import subprocess
import tempfile
import unittest
from export_methodology import export


class ExportTests(unittest.TestCase):
    def test_committed_snapshot_excludes_runtime_and_dirty_edits(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / 'repo'; root.mkdir()
            def git(*args):
                subprocess.run(['git', *args], cwd=root, check=True, capture_output=True)
            git('init')
            (root / 'agetor').mkdir()
            source = root / 'agetor/setup.py'; source.write_text('committed'); source.chmod(0o755)
            (root / 'AGENTS.md').write_text('rules')
            (root / 'secret.sqlite').write_text('not exported')
            git('add', 'agetor/setup.py', 'AGENTS.md', 'secret.sqlite')
            git('-c', 'user.name=Test', '-c', 'user.email=test@example.invalid', 'commit', '-m', 'fixture')
            source.write_text('uncommitted')
            (root / 'agetor/cache.tmp').write_text('untracked')
            output = Path(directory) / 'bundle with spaces'
            manifest = export(output, root)
            self.assertEqual((output / 'agetor/setup.py').read_text(), 'committed')
            self.assertEqual((output / 'agetor/setup.py').stat().st_mode & 0o777, 0o755)
            self.assertFalse((output / 'secret.sqlite').exists())
            self.assertFalse((output / 'agetor/cache.tmp').exists())
            for name, digest in manifest['files'].items():
                self.assertEqual(hashlib.sha256((output / name).read_bytes()).hexdigest(), digest)
            with self.assertRaises(ValueError):
                export(output, root)


if __name__ == '__main__':
    unittest.main()
