"""Snappy 12fps/24fps character kinematics and std140 bone matrix builder."""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

from config.shots_manifest import SHOTS, ShotSpec, shot_for_frame


SCENE_ID_BY_SHOT: dict[str, int] = {
    "0010": 0,
    "0020": 0,
    "0030": 0,
    "0040": 0,
    "0050": 1,
    "0060": 1,
    "0070": 2,
    "0080": 2,
    "0090": 2,
    "0100": 3,
    "0110": 3,
    "0120": 3,
    "0130": 4,
    "0140": 4,
    "0150": 4,
    "0160": 4,
}


@dataclass(frozen=True)
class FramePoseState:
    """Per-frame kinematic state ready for GLSL UBO and uniform upload."""

    frame_idx: int
    shot: ShotSpec
    scene_id: int
    local_t: float
    snappy_t: float
    hero_center: tuple[float, float, float]
    comp_center: tuple[float, float, float]
    hero_inv_bones: np.ndarray  # shape (8, 4, 4), column-major float32 for GLSL std140
    comp_inv_bones: np.ndarray  # shape (8, 4, 4), column-major float32 for GLSL std140
    lever_angle: float
    door_open: float
    eye_blink: float


def quantize_time(shot: ShotSpec, global_frame: int, local_t: float) -> float:
    """Hold poses on 2s (12 fps) when shot.cadence_fps == 12; full 24 fps otherwise."""
    if shot.cadence_fps == 12:
        local_idx = global_frame - shot.start_frame
        held_idx = (local_idx // 2) * 2
        return min(1.0, held_idx / max(1, shot.frame_count - 1))
    return local_t


def overshoot_ease(t: float, amount: float = 0.14) -> float:
    """Snappy anticipation/overshoot curve peaking slightly past 1.0 before settling."""
    t = max(0.0, min(1.0, t))
    if t < 0.78:
        u = t / 0.78
        return (1.0 + amount) * (1.0 - (1.0 - u) ** 3)
    u = (t - 0.78) / 0.22
    return (1.0 + amount) - amount * (u * u * (3.0 - 2.0 * u))


def mat4_trs(
    tx: float,
    ty: float,
    tz: float,
    rx: float = 0.0,
    ry: float = 0.0,
    rz: float = 0.0,
) -> np.ndarray:
    """Build a 4x4 row-major transform matrix T * Ry * Rx * Rz."""
    cx, sx = math.cos(rx), math.sin(rx)
    cy, sy = math.cos(ry), math.sin(ry)
    cz, sz = math.cos(rz), math.sin(rz)

    rx_m = np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]], dtype=np.float64)
    ry_m = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]], dtype=np.float64)
    rz_m = np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]], dtype=np.float64)

    rot = ry_m @ rx_m @ rz_m
    mat = np.eye(4, dtype=np.float64)
    mat[:3, :3] = rot
    mat[:3, 3] = [tx, ty, tz]
    return mat


def _build_character_inv_bones(
    root_pos: tuple[float, float, float],
    yaw: float,
    lean: float,
    stride_phase: float,
    stride_amp: float,
    head_yaw: float,
    arm_sweep: float,
) -> np.ndarray:
    """Compute 8 inverse bone matrices packed in GLSL column-major std140 layout."""
    rx_root, ry_root, rz_root = root_pos
    pelvis = mat4_trs(rx_root, ry_root, rz_root, rx=lean, ry=yaw)
    torso = pelvis @ mat4_trs(0.0, 0.35, 0.0, rx=lean * 0.4)
    head = torso @ mat4_trs(0.0, 0.62, 0.02, ry=head_yaw)
    scarf = torso @ mat4_trs(0.0, 0.34, -0.14, rx=-0.18 + math.sin(stride_phase * 2.0) * 0.22)

    swing = math.sin(stride_phase) * stride_amp
    leg_l = pelvis @ mat4_trs(-0.16, -0.05, 0.0, rx=swing)
    leg_r = pelvis @ mat4_trs(0.16, -0.05, 0.0, rx=-swing)
    arm_l = torso @ mat4_trs(-0.34, 0.28, 0.0, rx=-swing * 0.85, rz=-0.18)
    arm_r = torso @ mat4_trs(0.34, 0.28, 0.0, rx=swing * 0.85 - arm_sweep, rz=0.18 + arm_sweep * 0.7)

    bones = [pelvis, torso, head, scarf, leg_l, leg_r, arm_l, arm_r]
    # Transpose each inverse matrix so numpy contiguous C-bytes equal GLSL column-major mat4
    inv_col_major = np.stack([np.linalg.inv(b).T for b in bones], axis=0).astype(np.float32)
    return np.ascontiguousarray(inv_col_major)


def evaluate_pose(frame_idx: int) -> FramePoseState:
    """Evaluate Hero & Companion bone transforms and world prop state for frame_idx."""
    shot, local_t = shot_for_frame(frame_idx)
    t = quantize_time(shot, frame_idx, local_t)
    sid = shot.shot_id
    scene_id = SCENE_ID_BY_SHOT[sid]

    hero_pos = (0.0, 0.72, 0.0)
    hero_yaw = 0.0
    hero_lean = 0.08
    stride_phase = t * math.pi * 6.0
    stride_amp = 0.0
    head_yaw = 0.0
    arm_sweep = 0.0

    comp_pos = (1.6, 1.45, 2.2)
    comp_yaw = -2.6
    comp_stride = 0.0
    comp_arm_sweep = 0.0

    lever_angle = -0.55
    door_open = 0.0
    eye_blink = 1.0 if frame_idx == 334 else 0.0

    if sid == "0010":
        hero_pos = (0.0, 0.72, -4.0 + t * 10.0)
        stride_amp = 0.55
        hero_lean = 0.28
    elif sid == "0020":
        hero_pos = (0.0, 0.72, t * 8.0)
        stride_amp = 0.72
        hero_lean = 0.30
    elif sid == "0030":
        hero_pos = (0.0, 0.72, 6.0 + t * 10.0)
        stride_amp = 0.78
        hero_lean = 0.34
    elif sid == "0040":
        hero_pos = (0.0, 0.72, 14.0 + t * 3.0)
        stride_amp = 0.32
        hero_lean = 0.16
    elif sid == "0050":
        hero_pos = (0.0, 0.72, 2.0)
        hero_yaw = 0.12
        stride_amp = 0.04
        hero_lean = 0.05
    elif sid == "0060":
        hero_pos = (0.0, 0.72, 3.0)
        hero_lean = 0.10
        head_yaw = overshoot_ease(max(0.0, (t - 0.55) / 0.45)) * 0.48
    elif sid == "0070":
        hero_pos = (0.0, 0.72, 0.0)
        hero_yaw = 0.0
        hero_lean = 0.02
    elif sid == "0080":
        drop_y = 0.72 + max(0.0, (1.0 - min(1.0, t * 3.2)) ** 2) * 3.8
        hero_pos = (0.0, drop_y, 0.0)
        hero_lean = 0.22 if t < 0.35 else 0.08
    elif sid == "0090":
        hero_pos = (-1.75, 0.72, 1.25)
        hero_yaw = 0.65
        snap = overshoot_ease(max(0.0, (t - 0.68) / 0.32), amount=0.18)
        lever_angle = -0.55 + snap * 1.15
        arm_sweep = snap * 0.95
    elif sid == "0100":
        accel = t * t
        hero_pos = (0.0, 0.72, 1.0 + accel * 8.0)
        stride_amp = 0.65 * min(1.0, t * 2.0)
        hero_lean = 0.25 * min(1.0, t * 2.0)
    elif sid == "0110":
        hero_pos = (0.0, 0.72, 9.0 + t * 8.6)
        stride_amp = 0.80
        hero_lean = 0.38
        door_open = max(0.0, (t - 0.82) / 0.18)
    elif sid == "0120":
        hero_pos = (0.0, 0.72, 18.2 + t * 1.4)
        hero_lean = 0.18
        door_open = 1.0
    elif sid == "0130":
        hero_pos = (-0.8, 1.10, 0.0)
        hero_yaw = 0.35
        hero_lean = 0.05
    elif sid == "0140":
        hero_pos = (-1.2, 1.10, -0.8)
        hero_yaw = 0.42
        comp_pos = (1.8, 2.25, 2.4)
        comp_yaw = -2.3
        comp_stride = math.sin(t * math.pi * 2.0) * 0.25
        comp_arm_sweep = overshoot_ease(max(0.0, (t - 0.62) / 0.38)) * 1.10
    elif sid in ("0150", "0160"):
        hero_pos = (-0.65, 1.86, 1.2)
        hero_yaw = 0.18
        comp_pos = (0.75, 1.86, 1.4)
        comp_yaw = -0.18

    hero_inv = _build_character_inv_bones(
        hero_pos, hero_yaw, hero_lean, stride_phase, stride_amp, head_yaw, arm_sweep
    )
    comp_inv = _build_character_inv_bones(
        comp_pos, comp_yaw, 0.04, comp_stride, 0.35 if sid == "0140" else 0.0, 0.0, comp_arm_sweep
    )

    return FramePoseState(
        frame_idx=frame_idx,
        shot=shot,
        scene_id=scene_id,
        local_t=local_t,
        snappy_t=t,
        hero_center=(hero_pos[0], hero_pos[1] + 0.18, hero_pos[2]),
        comp_center=(comp_pos[0], comp_pos[1] + 0.18, comp_pos[2]),
        hero_inv_bones=hero_inv,
        comp_inv_bones=comp_inv,
        lever_angle=lever_angle,
        door_open=door_open,
        eye_blink=eye_blink,
    )


def export_sync_markers() -> dict[str, list[int]]:
    """Collect all foot_contact_frames and impact_frames across SHOTS."""
    foot_frames: list[int] = []
    impact_frames: list[int] = []
    for shot in SHOTS:
        foot_frames.extend(shot.foot_contact_frames)
        impact_frames.extend(shot.impact_frames)
    return {
        "foot_contact_frames": sorted(set(foot_frames)),
        "impact_frames": sorted(set(impact_frames)),
    }
