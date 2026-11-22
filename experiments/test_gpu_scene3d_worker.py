import hashlib
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import gpu_scene3d_worker as worker


class PilotGuards(unittest.TestCase):
    def test_energy_integrates_wh_and_skips_missing_samples(self):
        rows=[{'monotonic':0.,'board_power_w':100.},{'monotonic':10.,'board_power_w':200.},
              {'monotonic':20.,'board_power_w':100.},{'monotonic':21.}]
        self.assertAlmostEqual(worker.board_wh(rows),3000/3600)

    def test_runtime_lock_rejects_modified_code(self):
        with tempfile.TemporaryDirectory() as tmp:
            file=Path(tmp)/'__init__.py';file.write_text('pass\n')
            module=SimpleNamespace(__file__=str(file),__version__='fixture')
            lock={'modules':{'fixture':{'version':'fixture','sha256':worker.sha(file)}},'source_packages':{},'project_files':{}}
            with patch.object(worker.importlib,'import_module',return_value=module):
                worker.check_lock(lock)
                file.write_text('changed\n')
                with self.assertRaises(ValueError):worker.check_lock(lock)

    def test_wrong_model_scope_fails_before_loading_runtime(self):
        with tempfile.TemporaryDirectory() as tmp:
            contract=Path(tmp)/'contract.json';contract.write_text(json.dumps({'model_id':'wrong','frames':[]}))
            lock=Path(tmp)/'lock.json';lock.write_text('{}')
            with patch.object(worker,'check_lock',side_effect=AssertionError('runtime must not load')):
                with self.assertRaises(ValueError):worker.run(contract,lock,preflight=True,contract_sha256=worker.sha(contract))
