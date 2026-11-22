import hashlib
import json
from pathlib import Path
import tempfile
import subprocess
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import gpu_scene3d_worker as worker


class PilotGuards(unittest.TestCase):
    def test_direct_loader_preserves_all_checkpoint_parameters_on_cpu_fixture(self):
        import torch
        torch.manual_seed(123)
        original=torch.nn.Linear(3,2)
        with tempfile.TemporaryDirectory() as tmp:
            checkpoint=Path(tmp)/'tiny.pt'
            torch.save({'model_config':{'in_features':3,'out_features':2},'model':original.state_dict()},checkpoint)
            loaded=worker.load_direct(torch,torch.nn.Linear,checkpoint,'cpu')
            for key,value in original.state_dict().items():self.assertTrue(torch.equal(value,loaded.state_dict()[key]))
            self.assertFalse(loaded.training)
            torch.save({'model_config':{'in_features':3,'out_features':2},'model':{}},checkpoint)
            with self.assertRaises(RuntimeError):worker.load_direct(torch,torch.nn.Linear,checkpoint,'cpu')

    def test_monitor_command_failure_stops_instead_of_silently_continuing(self):
        with tempfile.TemporaryDirectory() as tmp:
            monitor=worker.Telemetry(1<<30,5376,Path(tmp)/'samples.jsonl')
            with patch.object(worker.subprocess,'run',side_effect=subprocess.TimeoutExpired('nvidia-smi',3)),patch.object(worker.os,'kill') as stop:
                monitor.sample()
                self.assertIn('TimeoutExpired',monitor.error)
                self.assertTrue(monitor.ready.is_set());stop.assert_called_once()

    def test_monitor_rejects_missing_cuda_pid_and_thread_file_failure(self):
        with tempfile.TemporaryDirectory() as tmp:
            monitor=worker.Telemetry(1<<40,5376,Path(tmp)/'samples.jsonl');monitor.require_process.set()
            responses=[SimpleNamespace(stdout='600, 0, 25, 40\n'),SimpleNamespace(stdout='')]
            with patch.object(worker.subprocess,'run',side_effect=responses),patch.object(worker.os,'kill') as stop:
                monitor.sample();self.assertIn('absent',monitor.error);stop.assert_called_once()
            monitor=worker.Telemetry(1<<40,5376,Path(tmp)/'absent'/'samples.jsonl')
            with patch.object(worker.os,'kill') as stop:
                monitor.sample();self.assertIn('FileNotFoundError',monitor.error);stop.assert_called_once()

    def test_separate_roots_reject_data_output_and_inputs_outside_data(self):
        base=Path.home()/'home.codex'
        contract={'project':'futbol-beelup-auto','data_root':str(base/'data/futbol-data'),
                  'output_root':str(base/'experimentos/futbol-beelup-auto'),
                  'output':str(base/'experimentos/futbol-beelup-auto/test-unused-root'),
                  'weights':{'file':str(base/'data/futbol-data/models/test')},
                  'lens':{'file':str(base/'data/futbol-data/lens')},'frames':[]}
        worker.validate_paths(contract)
        contract['output']=str(base/'data/futbol-data/bad')
        with self.assertRaises(ValueError):worker.validate_paths(contract)
        contract['output']=str(base/'experimentos/futbol-beelup-auto/test-unused-root')
        contract['weights']['file']=str(base/'tmp/outside-input')
        with self.assertRaises(ValueError):worker.validate_paths(contract)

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
