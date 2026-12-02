#!/usr/bin/env python3
"""HL-003 fusion: rank key-play candidates with a tentative tag for owner correction.

Inputs: motion.json from play_motion.py and the match audio. Output candidates are
`unverified_candidates`; the tag only says which signal dominated, not what happened.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
import audio_candidates as ac

HOP = .5
TAGS = {'gol': 'posible gol', 'atajada': 'posible atajada', 'jugada': 'posible jugada'}


def robust_z(values: np.ndarray) -> np.ndarray:
    median = np.median(values)
    mad = np.median(np.abs(values - median)) * 1.4826 or 1e-9
    return (values - median) / mad


def smooth(values: np.ndarray, seconds: float) -> np.ndarray:
    width = max(1, int(round(seconds / HOP)))
    return np.convolve(values, np.ones(width) / width, mode='same')


def window_max(values: np.ndarray, seconds: float) -> np.ndarray:
    width = int(round(seconds / HOP))
    padded = np.pad(values, width, mode='edge')
    return np.max(np.lib.stride_tricks.sliding_window_view(padded, 2 * width + 1), axis=1)


def features(pitch, near, far, audio_db) -> dict:
    """Per-hop z-scores. Audio excess is over a 60 s rolling median."""
    n = min(len(pitch), len(audio_db))
    pitch, near, far, audio_db = (np.asarray(a[:n], float) for a in (pitch, near, far, audio_db))
    goal = np.maximum(robust_z(smooth(near, 2)), robust_z(smooth(far, 2)))
    audio = smooth(audio_db, 3)
    step = int(60 / HOP)
    anchors = np.arange(0, n, step)
    baseline = np.interp(np.arange(n), anchors, [np.median(audio[max(0, a - step):a + step]) for a in anchors])
    audio_z = window_max(robust_z(audio - baseline), 4)
    activity = smooth(pitch, 20)
    before = np.roll(activity, int(12 / HOP))   # mean over the 20 s ending ~2 s before
    after = np.roll(activity, -int(15 / HOP))   # mean over the 20 s starting ~5 s after
    lull = np.clip((before - after) / (before + 1e-6), 0, 1)
    return {'goal': goal, 'audio': audio_z, 'lull': lull}


def tag(goal: float, audio: float, lull: float) -> str:
    if goal >= 3 and (audio >= 3 or lull >= .4):
        return 'gol'
    if goal >= 3:
        return 'atajada'
    return 'jugada'


def pick(feat: dict, top: int, spacing: float, edge: float = 30) -> list[dict]:
    score = np.clip(feat['goal'], 0, 8) + np.clip(feat['audio'], 0, 8) + 4 * feat['lull']
    blocked = np.zeros(len(score), bool)
    margin = int(edge / HOP)
    blocked[:margin] = blocked[-margin:] = True
    gap = int(spacing / HOP)
    picked = []
    for i in np.argsort(-score, kind='stable'):
        if len(picked) >= top:
            break
        if blocked[i]:
            continue
        blocked[max(0, i - gap):i + gap + 1] = True
        g, a, l = (float(feat[k][i]) for k in ('goal', 'audio', 'lull'))
        kind = tag(g, a, l)
        picked.append({'source_seconds': round(i * HOP, 2), 'tentative': kind, 'label': TAGS[kind],
                       'score': round(float(score[i]), 2),
                       'signals': {'goal_z': round(g, 2), 'audio_z': round(a, 2), 'lull': round(l, 2)}})
    return sorted(picked, key=lambda c: c['source_seconds'])


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('video', type=Path)
    parser.add_argument('--motion', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--top', type=int, default=25)
    parser.add_argument('--spacing', type=float, default=25)
    args = parser.parse_args()
    if args.output.exists():
        raise SystemExit(f'Refusing to overwrite {args.output}')
    start = time.monotonic()
    motion = json.loads(args.motion.read_text())
    samples = motion['samples']
    pitch, near, far = ([s[k] for s in samples] for k in ('pitch', 'near_goal', 'far_goal'))
    # Motion sample k compares frames k and k+1, i.e. it describes time (k+1)*HOP.
    pad = [0.0]
    audio = ac.band_energy_db(ac.decode_mono(args.video), HOP)
    feat = features(pad + pitch, pad + near, pad + far, audio)
    candidates = pick(feat, args.top, args.spacing)
    args.output.write_text(json.dumps({
        'status': 'unverified_candidates', 'source': args.video.name,
        'source_sha256': motion['source_sha256'],
        'method': {'hop_seconds': HOP, 'top': args.top, 'spacing_seconds': args.spacing,
                   'score': 'clip(goal_z,0,8)+clip(audio_z,0,8)+4*lull',
                   'tags': 'gol: goal_z>=3 and (audio_z>=3 or lull>=.4); atajada: goal_z>=3; else jugada',
                   'tuned_on': 'this match only; not a holdout'},
        'elapsed_seconds': round(time.monotonic() - start, 2),
        'candidates': candidates}, indent=2, ensure_ascii=False) + '\n')
    counts = {k: sum(c['tentative'] == k for c in candidates) for k in TAGS}
    print(f'{len(candidates)} candidates {counts} -> {args.output}')


if __name__ == '__main__':
    main()
