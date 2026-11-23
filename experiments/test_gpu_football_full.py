import subprocess
import unittest
from unittest.mock import Mock,patch
from pathlib import Path
import gpu_football_full as worker

class Cleanup(unittest.TestCase):
    def test_blocked_decoder_is_killed_and_cleanup_returns(self):
        p=Mock();p.poll.return_value=None;p.wait.side_effect=[subprocess.TimeoutExpired('ffmpeg',3),0]
        worker.stop_decoder(p);p.terminate.assert_called_once();p.kill.assert_called_once();self.assertEqual(p.wait.call_count,2)
    def test_finished_decoder_is_untouched(self):
        p=Mock();p.poll.return_value=0;worker.stop_decoder(p);p.terminate.assert_not_called();worker.stop_decoder(None)
    def test_unapproved_config_rejected_before_mkdir_or_import(self):
        tmp=str(Path.home()/'home.codex/tmp')
        with patch.dict(worker.os.environ,{'TMPDIR':tmp,'TMP':tmp,'TEMP':tmp,'YOLO_CONFIG_DIR':str(Path.home()/'outside-config')},clear=False),patch.object(Path,'mkdir') as mkdir:
            with self.assertRaises(ValueError):worker.config_guard()
            mkdir.assert_not_called()
