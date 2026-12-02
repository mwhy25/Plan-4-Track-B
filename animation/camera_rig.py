"""High-energy camera splines, focal-length lens jumps, and impact shake."""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

from animation.snappy_kinematics import FramePoseState


@dataclass(frozen=True)
class CameraState:
    """Orthonormal camera basis and vertical half-FOV tangent for Pass 1 raymarching."""

    pos: np.ndarray
    target: np.ndarray
    forward: np.ndarray
    right: np.ndarray
    up: np.ndarray
    fov_tan: float


def _normalize(v: np.ndarray) -> np.ndarray:
    norm = float(np.linalg.norm(v))
    return v / max(norm, 1e-6)


def _impact_shake(frame_idx: int, impact_frames: tuple[int, ...]) -> np.ndarray:
    """Damped sinusoidal micro-shake triggered on impact_frames."""
    offset = np.zeros(3, dtype=np.float64)
    for imp in impact_frames:
        dt = frame_idx - imp
        if 0 <= dt <= 8:
            amp = 0.08 * math.exp(-dt * 0.45)
            offset[0] += math.sin(dt * 3.1) * amp
            offset[1] += math.cos(dt * 4.2) * amp
    return offset


def evaluate_camera(pose: FramePoseState) -> CameraState:
    """Compute camera transform and FOV tangent for the current shot and frame."""
    sid = pose.shot.shot_id
    t = pose.local_t
    hx, hy, hz = pose.hero_center
    cx, cy, cz = pose.comp_center

    roll_deg = 0.0
    pos = np.array([hx, hy + 1.0, hz - 4.0], dtype=np.float64)
    target = np.array([hx, hy + 0.3, hz], dtype=np.float64)

    if sid == "0010":
        pos = np.array([hx + 4.5 * (1.0 - t), 9.5 - 6.8 * t, hz - 7.5 + 3.5 * t], dtype=np.float64)
        target = np.array([hx, hy + 0.1, hz + 1.5], dtype=np.float64)
    elif sid == "0020":
        pos = np.array([hx + 0.75, 0.36, hz + 2.4], dtype=np.float64)
        target = np.array([hx, 0.45, hz + 0.2], dtype=np.float64)
    elif sid == "0030":
        whip = max(0.0, (t - 0.84) / 0.16) ** 2
        pos = np.array([hx + 4.2, 1.15, hz + 0.2], dtype=np.float64)
        target = np.array([hx - whip * 4.0, 1.1 + whip * 4.5, hz + whip * 3.0], dtype=np.float64)
    elif sid == "0040":
        roll_deg = 18.0 * (1.0 - min(1.0, t * 1.4))
        pos = np.array([hx - 1.2 + 0.8 * t, 4.8 - 3.2 * t, hz - 3.2], dtype=np.float64)
        target = np.array([-3.0 * (1.0 - t) + hx * t, 4.5 * (1.0 - t) + (hy + 0.3) * t, hz + 4.0 * (1.0 - t)], dtype=np.float64)
    elif sid == "0050":
        pos = np.array([hx - 0.75, hy + 0.55, hz - 1.85 + 0.35 * t], dtype=np.float64)
        target = np.array([0.0, 3.6, 14.0], dtype=np.float64)
    elif sid == "0060":
        ang = math.pi * t
        radius = 3.2 - 1.1 * t
        pos = np.array([hx + math.sin(ang) * radius, hy + 0.45, hz - math.cos(ang) * radius], dtype=np.float64)
        target = np.array([hx, hy + 0.38, hz], dtype=np.float64)
    elif sid == "0070":
        pos = np.array([hx, hy + 0.80, hz + 1.98], dtype=np.float64)
        target = np.array([hx, hy + 0.79, hz], dtype=np.float64)
    elif sid == "0080":
        rot = t * math.pi * 0.45
        pos = np.array([math.sin(rot) * 0.35, 8.2, math.cos(rot) * 0.35], dtype=np.float64)
        target = np.array([0.0, 0.2, 0.0], dtype=np.float64)
        roll_deg = t * 55.0
    elif sid == "0090":
        pos = np.array([1.45 - 2.10 * t, 1.75 - 0.25 * t, -4.35 + 0.45 * t], dtype=np.float64)
        target = np.array([0.25 - 1.10 * t, 1.10, 2.05], dtype=np.float64)
    elif sid == "0100":
        pos = np.array([0.0, 1.55, hz - 4.2 + 1.8 * t], dtype=np.float64)
        target = np.array([0.0, 1.75, hz + 8.0], dtype=np.float64)
    elif sid == "0110":
        pos = np.array([0.0, 1.15, hz - 2.3], dtype=np.float64)
        target = np.array([0.0, 1.45, 18.0], dtype=np.float64)
    elif sid == "0120":
        pos = np.array([0.85, 0.65, 21.4], dtype=np.float64)
        target = np.array([hx, hy + 0.65, hz], dtype=np.float64)
    elif sid == "0130":
        ang = -0.8 + 1.5 * t
        pos = np.array([hx + math.sin(ang) * 4.8, hy + 2.2, hz - math.cos(ang) * 4.8], dtype=np.float64)
        target = np.array([hx + 0.4, hy + 0.3, hz + 0.5], dtype=np.float64)
    elif sid == "0140":
        pos = np.array([hx - 0.95, hy + 0.18, hz - 3.95], dtype=np.float64)
        target = np.array([(hx + cx) * 0.5, (hy + cy) * 0.5 + 0.28, (hz + cz) * 0.5], dtype=np.float64)
    elif sid == "0150":
        mid = np.array([(hx + cx) * 0.5, hy + 0.45, (hz + cz) * 0.5], dtype=np.float64)
        pos = mid + np.array([0.0, 0.05, 3.1 + 0.5 * t], dtype=np.float64)
        target = mid
    elif sid == "0160":
        mid = np.array([(hx + cx) * 0.5, hy + 0.4, (hz + cz) * 0.5], dtype=np.float64)
        pos = mid + np.array([-2.8 * t, 1.2 + 9.5 * (t ** 1.3), 3.6 + 11.0 * t], dtype=np.float64)
        target = mid + np.array([0.0, 0.4 * t, 0.0], dtype=np.float64)

    shake = _impact_shake(pose.frame_idx, pose.shot.impact_frames)
    pos = pos + shake
    target = target + shake * 0.5

    forward = _normalize(target - pos)
    world_up = np.array([0.0, 1.0, 0.0], dtype=np.float64)
    if abs(float(np.dot(forward, world_up))) > 0.995:
        world_up = np.array([0.0, 0.0, 1.0], dtype=np.float64)

    right = _normalize(np.cross(forward, world_up))
    up = _normalize(np.cross(right, forward))

    if abs(roll_deg) > 1e-4:
        rad = math.radians(roll_deg)
        c, s = math.cos(rad), math.sin(rad)
        right_rot = right * c + up * s
        up_rot = -right * s + up * c
        right, up = _normalize(right_rot), _normalize(up_rot)

    # 35mm full-frame vertical FOV (24mm sensor height)
    fov_tan = 12.0 / max(pose.shot.lens_mm, 8.0)

    return CameraState(
        pos=pos.astype(np.float32),
        target=target.astype(np.float32),
        forward=forward.astype(np.float32),
        right=right.astype(np.float32),
        up=up.astype(np.float32),
        fov_tan=float(fov_tan),
    )
