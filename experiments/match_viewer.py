#!/usr/bin/env python3
"""Local match viewer: video, roster, machine candidates and owner notes."""
from __future__ import annotations

import argparse
import json
import os
import re
import tempfile
import threading
import time
import uuid
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

REPO = Path(__file__).resolve().parent.parent
PAGE = Path(__file__).with_name('match_viewer.html')
LENS = Path(__file__).with_name('configs') / 'lens-cancha3.json'
MATCH_ID = re.compile(r'^[0-9]{6,12}$')
CLIP_NAME = re.compile(r'^[A-Za-z0-9_.-]+\.mp4$')
SCENE3D_NAME = re.compile(r'^cancha3d-([0-9]{1,6})(?:-([0-9]{1,6}(?:\.[0-9])?))?(?:-[a-z][a-z0-9-]{0,47})?\.html\Z')
PLAYER_ID = re.compile(r'^[a-z0-9-]{1,40}$')
MAX_PLAYERS = 20
NOTE_KINDS = {'gol', 'gol_blanco', 'gol_negro', 'atajada', 'jugada', 'nada', 'nota', 'tramo'}
SPAN_KIND = 'tramo'  # HL-004: continuous review span, closed by end_seconds
MAX_BODY = 64 * 1024
CHUNK = 1 << 20
notes_lock = threading.Lock()


def read_json(path: Path, default=None):
    try:
        return json.loads(path.read_text(encoding='utf-8'))
    except FileNotFoundError:
        return default


def recording_start(match_dir: Path) -> str | None:
    urls = read_json(match_dir / 'original-urls.json') or []
    found = re.search(r'\.(\d{14})\.\d{14}\.', urls[0]) if urls and isinstance(urls[0], str) else None
    return datetime.strptime(found[1], '%Y%m%d%H%M%S').isoformat() if found else None


def match_summary(root: Path, match_dir: Path) -> dict:
    metadata = read_json(match_dir / 'page-metadata.json') or {}
    status = read_json(match_dir / 'archive-status.json') or {}
    return {'id': match_dir.name, 'date': metadata.get('date'), 'venue': metadata.get('venue'),
            'playable': (match_dir / 'match.mp4').exists(), 'missing': status.get('missing', []),
            'recording_start': recording_start(match_dir)}


def match_detail(root: Path, match_id: str, rosters: Path) -> dict:
    match_dir = root / 'matches' / match_id
    outputs = root / 'outputs'
    audio = read_json(outputs / f'candidates-{match_id}' / 'audio.json') or {}
    clip_dir = outputs / f'zoom-{match_id}'
    clips = sorted(p.name for p in clip_dir.glob('*.mp4')) if clip_dir.is_dir() else []
    return {**match_summary(root, match_dir), 'roster': read_json(rosters / f'{match_id}.json'),
            'candidates': audio.get('candidates', []), 'candidate_status': audio.get('status'),
            'notes': read_json(match_dir / 'notes.json', {'notes': []})['notes'], 'clips': clips,
            'lens': read_json(LENS),
            'kickoffs': (read_json(outputs / f'analysis-{match_id}' / 'events.json') or {}).get('kickoffs', []),
            'key_plays': (read_json(outputs / f'summary-{match_id}' / 'key-plays.json') or {}).get('candidates', [])}


def scene3d_pages(root: Path, match_id: str) -> list[dict]:
    """Local FE-003 3D pages built by scene3d_page.py for this match, by source second."""
    folder = root / 'outputs' / f'scene3d-{match_id}'
    found = [(SCENE3D_NAME.match(p.name), p.name) for p in folder.glob('cancha3d-*.html')] if folder.is_dir() else []
    pages = ({'time': int(m.group(1)), 'end': float(m.group(2)) if m.group(2) else None, 'name': n} for m, n in found if m)
    return sorted(pages, key=lambda x: (x['time'], x['end'] or 0))


def write_notes(match_dir: Path, notes: list[dict]) -> None:
    with tempfile.NamedTemporaryFile('w', encoding='utf-8', dir=match_dir, delete=False,
                                     prefix='.notes-', suffix='.tmp') as stream:
        json.dump({'schema': 'futbol-beelup-notes/1', 'notes': notes}, stream, indent=2, ensure_ascii=False)
        stream.write('\n')
    os.replace(stream.name, match_dir / 'notes.json')


def validated_note(body: dict) -> dict:
    seconds, kind, text = body.get('source_seconds'), body.get('kind'), body.get('text', '')
    if isinstance(seconds, bool) or not isinstance(seconds, (int, float)) or seconds < 0:
        raise ValueError('source_seconds must be a non-negative number')
    if kind not in NOTE_KINDS:
        raise ValueError('unknown kind')
    if not isinstance(text, str) or len(text) > 2000:
        raise ValueError('text must be a string of at most 2000 characters')
    candidate = body.get('candidate_seconds')
    if candidate is not None and (isinstance(candidate, bool) or not isinstance(candidate, (int, float))):
        raise ValueError('candidate_seconds must be a number')
    note = {'id': uuid.uuid4().hex, 'source_seconds': round(float(seconds), 2), 'kind': kind,
            'text': text.strip(), 'candidate_seconds': candidate, 'players': validated_players(body.get('players', [])),
            'author': 'owner', 'created_unix': int(time.time())}
    if kind == SPAN_KIND:
        end = body.get('end_seconds')
        note['end_seconds'] = None if end is None else validated_end(end, note['source_seconds'])
    elif 'end_seconds' in body:
        raise ValueError('end_seconds is only for review spans')
    return note


def validated_end(end, start: float) -> float:
    if isinstance(end, bool) or not isinstance(end, (int, float)) or round(float(end), 2) <= start:
        raise ValueError('end_seconds must be a number after the span start')
    return round(float(end), 2)


def validated_players(players) -> list[str]:
    if not isinstance(players, list) or len(players) > MAX_PLAYERS or not all(
            isinstance(player, str) and PLAYER_ID.match(player) for player in players):
        raise ValueError('players must be a short list of player ids')
    return list(dict.fromkeys(players))


def validated_changes(body: dict) -> dict:
    """Fields of an existing note the owner may edit."""
    changes = {}
    if 'kind' in body:
        if body['kind'] not in NOTE_KINDS:
            raise ValueError('unknown kind')
        changes['kind'] = body['kind']
    if 'players' in body:
        changes['players'] = validated_players(body['players'])
    if 'end_seconds' in body:
        end = body['end_seconds']
        if end is not None and (isinstance(end, bool) or not isinstance(end, (int, float))):
            raise ValueError('end_seconds must be a number or null')
        changes['end_seconds'] = end
    if not changes:
        raise ValueError('nothing to change')
    return changes


class Handler(BaseHTTPRequestHandler):
    server_version = 'MatchViewer/1'

    def log_message(self, *_):
        pass

    @property
    def root(self) -> Path:
        return self.server.root

    def send_json(self, value, status=200):
        data = json.dumps(value, ensure_ascii=False).encode()
        self.send_response(status)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('Content-Length', str(len(data)))
        self.send_header('Cache-Control', 'no-store')
        self.end_headers()
        self.wfile.write(data)

    def allowed_host(self) -> bool:
        return self.headers.get('Host', '').rsplit(':', 1)[0] in self.server.allowed_hosts

    def send_file(self, path: Path, content_type: str):
        size = path.stat().st_size
        start, end, status = 0, size - 1, 200
        requested = re.fullmatch(r'bytes=(\d*)-(\d*)', self.headers.get('Range', ''))
        if requested and (requested[1] or requested[2]):
            if requested[1]:
                start = int(requested[1])
                end = min(int(requested[2]), size - 1) if requested[2] else size - 1
            else:
                start = max(size - int(requested[2]), 0)
            if start >= size or start > end:
                self.send_response(416)
                self.send_header('Content-Range', f'bytes */{size}')
                self.send_header('Content-Length', '0')
                self.end_headers()
                return
            status = 206
        self.send_response(status)
        self.send_header('Content-Type', content_type)
        self.send_header('Accept-Ranges', 'bytes')
        self.send_header('Content-Length', str(end - start + 1))
        if status == 206:
            self.send_header('Content-Range', f'bytes {start}-{end}/{size}')
        self.end_headers()
        with path.open('rb') as stream:
            stream.seek(start)
            remaining = end - start + 1
            try:
                while remaining and (chunk := stream.read(min(CHUNK, remaining))):
                    self.wfile.write(chunk)
                    remaining -= len(chunk)
            except (BrokenPipeError, ConnectionResetError):
                pass

    def do_GET(self):
        if not self.allowed_host():
            return self.send_error(403)
        parts = urlsplit(self.path).path.strip('/').split('/')
        if parts == ['']:
            data = PAGE.read_bytes()
            self.send_response(200)
            self.send_header('Content-Type', 'text/html; charset=utf-8')
            self.send_header('Content-Length', str(len(data)))
            self.end_headers()
            return self.wfile.write(data)
        if parts == ['api', 'matches']:
            dirs = sorted((self.root / 'matches').iterdir(), key=lambda p: p.name)
            summaries = [match_summary(self.root, d) for d in dirs if d.is_dir()]
            return self.send_json(sorted(summaries, key=lambda m: m['date'] or '', reverse=True))
        if len(parts) >= 3 and not MATCH_ID.match(parts[2]):
            return self.send_error(404)
        if len(parts) == 3 and parts[:2] == ['api', 'match']:
            if not (self.root / 'matches' / parts[2]).is_dir():
                return self.send_error(404)
            return self.send_json(match_detail(self.root, parts[2], self.server.rosters))
        if len(parts) == 3 and parts[:2] == ['media', 'match']:
            video = self.root / 'matches' / parts[2] / 'match.mp4'
            return self.send_file(video, 'video/mp4') if video.is_file() else self.send_error(404)
        if len(parts) == 4 and parts[:2] == ['media', 'clip'] and CLIP_NAME.match(parts[3]):
            clip = self.root / 'outputs' / f'zoom-{parts[2]}' / parts[3]
            return self.send_file(clip, 'video/mp4') if clip.is_file() else self.send_error(404)
        if len(parts) == 4 and parts[:2] == ['api', 'match'] and parts[3] == 'scene3d':
            return self.send_json(scene3d_pages(self.root, parts[2]))
        if len(parts) == 4 and parts[:2] == ['media', 'scene3d'] and SCENE3D_NAME.match(parts[3]):
            page = self.root / 'outputs' / f'scene3d-{parts[2]}' / parts[3]
            return self.send_file(page, 'text/html; charset=utf-8') if page.is_file() else self.send_error(404)
        self.send_error(404)

    def notes_request(self):
        """Return the match dir for a same-origin JSON notes request, else reply with an error."""
        parts = urlsplit(self.path).path.strip('/').split('/')
        if not self.allowed_host() or self.headers.get('Sec-Fetch-Site', 'same-origin') not in ('same-origin', 'none'):
            self.send_error(403)
        elif len(parts) < 4 or parts[:2] != ['api', 'match'] or parts[3] != 'notes' or not MATCH_ID.match(parts[2]):
            self.send_error(404)
        elif not (self.root / 'matches' / parts[2]).is_dir():
            self.send_error(404)
        else:
            return self.root / 'matches' / parts[2], parts
        return None, parts

    def do_POST(self):
        match_dir, parts = self.notes_request()
        if match_dir is None:
            return None
        if len(parts) != 4 or self.headers.get('Content-Type', '').split(';')[0] != 'application/json':
            return self.send_error(415)
        length = int(self.headers.get('Content-Length') or 0)
        if not 0 < length <= MAX_BODY:
            return self.send_error(413)
        try:
            body = json.loads(self.rfile.read(length))
            note = validated_note(body if isinstance(body, dict) else {})
        except ValueError as error:
            return self.send_json({'error': str(error)}, 400)
        with notes_lock:
            notes = read_json(match_dir / 'notes.json', {'notes': []})['notes']
            notes.append(note)
            write_notes(match_dir, notes)
        return self.send_json(note, 201)

    def do_PATCH(self):
        match_dir, parts = self.notes_request()
        if match_dir is None:
            return None
        if len(parts) != 5:
            return self.send_error(404)
        if self.headers.get('Content-Type', '').split(';')[0] != 'application/json':
            return self.send_error(415)
        length = int(self.headers.get('Content-Length') or 0)
        if not 0 < length <= MAX_BODY:
            return self.send_error(413)
        try:
            body = json.loads(self.rfile.read(length))
            changes = validated_changes(body if isinstance(body, dict) else {})
        except ValueError as error:
            return self.send_json({'error': str(error)}, 400)
        with notes_lock:
            notes = read_json(match_dir / 'notes.json', {'notes': []})['notes']
            note = next((item for item in notes if item['id'] == parts[4]), None)
            if note is None:
                return self.send_error(404)
            try:
                if 'end_seconds' in changes:
                    if note['kind'] != SPAN_KIND:
                        raise ValueError('end_seconds is only for review spans')
                    if changes['end_seconds'] is not None:  # null reopens the span
                        changes['end_seconds'] = validated_end(changes['end_seconds'], note['source_seconds'])
                if (note['kind'] == SPAN_KIND) != (changes.get('kind', note['kind']) == SPAN_KIND):
                    raise ValueError('a review span keeps its kind')
            except ValueError as error:
                return self.send_json({'error': str(error)}, 400)
            note.update(changes)
            write_notes(match_dir, notes)
        return self.send_json(note)

    def do_DELETE(self):
        match_dir, parts = self.notes_request()
        if match_dir is None:
            return None
        if len(parts) != 5:
            return self.send_error(404)
        with notes_lock:
            notes = read_json(match_dir / 'notes.json', {'notes': []})['notes']
            kept = [note for note in notes if note['id'] != parts[4]]
            if len(kept) == len(notes):
                return self.send_error(404)
            write_notes(match_dir, kept)
        return self.send_json({'deleted': parts[4]})


def make_server(root: Path, rosters: Path, host: str, port: int) -> ThreadingHTTPServer:
    server = ThreadingHTTPServer((host, port), Handler)
    server.daemon_threads = True
    server.root, server.rosters = root, rosters
    server.allowed_hosts = {'127.0.0.1', 'localhost', host}
    return server


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--host', default='127.0.0.1')
    parser.add_argument('--port', type=int, default=8871)
    parser.add_argument('--rosters', type=Path, default=REPO / 'docs' / 'rosters')
    args = parser.parse_args()
    root = Path(os.environ['FUTBOL_DATA_DIR'])
    if not (root / 'matches').is_dir():
        raise SystemExit(f'No matches directory under {root}')
    server = make_server(root, args.rosters, args.host, args.port)
    print(f'http://{args.host}:{args.port}/', flush=True)
    server.serve_forever()


if __name__ == '__main__':
    main()
