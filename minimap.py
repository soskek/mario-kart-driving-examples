"""Minimap coordinates and the imitation model's prediction -> horizontal stick."""
from collections import deque
import math

import numpy as np


def fit(paths, horizon=22, sigma=2.0):
    """Tabulate kernel regression on the 144 x 164 minimap. One sample per 50 ms."""
    pairs = []
    for path in paths:  # Never pair the end of a run with the start of another.
        now, later = path[:-horizon], path[horizon:]
        length = np.linalg.norm(later - now, axis=1)
        keep = (length > 3) & (length < 12)
        pairs.append(np.column_stack((now[keep], later[keep])))
    samples = np.concatenate(pairs)
    p, q = samples[:, :2], samples[:, 2:]

    # For each grid point (x, y), sample i has weight wx[x, i] * wy[y, i].
    wx = np.exp(-0.5 * ((np.arange(144)[:, None] - p[:, 0]) / sigma) ** 2)
    wy = np.exp(-0.5 * ((np.arange(164)[:, None] - p[:, 1]) / sigma) ** 2)
    mass = wy @ wx.T
    total = np.stack([(wy * axis) @ wx.T for axis in q.T], axis=-1)
    return total / np.maximum(mass[..., None], 1e-12), mass, len(p)


def interpolate(grid, position):
    x, y = position
    i, j = int(x), int(y)
    u, v = x - i, y - j
    top = (1 - u) * grid[j, i] + u * grid[j, i + 1]
    bottom = (1 - u) * grid[j + 1, i] + u * grid[j + 1, i + 1]
    return (1 - v) * top + v * bottom


class Driver:
    def __init__(self, targets, mass):
        self.targets, self.mass = targets, mass
        self.positions = deque(maxlen=8)
        self.turns = deque(maxlen=8)

    def steer(self, position, net_lx):
        """The marker detector supplies an interior minimap point, or None."""
        if position is None or (self.positions and np.linalg.norm(position - self.positions[-1]) > 2):
            self.positions.clear()
            self.turns.clear()
            return net_lx

        self.positions.append(position)
        base = (net_lx - 128) / 128
        value = base
        if len(self.positions) == 8:
            history = np.array(self.positions)
            heading = history[-2:].mean(axis=0) - history[:2].mean(axis=0)
            goal = interpolate(self.targets, position) - position
            support = interpolate(self.mass, position)
            if np.linalg.norm(heading) > 0.55 and support > 0.08 and np.linalg.norm(goal) > 1.5:
                cross = heading[0] * goal[1] - heading[1] * goal[0]
                angle = math.atan2(cross, heading @ goal)
                # Allow for the effect of steering commands already sent.
                turn = 1.25 * (angle - 0.32 * float(np.mean(self.turns)))
                turn += 0.105 * math.tanh(7 * turn)
                value = 0.85 * min(1, max(-1, turn)) + 0.15 * base

        lx = int(np.clip(round(128 + 128 * value), 0, 255))
        self.turns.append((lx - 128) / 128)
        return lx
