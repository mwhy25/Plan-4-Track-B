"""Deterministic angular spark, mote, petal shard, and starburst trajectories in numpy."""

from __future__ import annotations

import numpy as np


def radial_sparks(
    count: int,
    elapsed_frames: float,
    seed: int = 42,
    speed: float = 0.042,
) -> np.ndarray:
    """Return (N, 4) array of normalized (x, y, angle_rad, length) radial spark shards."""
    if elapsed_frames < 0.0 or elapsed_frames > 16.0:
        return np.zeros((0, 4), dtype=np.float32)

    rng = np.random.default_rng(seed)
    angles = np.linspace(0.0, 2.0 * np.pi, count, endpoint=False) + rng.uniform(-0.18, 0.18, count)
    speeds = speed * rng.uniform(0.75, 1.35, count)
    radii = 0.05 + speeds * elapsed_frames
    xs = 0.5 + np.cos(angles) * radii
    ys = 0.5 + np.sin(angles) * radii
    lengths = (0.045 + 0.03 * rng.random(count)) * max(0.0, 1.0 - elapsed_frames / 16.0)
    return np.stack([xs, ys, angles, lengths], axis=-1).astype(np.float32)


def drifting_shards(
    count: int,
    t: float,
    seed: int,
    vx: float,
    vy: float,
) -> np.ndarray:
    """Return (N, 4) array of wrapping normalized (x, y, angle_rad, size) angular shards."""
    rng = np.random.default_rng(seed)
    x0 = rng.uniform(0.0, 1.0, count)
    y0 = rng.uniform(0.0, 1.0, count)
    sizes = rng.uniform(0.015, 0.042, count)
    angles = rng.uniform(-0.5, 0.5, count) + float(np.arctan2(vy, vx))
    xs = np.mod(x0 + vx * t, 1.2) - 0.1
    ys = np.mod(y0 + vy * t, 1.2) - 0.1
    return np.stack([xs, ys, angles, sizes], axis=-1).astype(np.float32)


def sky_starbursts(elapsed_frames: float, count: int = 9, seed: int = 99) -> np.ndarray:
    """Return (N, 3) normalized (x, y, radius) 4-point graphic sky stars for Shot 0160."""
    if elapsed_frames < 0.0:
        return np.zeros((0, 3), dtype=np.float32)

    rng = np.random.default_rng(seed)
    xs = rng.uniform(0.12, 0.88, count)
    ys = rng.uniform(0.08, 0.34, count)
    delays = rng.uniform(0.0, 12.0, count)
    max_r = rng.uniform(0.018, 0.042, count)
    growth = np.clip((elapsed_frames - delays) / 8.0, 0.0, 1.0)
    radii = max_r * growth
    mask = radii > 0.001
    return np.stack([xs[mask], ys[mask], radii[mask]], axis=-1).astype(np.float32)
