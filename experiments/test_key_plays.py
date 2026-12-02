import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
import key_plays as kp


def synthetic(n=2400):
    rng = np.random.default_rng(0)
    pitch = .05 + .005 * rng.random(n)
    near = .01 + .002 * rng.random(n)
    far = .01 + .002 * rng.random(n)
    audio = -40 + rng.random(n)
    return pitch, near, far, audio


def test_goal_zone_burst_with_shout_is_tagged_gol():
    pitch, near, far, audio = synthetic()
    near[1000:1006] = .3
    audio[1000:1008] = -20
    cands = kp.pick(kp.features(pitch, near, far, audio), top=5, spacing=25)
    hit = [c for c in cands if abs(c['source_seconds'] - 501) <= 4]
    assert hit and hit[0]['tentative'] == 'gol'


def test_goal_zone_burst_alone_is_atajada():
    pitch, near, far, audio = synthetic()
    far[1500:1506] = .3
    cands = kp.pick(kp.features(pitch, near, far, audio), top=3, spacing=25)
    hit = [c for c in cands if abs(c['source_seconds'] - 751) <= 4]
    assert hit and hit[0]['tentative'] == 'atajada'


def test_spacing_edges_and_determinism():
    feat = kp.features(*synthetic())
    first = kp.pick(feat, top=20, spacing=25)
    assert first == kp.pick(feat, top=20, spacing=25)
    times = [c['source_seconds'] for c in first]
    assert all(b - a > 25 for a, b in zip(times, times[1:]))
    assert min(times) >= 30 and max(times) <= 2400 * .5 - 30
