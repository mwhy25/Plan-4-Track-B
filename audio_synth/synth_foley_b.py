"""Punchy sub-thump footsteps, FM metallic clanks, and air whooshes synced to frame markers."""

from __future__ import annotations

import numpy as np
from scipy.signal import butter, sosfilt

from config.shots_manifest import SHOTS
from config.specs import DURATION_SECONDS, FPS

SAMPLE_RATE: int = 48000


def _mix_mono_event(
    stereo_buf: np.ndarray,
    mono_sig: np.ndarray,
    start_sample: int,
    pan: float = 0.0,
) -> None:
    """Add a mono sound event into a stereo buffer at start_sample with pan in [-1, 1]."""
    if start_sample >= stereo_buf.shape[0] or start_sample + mono_sig.shape[0] <= 0:
        return
    src_start = max(0, -start_sample)
    dst_start = max(0, start_sample)
    count = min(mono_sig.shape[0] - src_start, stereo_buf.shape[0] - dst_start)
    if count <= 0:
        return
    gain_l = float(np.sqrt(0.5 * (1.0 - np.clip(pan, -1.0, 1.0))))
    gain_r = float(np.sqrt(0.5 * (1.0 + np.clip(pan, -1.0, 1.0))))
    seg = mono_sig[src_start : src_start + count]
    stereo_buf[dst_start : dst_start + count, 0] += seg * gain_l
    stereo_buf[dst_start : dst_start + count, 1] += seg * gain_r


def _synth_footstep(rng: np.random.Generator, heavy: bool = False) -> np.ndarray:
    """Punchy sub-thump + crisp grit transient."""
    dur = 0.18 if heavy else 0.12
    n = int(dur * SAMPLE_RATE)
    t = np.linspace(0.0, dur, n, endpoint=False)
    f0 = 135.0 if heavy else 120.0
    f1 = 38.0 if heavy else 48.0
    freq = f1 + (f0 - f1) * np.exp(-t * 32.0)
    phase = 2.0 * np.pi * np.cumsum(freq) / SAMPLE_RATE
    sub = np.sin(phase) * np.exp(-t * (16.0 if heavy else 26.0))
    noise = rng.standard_normal(n) * np.exp(-t * 65.0)
    sos = butter(2, 1800.0, btype="low", fs=SAMPLE_RATE, output="sos")
    click = sosfilt(sos, noise) * 0.45
    return ((sub * (0.85 if heavy else 0.62)) + click).astype(np.float32)


def _synth_fm_impact(frame_idx: int, rng: np.random.Generator) -> np.ndarray:
    """Shot-tailored FM transient (whip, blink snap, brass lever clank, breach, chime)."""
    if frame_idx == 334:
        # 1-frame blink crisp snap
        n = int(0.09 * SAMPLE_RATE)
        t = np.linspace(0.0, 0.09, n, endpoint=False)
        sig = np.sin(2.0 * np.pi * 1450.0 * t + 2.5 * np.sin(2.0 * np.pi * 320.0 * t))
        return (sig * np.exp(-t * 48.0) * 0.55).astype(np.float32)

    if frame_idx in (424,):
        # Sharp metallic FM brass lever clank
        n = int(0.42 * SAMPLE_RATE)
        t = np.linspace(0.0, 0.42, n, endpoint=False)
        mod = 4.2 * np.exp(-t * 14.0) * np.sin(2.0 * np.pi * 760.0 * t)
        car = np.sin(2.0 * np.pi * 310.0 * t + mod) * np.exp(-t * 9.5)
        thump = np.sin(2.0 * np.pi * 68.0 * t) * np.exp(-t * 18.0)
        return (car * 0.65 + thump * 0.55).astype(np.float32)

    if frame_idx in (538, 540, 434):
        # Massive threshold breach / cavern boom
        n = int(0.75 * SAMPLE_RATE)
        t = np.linspace(0.0, 0.75, n, endpoint=False)
        freq = 36.0 + 110.0 * np.exp(-t * 12.0)
        sub = np.sin(2.0 * np.pi * np.cumsum(freq) / SAMPLE_RATE) * np.exp(-t * 5.2)
        burst = sosfilt(butter(2, 3200.0, btype="low", fs=SAMPLE_RATE, output="sos"), rng.standard_normal(n))
        return (sub * 0.85 + burst * np.exp(-t * 14.0) * 0.55).astype(np.float32)

    if frame_idx in (584, 800):
        # Bright Kawase / starburst crystalline FM chime
        n = int(0.95 * SAMPLE_RATE)
        t = np.linspace(0.0, 0.95, n, endpoint=False)
        env = np.exp(-t * 4.2)
        mod = 2.0 * np.exp(-t * 10.0) * np.sin(2.0 * np.pi * 1760.0 * t)
        chime = (
            np.sin(2.0 * np.pi * 880.0 * t + mod)
            + 0.6 * np.sin(2.0 * np.pi * 1318.5 * t)
        ) * env * 0.48
        return chime.astype(np.float32)

    # Whip / sweep transient (292, 696, 350)
    n = int(0.28 * SAMPLE_RATE)
    t = np.linspace(0.0, 0.28, n, endpoint=False)
    noise = rng.standard_normal(n) * np.sin(np.pi * t / 0.28)
    bp = sosfilt(butter(2, [450.0, 2600.0], btype="band", fs=SAMPLE_RATE, output="sos"), noise)
    return (bp * 0.75).astype(np.float32)


def _synth_whoosh(dur: float, fc_low: float, fc_high: float, rng: np.random.Generator) -> np.ndarray:
    """Band-limited air-rush whoosh."""
    n = int(dur * SAMPLE_RATE)
    t = np.linspace(0.0, dur, n, endpoint=False)
    env = np.sin(np.pi * (t / dur)) ** 1.4
    noise = rng.standard_normal(n)
    bp = sosfilt(butter(2, [fc_low, fc_high], btype="band", fs=SAMPLE_RATE, output="sos"), noise)
    return (bp * env * 0.35).astype(np.float32)


def render_foley_stem(total_seconds: float = DURATION_SECONDS) -> np.ndarray:
    """Synthesize stereo float32 foley stem aligned to SHOTS markers."""
    total_samples = int(round(total_seconds * SAMPLE_RATE))
    stereo = np.zeros((total_samples, 2), dtype=np.float32)
    rng = np.random.default_rng(2026)

    for shot in SHOTS:
        for f in shot.foot_contact_frames:
            samp = int(round((f / FPS) * SAMPLE_RATE))
            heavy = shot.shot_id in ("0080", "0100", "0120")
            _mix_mono_event(stereo, _synth_footstep(rng, heavy=heavy), samp, pan=-0.15 if f % 2 else 0.15)

        for f in shot.impact_frames:
            samp = int(round((f / FPS) * SAMPLE_RATE))
            _mix_mono_event(stereo, _synth_fm_impact(f, rng), samp, pan=0.0)

        if shot.shot_id in ("0010", "0040", "0110", "0130"):
            samp = int(round((shot.start_frame / FPS) * SAMPLE_RATE))
            _mix_mono_event(
                stereo,
                _synth_whoosh(min(1.6, shot.duration_sec * 0.8), 260.0, 1400.0, rng),
                samp,
                pan=0.1,
            )

    return np.clip(stereo, -0.95, 0.95)
