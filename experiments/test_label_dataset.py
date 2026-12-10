import json
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
import label_dataset as ld
import train_events as te


def note(kind, s, **extra):
    return {'id': f'{kind}-{s}', 'kind': kind, 'source_seconds': s, **extra}


class WindowLabels(unittest.TestCase):
    def test_positive_negative_and_ignored(self):
        notes = [note('tramo', 100, end_seconds=200), note('gol_blanco', 150), note('atajada', 300)]
        y = ld.window_labels(400, notes, 'goal')
        at = lambda s: y[int(s / ld.HOP)]
        self.assertEqual(at(150), 1)
        self.assertEqual(at(152.5), 1)       # within 3 s
        self.assertEqual(at(156), -1)        # between 3 and 10 s: ignored
        self.assertEqual(at(120), 0)         # inside span, far from goal
        self.assertEqual(at(250), -1)        # outside span: unknown
        self.assertEqual(at(300), -1)        # save outside span says nothing about goals
        self.assertEqual(ld.window_labels(400, notes, 'save')[int(300 / ld.HOP)], 1)

    def test_open_span_and_proposal_negatives(self):
        notes = [note('tramo', 0, end_seconds=None), note('nada', 50, candidate_seconds=48)]
        y = ld.window_labels(100, notes, 'goal')
        self.assertEqual(ld.closed_spans(notes), [])
        self.assertEqual(y[int(48 / ld.HOP)], 0)
        self.assertEqual(y[int(20 / ld.HOP)], -1)

    def test_minimum_threshold(self):
        one = {'1': [note('tramo', 0, end_seconds=1500)] + [note('gol', 10 * i) for i in range(12)]}
        self.assertFalse(ld.summary(one)['enough_to_train'])
        two = {**one, '2': [note('tramo', 0, end_seconds=60)]}
        self.assertTrue(ld.summary(two)['enough_to_train'])

    def test_export_writes_rows_and_manifest(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            match = root / 'matches' / '123456'
            match.mkdir(parents=True)
            (match / 'notes.json').write_text(json.dumps({'notes': [note('gol', 5, players=['ale']), note('nota', 6)]}))
            (match / 'preservation.json').write_text(json.dumps({'files': [{'file': 'match.mp4', 'sha256': 'ab'}]}))
            manifest = ld.export(root, root / 'out')
            self.assertEqual(manifest['matches']['123456']['match_sha256'], 'ab')
            rows = [json.loads(line) for line in next((root / 'out').glob('*.jsonl')).read_text().splitlines()]
            self.assertEqual([r['kind'] for r in rows], ['gol'])


class LeaveOneOut(unittest.TestCase):
    def synthetic(self, seed):
        rng = np.random.default_rng(seed)
        energy = (-40 + rng.normal(0, 1, 3600)).astype(np.float32)
        goals = [200.0, 600.0, 1000.0, 1400.0]
        for g in goals:
            i = int(g / te.HOP)
            energy[i:i + 12] += 15
        notes = [note('tramo', 0, end_seconds=1790)] + [note('gol', g) for g in goals]
        return {'energy': energy, 'x': te.features(energy), 'labels': ld.window_labels(1800, notes, 'goal'),
                'spans': ld.closed_spans(notes), 'events': ld.events(notes, 'goal')}

    def test_never_trains_on_held_out_and_finds_events(self):
        data = {'a': self.synthetic(0), 'b': self.synthetic(1), 'c': self.synthetic(2)}
        results = te.leave_one_out(data, 'goal')
        self.assertEqual(len(results), 3)
        for r in results:
            self.assertNotIn(r['held_out'], r['trained_on'])
            self.assertGreaterEqual(r['model']['recall'], .75)

    def test_peaks_respect_spacing_and_validity(self):
        score = np.zeros(400)
        score[[10, 20, 300]] = [3, 2, 1]
        valid = np.ones(400, bool)
        valid[300] = False
        self.assertEqual(te.peaks(score, 5, valid)[:1], [5.0])
        self.assertNotIn(150.0, te.peaks(score, 5, valid))
        self.assertNotIn(10.0, te.peaks(score, 5, valid))


if __name__ == '__main__':
    unittest.main()
