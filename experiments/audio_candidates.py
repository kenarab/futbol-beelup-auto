#!/usr/bin/env python3
"""Rank match moments by audio energy, as unverified review candidates."""
from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
from pathlib import Path

import numpy as np

RATE = 8000
SHOUT_BAND_HZ = (300, 3000)


def decode_mono(video: Path) -> np.ndarray:
    command = ['ffmpeg', '-v', 'error', '-i', str(video), '-map', '0:a:0', '-ac', '1',
               '-ar', str(RATE), '-f', 'f32le', '-']
    raw = subprocess.run(command, check=True, stdout=subprocess.PIPE).stdout
    return np.frombuffer(raw, dtype=np.float32)


def band_energy_db(samples: np.ndarray, hop_seconds: float = .5) -> np.ndarray:
    """Return per-hop shout-band energy, in dB relative to full scale."""
    hop = int(RATE * hop_seconds)
    count = len(samples) // hop
    frames = samples[:count * hop].reshape(count, hop) * np.hanning(hop)
    spectrum = np.abs(np.fft.rfft(frames, axis=1)) ** 2
    freqs = np.fft.rfftfreq(hop, 1 / RATE)
    band = (freqs >= SHOUT_BAND_HZ[0]) & (freqs <= SHOUT_BAND_HZ[1])
    return 10 * np.log10(spectrum[:, band].sum(axis=1) / hop + 1e-12)


def pick_candidates(energy: np.ndarray, hop_seconds: float, smooth_seconds: float,
                    baseline_seconds: float, spacing_seconds: float, top: int) -> list[dict]:
    """Pick spaced peaks of sustained energy above a rolling median baseline."""
    width = max(1, int(smooth_seconds / hop_seconds))
    smooth = np.convolve(energy, np.ones(width) / width, mode='same')
    step = max(1, int(baseline_seconds / hop_seconds))
    anchors = np.arange(0, len(smooth), step)
    medians = [np.median(smooth[max(0, a - step):a + step]) for a in anchors]
    baseline = np.interp(np.arange(len(smooth)), anchors, medians)
    excess = smooth - baseline
    picked: list[dict] = []
    spacing = int(spacing_seconds / hop_seconds)
    blocked = np.zeros(len(excess), dtype=bool)
    # Smoothing and the rolling baseline are unreliable at the file edges.
    blocked[:width] = blocked[-width:] = True
    for index in np.argsort(excess)[::-1]:
        if len(picked) >= top or excess[index] <= 0:
            break
        if blocked[index]:
            continue
        blocked[max(0, index - spacing):index + spacing + 1] = True
        picked.append({'source_seconds': round(float(index * hop_seconds), 2),
                       'excess_db': round(float(excess[index]), 2),
                       'level_db': round(float(smooth[index]), 2)})
    return sorted(picked, key=lambda item: item['source_seconds'])


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('video', type=Path)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--top', type=int, default=40)
    parser.add_argument('--smooth', type=float, default=3)
    parser.add_argument('--baseline', type=float, default=60)
    parser.add_argument('--spacing', type=float, default=25)
    args = parser.parse_args()
    if args.output.exists():
        raise SystemExit(f'Refusing to overwrite {args.output}')
    hop = .5
    energy = band_energy_db(decode_mono(args.video), hop)
    digest = hashlib.sha256()
    with args.video.open('rb') as stream:
        while chunk := stream.read(1 << 20):
            digest.update(chunk)
    candidates = pick_candidates(energy, hop, args.smooth, args.baseline, args.spacing, args.top)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps({
        'status': 'unverified_candidates',
        'source': args.video.name,
        'source_sha256': digest.hexdigest(),
        'method': {'signal': 'audio band energy', 'band_hz': SHOUT_BAND_HZ, 'hop_seconds': hop,
                   'smooth_seconds': args.smooth, 'baseline_seconds': args.baseline,
                   'spacing_seconds': args.spacing, 'top': args.top},
        'candidates': candidates,
    }, indent=2) + '\n')
    print(f'{len(candidates)} candidates -> {args.output}')


if __name__ == '__main__':
    main()
