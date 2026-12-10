import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
import kickoff_candidates as k

FPS = 2


def rows(lull_at=None):
    """Busy play at 0.8 m per sample, optionally with a lull and a formation before a restart."""
    t = np.arange(600) / FPS
    move, near, split = np.full(600, .8), np.zeros(600), np.full(600, .6)
    if lull_at is not None:
        move[lull_at - 40:lull_at + 8] = .1
        near[lull_at - 8:lull_at + 8] = 1
        split[lull_at - 8:lull_at + 8] = .95
    return np.column_stack([t, np.full(600, 10), near, split, move])


class Kickoffs(unittest.TestCase):
    def test_a_formation_after_a_lull_is_proposed_at_the_restart(self):
        data = rows(300)
        score, _ = k.score_series(data, FPS)
        picks = k.pick(data, score, 0, .1, FPS)
        self.assertEqual(len(picks), 1)
        self.assertLess(abs(data[picks[0], 0] - 150), 6)

    def test_continuous_play_is_not_proposed(self):
        data = rows()
        score, _ = k.score_series(data, FPS)
        self.assertEqual(k.pick(data, score, 0, .1, FPS), [])

    def test_windows_look_the_right_way(self):
        values = np.r_[np.zeros(5), np.ones(5)]
        self.assertEqual(k.window_means(values, 2, future=True)[3], 0)
        self.assertEqual(k.window_means(values, 2, future=True)[5], 1)
        self.assertEqual(k.window_means(values, 2, future=False)[5], 0)

    def test_split_quality_rewards_teams_on_opposite_sides(self):
        apart = [{'x': 5, 'b': 40}] * 4 + [{'x': 20, 'b': 200}] * 4
        mixed = [{'x': 5, 'b': 40}, {'x': 5, 'b': 200}] * 2 + [{'x': 20, 'b': 40}, {'x': 20, 'b': 200}] * 2
        self.assertEqual(k.split_quality(apart, 13), 1)
        self.assertLess(k.split_quality(mixed, 13), .7)


if __name__ == '__main__':
    unittest.main()
