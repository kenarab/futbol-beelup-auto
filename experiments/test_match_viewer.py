import http.client
import json
import sys
import tempfile
import threading
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
import audio_candidates
import match_viewer


class PickCandidates(unittest.TestCase):
    def test_finds_spaced_peaks_and_skips_edges(self):
        energy = np.full(2000, -40.0)
        energy[:2] = 0
        energy[500:510] = -10
        energy[1500:1510] = -5
        found = audio_candidates.pick_candidates(energy, .5, 3, 60, 25, 10)
        seconds = [c['source_seconds'] for c in found if c['excess_db'] > 5]
        self.assertEqual(len(seconds), 2)
        self.assertTrue(250 <= seconds[0] <= 256 and 750 <= seconds[1] <= 756)


class Viewer(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        self.match = root / 'matches' / '123456'
        self.match.mkdir(parents=True)
        (self.match / 'match.mp4').write_bytes(bytes(range(100)))
        (root / 'matches' / 'not-a-match').mkdir()
        rosters = root / 'rosters'
        rosters.mkdir()
        self.server = match_viewer.make_server(root, rosters, '127.0.0.1', 0)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.addCleanup(self.tmp.cleanup)
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)

    def request(self, method, path, body=None, headers=None):
        connection = http.client.HTTPConnection('127.0.0.1', self.server.server_address[1])
        connection.request(method, path, body, headers or {})
        response = connection.getresponse()
        data = response.read()
        connection.close()
        return response, data

    def post(self, value):
        return self.request('POST', '/api/match/123456/notes', json.dumps(value),
                            {'Content-Type': 'application/json'})

    def test_key_plays_served_as_unverified_candidates(self):
        _, data = self.request('GET', '/api/match/123456')
        self.assertEqual(json.loads(data)['key_plays'], [])
        summary = Path(self.tmp.name) / 'outputs' / 'summary-123456'
        summary.mkdir(parents=True)
        play = {'source_seconds': 12.5, 'tentative': 'gol', 'label': 'posible gol'}
        (summary / 'key-plays.json').write_text(json.dumps({'status': 'unverified_candidates', 'candidates': [play]}))
        _, data = self.request('GET', '/api/match/123456')
        self.assertEqual(json.loads(data)['key_plays'], [play])

    def test_range_requests(self):
        response, data = self.request('GET', '/media/match/123456', headers={'Range': 'bytes=10-19'})
        self.assertEqual((response.status, data), (206, bytes(range(10, 20))))
        self.assertEqual(response.getheader('Content-Range'), 'bytes 10-19/100')
        response, data = self.request('GET', '/media/match/123456', headers={'Range': 'bytes=-5'})
        self.assertEqual((response.status, data), (206, bytes(range(95, 100))))
        response, _ = self.request('GET', '/media/match/123456', headers={'Range': 'bytes=200-'})
        self.assertEqual(response.status, 416)

    def test_note_round_trip_and_delete(self):
        response, data = self.post({'source_seconds': 12.5, 'kind': 'gol', 'text': ' <b>golazo</b> ',
                                    'candidate_seconds': 20})
        self.assertEqual(response.status, 201)
        note = json.loads(data)
        self.assertEqual(note['text'], '<b>golazo</b>')
        _, data = self.request('GET', '/api/match/123456')
        self.assertEqual(json.loads(data)['notes'], [note])
        self.assertEqual(json.loads((self.match / 'notes.json').read_text())['notes'], [note])
        response, _ = self.request('DELETE', f"/api/match/123456/notes/{note['id']}")
        self.assertEqual(response.status, 200)
        self.assertEqual(json.loads((self.match / 'notes.json').read_text())['notes'], [])

    def test_patch_changes_kind_and_players_only(self):
        _, data = self.post({'source_seconds': 5, 'kind': 'jugada'})
        note = json.loads(data)
        path = f"/api/match/123456/notes/{note['id']}"
        headers = {'Content-Type': 'application/json'}
        response, data = self.request('PATCH', path, json.dumps({'kind': 'gol_blanco', 'players': ['ale', 'nico', 'ale'], 'source_seconds': 99}), headers)
        self.assertEqual(response.status, 200)
        saved = json.loads(data)
        self.assertEqual((saved['kind'], saved['players'], saved['source_seconds']), ('gol_blanco', ['ale', 'nico'], 5.0))
        self.assertEqual(json.loads((self.match / 'notes.json').read_text())['notes'], [saved])
        for bad in ({}, {'kind': 'x'}, {'players': 'ale'}, {'players': ['../x']}):
            self.assertEqual(self.request('PATCH', path, json.dumps(bad), headers)[0].status, 400)
        self.assertEqual(self.request('PATCH', '/api/match/123456/notes/none', '{"kind":"nada"}', headers)[0].status, 404)

    def test_review_span_opens_and_closes_after_its_start(self):
        _, data = self.post({'source_seconds': 600, 'kind': 'tramo'})
        span = json.loads(data)
        self.assertIsNone(span['end_seconds'])
        path = f"/api/match/123456/notes/{span['id']}"
        headers = {'Content-Type': 'application/json'}
        for bad in (600, 599, -1, True, 'x'):
            self.assertEqual(self.request('PATCH', path, json.dumps({'end_seconds': bad}), headers)[0].status, 400)
        response, data = self.request('PATCH', path, json.dumps({'end_seconds': 1800.123}), headers)
        self.assertEqual((response.status, json.loads(data)['end_seconds']), (200, 1800.12))
        response, data = self.request('PATCH', path, json.dumps({'end_seconds': None}), headers)
        self.assertEqual((response.status, json.loads(data)['end_seconds']), (200, None))
        self.assertEqual(self.request('PATCH', path, json.dumps({'kind': 'gol'}), headers)[0].status, 400)
        _, data = self.post({'source_seconds': 5, 'kind': 'gol'})
        goal = json.loads(data)
        self.assertNotIn('end_seconds', goal)
        response, _ = self.request('PATCH', f"/api/match/123456/notes/{goal['id']}", json.dumps({'end_seconds': 9}), headers)
        self.assertEqual(response.status, 400)
        self.assertEqual(self.post({'source_seconds': 5, 'kind': 'gol', 'end_seconds': 9})[0].status, 400)
        self.assertEqual(self.post({'source_seconds': 5, 'kind': 'tramo', 'end_seconds': 4})[0].status, 400)

    def test_rejects_invalid_notes(self):
        for bad in ({'source_seconds': -1, 'kind': 'gol'}, {'source_seconds': 1, 'kind': 'x'},
                    {'source_seconds': True, 'kind': 'gol'}, {'source_seconds': 1, 'kind': 'gol', 'text': 3}):
            self.assertEqual(self.post(bad)[0].status, 400)
        self.assertFalse((self.match / 'notes.json').exists())

    def test_rejects_foreign_requests_and_traversal(self):
        headers = {'Host': 'evil.example'}
        self.assertEqual(self.request('GET', '/api/matches', headers=headers)[0].status, 403)
        cross = {'Content-Type': 'application/json', 'Sec-Fetch-Site': 'cross-site'}
        response, _ = self.request('POST', '/api/match/123456/notes', '{}', cross)
        self.assertEqual(response.status, 403)
        form = {'Content-Type': 'text/plain'}
        self.assertEqual(self.request('POST', '/api/match/123456/notes', '{}', form)[0].status, 415)
        self.assertEqual(self.request('GET', '/media/match/..%2F..%2Fetc')[0].status, 404)
        self.assertEqual(self.request('GET', '/media/clip/123456/..%2Fx.mp4')[0].status, 404)

    def test_lists_only_real_data_without_crashing_on_foreign_dirs(self):
        response, data = self.request('GET', '/api/matches')
        self.assertEqual(response.status, 200)
        self.assertEqual({m['id'] for m in json.loads(data)}, {'123456', 'not-a-match'})

    def test_scene3d_pages_listed_and_served_by_name_only(self):
        folder = Path(self.tmp.name) / 'outputs' / 'scene3d-123456'
        folder.mkdir(parents=True)
        (folder / 'cancha3d-938.html').write_text('<p>3d</p>')
        (folder / 'cancha3d-90.html').write_text('<p>3d</p>')
        (folder / 'rot-vitl-938.npz').write_bytes(b'x')
        response, data = self.request('GET', '/api/match/123456/scene3d')
        (folder / 'cancha3d-938-941.5.html').write_text('<p>3d</p>')
        response, data = self.request('GET', '/api/match/123456/scene3d')
        self.assertEqual(json.loads(data), [{'time': 90, 'end': None, 'name': 'cancha3d-90.html'},
                                            {'time': 938, 'end': None, 'name': 'cancha3d-938.html'},
                                            {'time': 938, 'end': 941.5, 'name': 'cancha3d-938-941.5.html'}])
        response, data = self.request('GET', '/media/scene3d/123456/cancha3d-938.html')
        self.assertEqual((response.status, data), (200, b'<p>3d</p>'))
        self.assertTrue(response.getheader('Content-Type').startswith('text/html'))
        self.assertEqual(self.request('GET', '/media/scene3d/123456/rot-vitl-938.npz')[0].status, 404)
        self.assertEqual(self.request('GET', '/media/scene3d/123456/..%2Fcancha3d-938.html')[0].status, 404)
        self.assertEqual(json.loads(self.request('GET', '/api/match/654321/scene3d')[1]), [])


if __name__ == '__main__':
    unittest.main()
