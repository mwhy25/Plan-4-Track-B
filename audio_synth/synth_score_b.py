"""Energetic 136 BPM FM synth bass, arpeggiated lead, and drum pulse for Track B."""

from __future__ import annotations

import wave
from pathlib import Path

import numpy as np

from audio_synth.synth_foley_b import SAMPLE_RATE, render_foley_stem
from config.specs import BUILD_DIR, DURATION_SECONDS, FPS, TOTAL_FRAMES

BPM: float = 136.0
STEP_SEC: float = 60.0 / BPM / 4.0  # 16th note


def _midi_to_hz(midi: float) -> float:
    return 440.0 * (2.0 ** ((midi - 69.0) / 12.0))


def _render_fm_note(freq: float, dur: float, mod_ratio: float, mod_idx: float, decay: float) -> np.ndarray:
    n = int(dur * SAMPLE_RATE)
    if n <= 0:
        return np.zeros(0, dtype=np.float32)
    t = np.linspace(0.0, dur, n, endpoint=False)
    attack = np.minimum(1.0, t / 0.006)
    env = attack * np.exp(-t * decay)
    mod = mod_idx * np.exp(-t * (decay * 1.4)) * np.sin(2.0 * np.pi * freq * mod_ratio * t)
    sig = np.sin(2.0 * np.pi * freq * t + mod) * env
    return sig.astype(np.float32)


def render_score_stem(total_seconds: float = DURATION_SECONDS) -> np.ndarray:
    """Synthesize energetic FM bass, bright arpeggio lead, and electronic drums."""
    total_samples = int(round(total_seconds * SAMPLE_RATE))
    stereo = np.zeros((total_samples, 2), dtype=np.float32)
    rng = np.random.default_rng(136)

    # D minor -> F major lift chord roots (MIDI)
    bass_prog_act12 = [38, 38, 41, 43]  # D2, D2, F2, G2
    bass_prog_act3 = [41, 45, 43, 46]   # F2, A2, G2, Bb2
    arp_minor = [62, 65, 69, 72, 74, 69, 65, 69]
    arp_major = [65, 69, 72, 77, 79, 77, 72, 69]

    num_steps = int(total_seconds / STEP_SEC) + 1
    for step in range(num_steps):
        t0 = step * STEP_SEC
        frame_approx = t0 * FPS
        if frame_approx >= TOTAL_FRAMES:
            break

        # Drop pulse for Shot 0070 tension (frames 300-333)
        in_tension = 300.0 <= frame_approx <= 333.0
        in_act3 = frame_approx >= 588.0
        in_tail = frame_approx >= 808.0

        s0 = int(t0 * SAMPLE_RATE)
        bar = (step // 16) % 4

        # FM Bass on 8th notes
        if step % 2 == 0 and not in_tension and not in_tail:
            root = (bass_prog_act3 if in_act3 else bass_prog_act12)[bar]
            note = _render_fm_note(_midi_to_hz(root), STEP_SEC * 1.85, 2.0, 2.4, 7.5) * 0.34
            end = min(total_samples, s0 + note.shape[0])
            stereo[s0:end, 0] += note[: end - s0]
            stereo[s0:end, 1] += note[: end - s0]

        # Bright FM Arpeggio lead
        if not in_tail and (not in_tension or step % 4 == 0):
            scale = arp_major if in_act3 else arp_minor
            midi = scale[step % len(scale)]
            amp = 0.08 if in_tension else 0.16
            arp = _render_fm_note(_midi_to_hz(midi), STEP_SEC * 0.95, 3.0, 1.8, 9.0) * amp
            pan = -0.25 if (step % 2 == 0) else 0.25
            end = min(total_samples, s0 + arp.shape[0])
            stereo[s0:end, 0] += arp[: end - s0] * (1.0 - pan * 0.4)
            stereo[s0:end, 1] += arp[: end - s0] * (1.0 + pan * 0.4)

        # Kick on quarter notes, crisp hat on off-beats
        if not in_tension and not in_tail:
            if step % 4 == 0:
                n_k = int(0.14 * SAMPLE_RATE)
                tk = np.linspace(0.0, 0.14, n_k, endpoint=False)
                fk = 44.0 + 95.0 * np.exp(-tk * 34.0)
                kick = np.sin(2.0 * np.pi * np.cumsum(fk) / SAMPLE_RATE) * np.exp(-tk * 18.0) * 0.40
                end = min(total_samples, s0 + n_k)
                stereo[s0:end, 0] += kick[: end - s0]
                stereo[s0:end, 1] += kick[: end - s0]
            elif step % 4 == 2:
                n_h = int(0.04 * SAMPLE_RATE)
                th = np.linspace(0.0, 0.04, n_h, endpoint=False)
                hat = rng.standard_normal(n_h).astype(np.float32) * np.exp(-th * 90.0) * 0.08
                end = min(total_samples, s0 + n_h)
                stereo[s0:end, 0] += hat[: end - s0]
                stereo[s0:end, 1] += hat[: end - s0]

    # Tension drone during Shot 0070 (frames 300-333)
    d0 = int((300.0 / FPS) * SAMPLE_RATE)
    d1 = min(total_samples, int((334.0 / FPS) * SAMPLE_RATE))
    if d1 > d0:
        td = np.linspace(0.0, (d1 - d0) / SAMPLE_RATE, d1 - d0, endpoint=False)
        drone = np.sin(2.0 * np.pi * 293.66 * td) * 0.10 * np.minimum(1.0, td / 0.15)
        stereo[d0:d1, 0] += drone
        stereo[d0:d1, 1] += drone

    return np.clip(stereo, -0.95, 0.95)


def synthesize_master_wav(
    out_wav: Path | None = None,
    start_frame: int = 0,
    frame_count: int = TOTAL_FRAMES,
) -> Path:
    """Mix score + foley stems, slice to [start_frame, start_frame + frame_count), and write PCM WAV."""
    BUILD_DIR.mkdir(parents=True, exist_ok=True)
    target = out_wav or (BUILD_DIR / "audio_track_b.wav")

    score = render_score_stem(DURATION_SECONDS)
    foley = render_foley_stem(DURATION_SECONDS)
    mix = np.tanh((score * 0.80 + foley * 0.95) * 1.15) * 0.88

    s0 = max(0, int(round((start_frame / FPS) * SAMPLE_RATE)))
    s1 = min(mix.shape[0], int(round(((start_frame + frame_count) / FPS) * SAMPLE_RATE)))
    segment = mix[s0:s1]

    pcm16 = np.clip(segment * 32767.0, -32768, 32767).astype(np.int16)
    with wave.open(str(target), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SAMPLE_RATE)
        wf.writeframes(pcm16.tobytes())
    return target


if __name__ == "__main__":
    wav_path = synthesize_master_wav()
    print(f"[AUDIO OK] Synthesized {wav_path} ({wav_path.stat().st_size} bytes)")
