#!/usr/bin/env python3
"""Propose kickoffs from match_analysis blobs: a formation at the center spot, then a restart.

A kickoff has a player at the center spot, the teams split by shirt brightness on either side
of the halfway line, and calm before play restarts. Output is unverified, and each proposal
after the first is only a goal candidate.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

CENTER_RADIUS_M = 1.5
MIN_PLAYERS = 6
MIN_HOLD_SECONDS = 4.
CALM_M = .4
MIN_SPLIT = .8
BEFORE_SECONDS = 15.
AFTER_SECONDS = 5.
SPACING_SECONDS = 25.


def read_samples(path):
    with Path(path).open() as stream:
        return [json.loads(line) for line in stream]


def split_quality(blobs, center_x):
    """How well a brightness threshold puts the teams on opposite sides of the halfway line."""
    if len(blobs) < MIN_PLAYERS:
        return 0.
    bright = np.array([blob['b'] for blob in blobs])
    left = np.array([blob['x'] < center_x for blob in blobs])
    threshold = (np.percentile(bright, 25) + np.percentile(bright, 75)) / 2
    light = bright > threshold
    agree = float(np.mean(light == left))
    return max(agree, 1 - agree)


def motion(previous, blobs, limit=6.):
    """Median distance from each blob to its nearest blob in the previous sample."""
    if not previous or not blobs:
        return limit
    old = np.array([[blob['x'], blob['y']] for blob in previous])
    new = np.array([[blob['x'], blob['y']] for blob in blobs])
    distance = np.linalg.norm(new[:, None] - old[None], axis=2).min(axis=1)
    return float(min(np.median(distance), limit))


def features(samples, length, axis_y):
    center = (length / 2, axis_y)
    rows = []
    previous = []
    for sample in samples:
        blobs = sample['blobs']
        near = sum(np.hypot(blob['x'] - center[0], blob['y'] - center[1]) < CENTER_RADIUS_M for blob in blobs)
        rows.append((sample['t'], len(blobs), near, split_quality(blobs, center[0]), motion(previous, blobs)))
        previous = blobs
    return np.array(rows)


def window_means(values, width, future):
    """Mean of the next or the previous `width` samples, excluding nothing else."""
    total = np.r_[0, np.cumsum(values)]
    n = len(values)
    index = np.arange(n)
    if future:
        end = np.minimum(n, index + width)
        return (total[end] - total[index]) / np.maximum(1, end - index)
    start = np.maximum(0, index - width)
    return (total[index] - total[start]) / np.maximum(1, index - start)


def score_series(rows, fps):
    """A held, calm formation after a lull in play and before motion picks up again."""
    _, count, near, split, move = rows.T
    hold = max(1, int(MIN_HOLD_SECONDS * fps))
    formation = ((near >= 1) & (count >= MIN_PLAYERS) & (split >= MIN_SPLIT) & (move < CALM_M)).astype(float)
    held = np.convolve(formation, np.ones(hold) / hold, mode='same')
    typical = np.median(move) + .01
    before = window_means(move, int(BEFORE_SECONDS * fps), future=False)
    after = window_means(move, int(AFTER_SECONDS * fps), future=True)
    return held * np.clip(after / typical, 0, 3) * np.clip(1.5 - before / typical, 0, 1.5), held


def pick(rows, score, start, threshold, fps):
    spacing = int(SPACING_SECONDS * fps)
    blocked = rows[:, 0] < start - 5
    picks = []
    for index in np.argsort(score)[::-1]:
        if score[index] < threshold:
            break
        if blocked[index]:
            continue
        blocked[max(0, index - spacing):index + spacing + 1] = True
        picks.append(int(index))
    return sorted(picks)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('blobs', type=Path)
    parser.add_argument('--fit', type=Path, required=True)
    parser.add_argument('--start', type=float, required=True, help='Owner-reported start of play, source seconds')
    parser.add_argument('--threshold', type=float, default=.1)
    parser.add_argument('--fps', type=float, default=2)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    fit = json.loads(args.fit.read_text())
    params = fit['variants'][fit['selected']]['params']
    rows = features(read_samples(args.blobs), params['L'], params['g'])
    score, held = score_series(rows, args.fps)
    picks = pick(rows, score, args.start, args.threshold, args.fps)
    window = (rows[:, 0] > args.start - 60) & (rows[:, 0] < args.start + 60)
    control = rows[window][np.argmax(score[window])]
    print(f'control near start: best score {score[window].max():.2f} at {control[0]:.1f} s, reported start {args.start:.0f} s')
    print(f'score percentiles 50/90/99/99.9: {np.round(np.percentile(score, [50, 90, 99, 99.9]), 2).tolist()}')
    kickoffs = [{'source_seconds': float(rows[i, 0]), 'score': round(float(score[i]), 3), 'players': int(rows[i, 1]),
                 'near_center': int(rows[i, 2]), 'split': round(float(rows[i, 3]), 2),
                 'is_start': bool(abs(rows[i, 0] - args.start) < 15)} for i in picks]
    args.output.write_text(json.dumps({'status': 'unverified_candidates', 'start': args.start, 'threshold': args.threshold,
                                       'kickoffs': kickoffs}, indent=2) + '\n')
    print(len(kickoffs), 'proposals:', ' '.join(f"{int(k['source_seconds'] // 60)}:{int(k['source_seconds'] % 60):02d}({k['score']:.2f})" for k in kickoffs))


if __name__ == '__main__':
    main()
