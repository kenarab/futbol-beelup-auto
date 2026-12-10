#!/usr/bin/env python3
"""HL-004 baseline: learn goal/save moments from owner labels, leave-one-match-out.

Features are audio shout-band context only (every camera has audio). The point is to
check the label pipeline end to end and to beat an audio-only z-score on held-out
matches; it is not a video model.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
import label_dataset as ld

HOP = ld.HOP
OFFSETS = np.arange(-10, 10.5, 1.0)   # seconds around the hop
SPACING = 25.0
HIT_SECONDS = 5.0


def audio_energy(root: Path, match_id: str) -> np.ndarray:
    """Per-hop band energy, cached once per match under outputs/features-<id>/."""
    cache = root / 'outputs' / f'features-{match_id}' / 'audio-band-0.5s.npy'
    if cache.exists():
        return np.load(cache)
    import audio_candidates as ac
    energy = ac.band_energy_db(ac.decode_mono(root / 'matches' / match_id / 'match.mp4'), HOP).astype(np.float32)
    cache.parent.mkdir(parents=True, exist_ok=True)
    np.save(cache, energy)
    return energy


def rolling_excess(energy: np.ndarray, seconds: float = 60) -> np.ndarray:
    step = int(seconds / HOP)
    anchors = np.arange(0, len(energy), step)
    base = np.interp(np.arange(len(energy)), anchors,
                     [np.median(energy[max(0, a - step):a + step]) for a in anchors])
    excess = energy - base
    mad = np.median(np.abs(excess - np.median(excess))) * 1.4826 or 1e-6
    return (excess - np.median(excess)) / mad


def features(energy: np.ndarray) -> np.ndarray:
    z = np.convolve(rolling_excess(energy), np.ones(4) / 4, mode='same')
    shifts = [np.roll(z, -int(o / HOP)) for o in OFFSETS]
    stack = np.stack(shifts, axis=1)
    return np.concatenate([stack, stack.max(1, keepdims=True), stack.mean(1, keepdims=True)], axis=1)


def baseline_score(energy: np.ndarray) -> np.ndarray:
    return np.convolve(rolling_excess(energy), np.ones(6) / 6, mode='same')


def fit_logistic(x: np.ndarray, y: np.ndarray, steps: int = 400, l2: float = 1e-2, rate: float = .5):
    mean, std = x.mean(0), x.std(0) + 1e-6
    xs = (x - mean) / std
    weight = np.where(y == 1, .5 / max(1, (y == 1).sum()), .5 / max(1, (y == 0).sum()))
    w, b = np.zeros(x.shape[1]), 0.0
    for _ in range(steps):
        p = 1 / (1 + np.exp(-(xs @ w + b)))
        g = weight * (p - y)
        w -= rate * (xs.T @ g + l2 * w)
        b -= rate * g.sum()
    return lambda z: ((z - mean) / std) @ w + b


def peaks(score: np.ndarray, top: int, valid: np.ndarray) -> list[float]:
    blocked = ~valid.copy()
    gap = int(SPACING / HOP)
    out = []
    for i in np.argsort(-score, kind='stable'):
        if len(out) >= top:
            break
        if blocked[i]:
            continue
        blocked[max(0, i - gap):i + gap + 1] = True
        out.append(i * HOP)
    return out


def evaluate(detections: list[float], truth: list[float]) -> dict:
    hit = [any(abs(d - t) <= HIT_SECONDS for d in detections) for t in truth]
    correct = sum(any(abs(d - t) <= HIT_SECONDS for t in truth) for d in detections)
    return {'events': len(truth), 'detections': len(detections), 'recall': round(sum(hit) / len(truth), 3) if truth else None,
            'precision': round(correct / len(detections), 3) if detections else None}


def leave_one_out(data: dict[str, dict], cls: str) -> list[dict]:
    """data[match] = {'x', 'labels', 'energy', 'spans', 'events'}; held-out match never in training."""
    results = []
    for held in data:
        spans = data[held]['spans']
        if not spans:
            continue
        train = [m for m in data if m != held]
        mask = [data[m]['labels'] >= 0 for m in train]
        if not train or not any(m.any() for m in mask):
            continue
        x = np.concatenate([data[m]['x'][k] for m, k in zip(train, mask)])
        y = np.concatenate([data[m]['labels'][k] for m, k in zip(train, mask)]).astype(float)
        if y.min() == y.max():
            continue
        model = fit_logistic(x, y)
        t = np.arange(len(data[held]['labels'])) * HOP
        valid = np.zeros(len(t), bool)
        for s, e in spans:
            valid |= (t >= s) & (t <= e)
        truth = [e for e in data[held]['events'] if valid[min(len(t) - 1, int(e / HOP))]]
        top = max(1, 2 * len(truth))
        results.append({'held_out': held, 'trained_on': train, 'class': cls,
                        'review_minutes': round(sum(e - s for s, e in spans) / 60, 1),
                        'model': evaluate(peaks(model(data[held]['x']), top, valid), truth),
                        'audio_baseline': evaluate(peaks(baseline_score(data[held]['energy']), top, valid), truth)})
    return results


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--data-root', type=Path, required=True)
    parser.add_argument('--output', type=Path, help='default: <data-root>/outputs/labels/train-<stamp>.json')
    args = parser.parse_args()
    start = time.monotonic()
    matches = ld.load_all(args.data_root)
    counts = ld.summary(matches)
    report = {'schema': 'futbol-beelup-train/1', 'counts': counts, 'minimum': ld.MINIMUM}
    if not counts['enough_to_train']:
        report['status'] = 'insufficient_labels'
    else:
        report['status'] = 'evaluated_leave_one_match_out'
        report['results'] = []
        for cls in ld.CLASSES:
            data = {}
            for m, notes in matches.items():
                energy = audio_energy(args.data_root, m)
                data[m] = {'energy': energy, 'x': features(energy),
                           'labels': ld.window_labels(len(energy) * HOP, notes, cls),
                           'spans': ld.closed_spans(notes), 'events': ld.events(notes, cls)}
            report['results'] += leave_one_out(data, cls)
    report['elapsed_seconds'] = round(time.monotonic() - start, 2)
    output = args.output or args.data_root / 'outputs' / 'labels' / f"train-{time.strftime('%Y%m%d-%H%M%S')}.json"
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, indent=2, ensure_ascii=False) + '\n')
    print(json.dumps({k: report[k] for k in ('status', 'counts')}, ensure_ascii=False), '->', output)


if __name__ == '__main__':
    main()
