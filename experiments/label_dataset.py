#!/usr/bin/env python3
"""HL-004: turn owner notes into a reusable label set and per-hop window labels.

Labels are owner judgements in source seconds of match.mp4. Inside a closed review
span (kind `tramo`) every goal and save is marked, so unmarked time is negative.
"""
from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

import numpy as np

HOP = .5
POSITIVE_SECONDS = 3.0
NEGATIVE_GAP_SECONDS = 10.0
CLASSES = {'goal': ('gol', 'gol_blanco', 'gol_negro'), 'save': ('atajada',)}
SPAN = 'tramo'
MINIMUM = {'matches_with_spans': 2, 'review_minutes': 20.0, 'goal_marks': 10}


def read_notes(match_dir: Path) -> list[dict]:
    path = match_dir / 'notes.json'
    return json.loads(path.read_text())['notes'] if path.exists() else []


def closed_spans(notes: list[dict]) -> list[tuple[float, float]]:
    return sorted((n['source_seconds'], n['end_seconds']) for n in notes
                  if n['kind'] == SPAN and n.get('end_seconds') is not None
                  and n['end_seconds'] > n['source_seconds'])


def events(notes: list[dict], cls: str) -> list[float]:
    return sorted(n['source_seconds'] for n in notes if n['kind'] in CLASSES[cls])


def proposal_negatives(notes: list[dict]) -> list[float]:
    """Machine proposals the owner rejected. Biased toward what the proposer finds."""
    return sorted(n['candidate_seconds'] for n in notes
                  if n['kind'] == 'nada' and n.get('candidate_seconds') is not None)


def window_labels(duration: float, notes: list[dict], cls: str) -> np.ndarray:
    """Per-hop labels: 1 positive, 0 negative, -1 ignored."""
    t = np.arange(int(duration / HOP)) * HOP
    labels = np.full(len(t), -1, np.int8)
    marks = np.array(events(notes, cls))
    near = np.min(np.abs(t[:, None] - marks[None, :]), axis=1) if len(marks) else np.full(len(t), np.inf)
    for start, end in closed_spans(notes):
        labels[(t >= start) & (t <= end) & (near > NEGATIVE_GAP_SECONDS)] = 0
    for s in proposal_negatives(notes):
        labels[(np.abs(t - s) <= POSITIVE_SECONDS) & (near > NEGATIVE_GAP_SECONDS)] = 0
    labels[near <= POSITIVE_SECONDS] = 1
    return labels


def summary(matches: dict[str, list[dict]]) -> dict:
    with_spans = [m for m, notes in matches.items() if closed_spans(notes)]
    minutes = sum(e - s for notes in matches.values() for s, e in closed_spans(notes)) / 60
    goals = sum(len(events(notes, 'goal')) for notes in matches.values())
    saves = sum(len(events(notes, 'save')) for notes in matches.values())
    counts = {'matches_with_notes': len(matches), 'matches_with_spans': len(with_spans),
              'review_minutes': round(minutes, 1), 'goal_marks': goals, 'save_marks': saves,
              'proposal_negatives': sum(len(proposal_negatives(n)) for n in matches.values())}
    counts['enough_to_train'] = all(counts[k] >= v for k, v in MINIMUM.items())
    return counts


def load_all(root: Path) -> dict[str, list[dict]]:
    out = {}
    for match_dir in sorted((root / 'matches').iterdir()):
        notes = read_notes(match_dir) if match_dir.is_dir() else []
        if notes:
            out[match_dir.name] = notes
    return out


def source_identity(match_dir: Path) -> dict:
    """match.mp4 hash and page title when the archive recorded them."""
    def load(name):
        path = match_dir / name
        return json.loads(path.read_text()) if path.exists() else {}
    files = load('preservation.json').get('files') or []
    sha = next((f.get('sha256') for f in files if isinstance(f, dict) and f.get('file') == 'match.mp4'), None)
    return {'match_sha256': sha, 'title': load('page-metadata.json').get('title')}


def export(root: Path, output: Path) -> dict:
    matches = load_all(root)
    rows = []
    for match_id, notes in matches.items():
        for n in notes:
            if n['kind'] == SPAN or n['kind'] in CLASSES['goal'] + CLASSES['save'] + ('jugada', 'nada'):
                rows.append({'match': match_id, 'kind': n['kind'], 'source_seconds': n['source_seconds'],
                             'end_seconds': n.get('end_seconds'), 'candidate_seconds': n.get('candidate_seconds'),
                             'players': n.get('players', []), 'note_id': n['id'], 'created_unix': n.get('created_unix')})
    manifest = {'schema': 'futbol-beelup-labels/1', 'created_unix': int(time.time()),
                'rules': {'hop_seconds': HOP, 'positive_within_seconds': POSITIVE_SECONDS,
                          'negative_beyond_seconds': NEGATIVE_GAP_SECONDS, 'classes': CLASSES,
                          'exhaustive_inside_span': ['goal', 'save'], 'minimum': MINIMUM},
                'matches': {m: source_identity(root / 'matches' / m) for m in matches},
                'counts': summary(matches)}
    output.mkdir(parents=True, exist_ok=True)
    stamp = time.strftime('%Y%m%d-%H%M%S')
    (output / f'labels-{stamp}.jsonl').write_text(''.join(json.dumps(r, ensure_ascii=False) + '\n' for r in rows))
    (output / f'labels-{stamp}.manifest.json').write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + '\n')
    return manifest


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--data-root', type=Path, required=True)
    parser.add_argument('--output', type=Path, help='default: <data-root>/outputs/labels')
    args = parser.parse_args()
    manifest = export(args.data_root, args.output or args.data_root / 'outputs' / 'labels')
    print(json.dumps(manifest['counts'], ensure_ascii=False))


if __name__ == '__main__':
    main()
