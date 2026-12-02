"""Standalone slow-motion example rendering Shot 0140 (Two-Shot Dynamic Diagonal) at 1080p."""

from __future__ import annotations

import math
import subprocess
import time
import wave
from pathlib import Path

import moderngl
import numpy as np
import skia

from animation.snappy_kinematics import _build_character_inv_bones, overshoot_ease
from animation.spark_field import drifting_shards
from audio_synth.synth_foley_b import SAMPLE_RATE, _mix_mono_event, _synth_footstep, _synth_whoosh
from audio_synth.synth_score_b import _midi_to_hz, _render_fm_note
from config.palette_track_b import PALETTES, hex_to_srgb, srgb_to_linear_channel, validate_all
from config.specs import BLOOM_THRESHOLD, BUILD_DIR, FINAL_1080P_SPEC, FPS, SDF_MAX_DIST
from shaders.loader import load_glsl
from skia_layers.draw_utils import draw_outlined_polygon, make_paint

SHOT_FRAMES: int = 144  # 6.00s at 24 fps (~0.42x speed vs original 2.50s Shot 0140)


def _hex_to_linear(hex_color: str) -> tuple[float, float, float]:
    r, g, b = hex_to_srgb(hex_color)
    return (
        srgb_to_linear_channel(r),
        srgb_to_linear_channel(g),
        srgb_to_linear_channel(b),
    )


def _step_ground_y(x: float) -> float:
    """Match world_sdf.glsl u_scene_id == 4 staircase height."""
    step_idx = max(0.0, min(6.0, math.floor((x + 2.0) * 0.8)))
    return -0.02 + step_idx * 0.38


def _synth_slow_shot_audio(out_wav: Path, duration_sec: float) -> Path:
    """Synthesize warm slow-paced Act III audio + 2 footsteps + slow arm-sweep whoosh."""
    n_samples = int(round(duration_sec * SAMPLE_RATE))
    stereo = np.zeros((n_samples, 2), dtype=np.float32)
    rng = np.random.default_rng(140)

    # Warm FM pad & slow arpeggio chimes
    t_arr = np.linspace(0.0, duration_sec, n_samples, endpoint=False)
    pad_env = np.minimum(1.0, t_arr / 0.4) * np.minimum(1.0, (duration_sec - t_arr) / 0.6)
    pad = (
        0.16 * np.sin(2.0 * np.pi * _midi_to_hz(53) * t_arr)
        + 0.11 * np.sin(2.0 * np.pi * _midi_to_hz(60) * t_arr)
        + 0.08 * np.sin(2.0 * np.pi * _midi_to_hz(65) * t_arr)
    ) * pad_env
    stereo[:, 0] += pad
    stereo[:, 1] += pad

    arp_notes = [65, 69, 72, 77, 79, 77, 72, 69]
    step_sec = 0.45
    for idx in range(int(duration_sec / step_sec)):
        s0 = int(idx * step_sec * SAMPLE_RATE)
        note = _render_fm_note(_midi_to_hz(arp_notes[idx % len(arp_notes)]), 0.85, 2.0, 1.3, 4.5) * 0.14
        end = min(n_samples, s0 + note.shape[0])
        pan = -0.25 if idx % 2 == 0 else 0.25
        stereo[s0:end, 0] += note[: end - s0] * (1.0 - pan * 0.35)
        stereo[s0:end, 1] += note[: end - s0] * (1.0 + pan * 0.35)

    # Vesper climbing steps 2 & 3 + slow arm-sweep whoosh
    _mix_mono_event(stereo, _synth_footstep(rng, heavy=False), int(1.92 * SAMPLE_RATE), pan=0.25)
    _mix_mono_event(stereo, _synth_footstep(rng, heavy=False), int(3.36 * SAMPLE_RATE), pan=0.30)
    _mix_mono_event(stereo, _synth_whoosh(1.15, 280.0, 1500.0, rng), int(3.85 * SAMPLE_RATE), pan=0.20)

    pcm16 = np.clip(np.tanh(stereo * 1.1) * 0.88 * 32767.0, -32768, 32767).astype(np.int16)
    with wave.open(str(out_wav), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SAMPLE_RATE)
        wf.writeframes(pcm16.tobytes())
    return out_wav


def _render_skia_overlay(surface: skia.Surface, w: int, h: int, t: float) -> bytes:
    """Draw slow drifting twilight petal shards + Vesper's glowing arm-sweep arc."""
    canvas = surface.getCanvas()
    canvas.clear(skia.Color4f(0.0, 0.0, 0.0, 0.0))
    pal = PALETTES["PAL_COAST_TWILIGHT"]

    shards = drifting_shards(12, t * 0.55, seed=140, vx=-0.55, vy=0.25)
    for sx, sy, ang, size in shards:
        px, py = float(sx) * w, float(sy) * h
        dx = math.cos(float(ang)) * float(size) * w
        dy = math.sin(float(ang)) * float(size) * w
        nx = -math.sin(float(ang)) * float(size) * h * 0.32
        ny = math.cos(float(ang)) * float(size) * h * 0.32
        tri = [(px, py), (px - dx + nx, py - dy + ny), (px - dx * 0.6 - nx, py - dy * 0.6 - ny)]
        draw_outlined_polygon(canvas, tri, pal.kinetic_accent, outline_px=2.0)

    if 0.56 <= t <= 0.90:
        u = (t - 0.56) / 0.34
        alpha = math.sin(math.pi * u) * 0.90
        arc_paint = make_paint(
            pal.companion_key,
            alpha=alpha,
            style=skia.Paint.kStroke_Style,
            stroke_width=8.0,
        )
        oval = skia.Rect.MakeXYWH(w * 0.48, h * 0.22, w * 0.28, h * 0.36)
        canvas.drawArc(oval, -145.0, 125.0 * min(1.0, u * 1.4), False, arc_paint)

    arr = surface.toarray(
        colorType=skia.kRGBA_8888_ColorType,
        alphaType=skia.kUnpremul_AlphaType,
    )
    return arr.tobytes()


def render_shot_0140_slowmo() -> Path:
    """Render Shot 0140 alone at 1080p, 24 fps, 6.00s slow-motion pace."""
    validate_all()
    BUILD_DIR.mkdir(parents=True, exist_ok=True)
    spec = FINAL_1080P_SPEC
    w, h = spec.width, spec.height
    bw, bh = w // 2, h // 2

    out_mp4 = BUILD_DIR / "shot_0140_slowmo_1080p.mp4"
    wav_path = _synth_slow_shot_audio(BUILD_DIR / "shot_0140_slowmo.wav", SHOT_FRAMES / FPS)

    ctx = moderngl.create_standalone_context()
    vert_src = load_glsl("fullscreen.vert")
    prog_p1 = ctx.program(vertex_shader=vert_src, fragment_shader=load_glsl("raymarch_pass.glsl"))
    prog_post = ctx.program(vertex_shader=vert_src, fragment_shader=load_glsl("post_track_b.glsl"))
    vao_p1 = ctx.vertex_array(prog_p1, [])
    vao_post = ctx.vertex_array(prog_post, [])

    ubo = ctx.buffer(reserve=1024)
    prog_p1["BoneBlock"].binding = 0
    ubo.bind_to_uniform_block(0)

    tex_p1_col = ctx.texture((w, h), 4, dtype="f2")
    tex_p1_nd = ctx.texture((w, h), 4, dtype="f2")
    tex_p1_id = ctx.texture((w, h), 1, dtype="u4")
    tex_p1_id.filter = (moderngl.NEAREST, moderngl.NEAREST)
    fbo_p1 = ctx.framebuffer(color_attachments=[tex_p1_col, tex_p1_nd, tex_p1_id])

    tex_skia = ctx.texture((w, h), 4, dtype="f1")
    tex_skia.filter = (moderngl.LINEAR, moderngl.LINEAR)
    skia_surface = skia.Surface.MakeRaster(
        skia.ImageInfo.Make(w, h, skia.kRGBA_8888_ColorType, skia.kUnpremul_AlphaType)
    )

    tex_p2_col = ctx.texture((w, h), 4, dtype="f2")
    fbo_p2 = ctx.framebuffer(color_attachments=[tex_p2_col])
    tex_bloom_a = ctx.texture((bw, bh), 4, dtype="f2")
    tex_bloom_b = ctx.texture((bw, bh), 4, dtype="f2")
    tex_bloom_a.filter = (moderngl.LINEAR, moderngl.LINEAR)
    tex_bloom_b.filter = (moderngl.LINEAR, moderngl.LINEAR)
    fbo_bloom_a = ctx.framebuffer(color_attachments=[tex_bloom_a])
    fbo_bloom_b = ctx.framebuffer(color_attachments=[tex_bloom_b])
    tex_final = ctx.texture((w, h), 4, dtype="f1")
    fbo_final = ctx.framebuffer(color_attachments=[tex_final])

    prog_post["u_color_tex"].value = 0
    prog_post["u_normal_depth_tex"].value = 1
    prog_post["u_object_id_tex"].value = 2
    prog_post["u_skia_tex"].value = 3
    prog_post["u_bloom_tex"].value = 4

    pal = PALETTES["PAL_COAST_TWILIGHT"]

    cmd = [
        "ffmpeg",
        "-y",
        "-nostats",
        "-loglevel",
        "warning",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgba",
        "-s",
        f"{w}x{h}",
        "-r",
        str(FPS),
        "-i",
        "-",
        "-i",
        str(wav_path),
        "-vf",
        "vflip",
        "-c:v",
        "libx264",
        "-crf",
        str(spec.crf),
        "-pix_fmt",
        "yuv420p",
        "-c:a",
        "aac",
        "-b:a",
        "192k",
        "-af",
        "loudnorm=I=-14:TP=-1.0:LRA=11",
        "-shortest",
        str(out_mp4),
    ]

    t0 = time.perf_counter()
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=subprocess.PIPE)
    assert proc.stdin is not None

    try:
        for idx in range(SHOT_FRAMES):
            t = idx / (SHOT_FRAMES - 1)
            smooth_t = t * t * (3.0 - 2.0 * t)

            # Grounded Hero Kestrel in lower-left foreground (step 0)
            hx, hz = -1.15, -0.65
            hy = _step_ground_y(hx) + 0.74
            hero_inv = _build_character_inv_bones(
                (hx, hy, hz),
                yaw=0.48 + 0.14 * smooth_t,
                lean=0.06,
                stride_phase=t * math.pi * 1.5,
                stride_amp=0.05,
                head_yaw=0.22 * smooth_t,
                arm_sweep=0.0,
            )

            # Companion Vesper smoothly ascending steps 1 -> 3 and sweeping arm
            climb = min(1.0, t / 0.62)
            vx = 0.40 + 1.48 * climb
            vz = 1.45 + 0.95 * climb
            vy = _step_ground_y(vx) + 0.74 + abs(math.sin(climb * math.pi * 2.0)) * 0.12
            arm_sweep = overshoot_ease(max(0.0, (t - 0.56) / 0.34), amount=0.16) * 1.15
            comp_inv = _build_character_inv_bones(
                (vx, vy, vz),
                yaw=-2.35 + 0.28 * smooth_t,
                lean=0.10 * (1.0 - climb) + 0.04,
                stride_phase=climb * math.pi * 2.0,
                stride_amp=0.45 * (1.0 if climb < 1.0 else 0.0),
                head_yaw=-0.20 * max(0.0, (t - 0.5) * 2.0),
                arm_sweep=arm_sweep,
            )

            ubo.write(np.concatenate([hero_inv.ravel(), comp_inv.ravel()]).tobytes())

            # Slow 50mm low diagonal dolly push, clear of the coastal rail
            cam_pos = np.array([-2.15 + 0.45 * smooth_t, 1.02 + 0.22 * smooth_t, -4.35 + 0.80 * smooth_t], dtype=np.float64)
            cam_target = np.array([(hx + vx) * 0.48, 1.42 + 0.16 * smooth_t, (hz + vz) * 0.45], dtype=np.float64)
            fwd = cam_target - cam_pos
            fwd /= np.linalg.norm(fwd)
            right = np.cross(fwd, np.array([0.0, 1.0, 0.0]))
            right /= np.linalg.norm(right)
            up = np.cross(right, fwd)
            up /= np.linalg.norm(up)

            prog_p1["u_resolution"].value = (float(w), float(h))
            prog_p1["u_cam_pos"].value = tuple(cam_pos.tolist())
            prog_p1["u_cam_forward"].value = tuple(fwd.tolist())
            prog_p1["u_cam_right"].value = tuple(right.tolist())
            prog_p1["u_cam_up"].value = tuple(up.tolist())
            prog_p1["u_fov_tan"].value = 12.0 / 50.0
            prog_p1["u_light_dir"].value = (0.45, 0.78, 0.44)
            prog_p1["u_cel_thresh"].value = 0.25
            prog_p1["u_max_steps"].value = spec.sdf_max_steps
            prog_p1["u_max_dist"].value = SDF_MAX_DIST
            prog_p1["u_scene_id"].value = 4
            prog_p1["u_time"].value = idx / float(FPS)
            prog_p1["u_lever_angle"].value = 0.0
            prog_p1["u_door_open"].value = 0.0
            prog_p1["u_hero_center"].value = (hx, hy + 0.18, hz)
            prog_p1["u_comp_center"].value = (vx, vy + 0.18, vz)
            prog_p1["u_has_companion"].value = 1
            prog_p1["u_eye_blink"].value = 0.0
            prog_p1["u_bg_primary"].value = _hex_to_linear(pal.bg_primary)
            prog_p1["u_bg_secondary"].value = _hex_to_linear(pal.bg_secondary)
            prog_p1["u_sky_highlight"].value = _hex_to_linear(pal.sky_highlight)
            prog_p1["u_hero_key"].value = _hex_to_linear(pal.hero_key)
            prog_p1["u_hero_accent"].value = _hex_to_linear(pal.hero_accent)
            prog_p1["u_comp_key"].value = _hex_to_linear(pal.companion_key)
            prog_p1["u_prop_key"].value = _hex_to_linear(pal.prop_key)
            prog_p1["u_rim_halo"].value = _hex_to_linear(pal.rim_halo)

            fbo_p1.use()
            ctx.viewport = (0, 0, w, h)
            vao_p1.render(moderngl.TRIANGLES, vertices=3)

            tex_skia.write(_render_skia_overlay(skia_surface, w, h, t))

            tex_p1_col.use(location=0)
            tex_p1_nd.use(location=1)
            tex_p1_id.use(location=2)
            tex_skia.use(location=3)
            prog_post["u_pass_mode"].value = 0
            prog_post["u_resolution"].value = (float(w), float(h))
            prog_post["u_rim_halo"].value = _hex_to_linear(pal.rim_halo)
            prog_post["u_force_rim_halo"].value = 1
            fbo_p2.use()
            ctx.viewport = (0, 0, w, h)
            vao_post.render(moderngl.TRIANGLES, vertices=3)

            tex_p2_col.use(location=0)
            prog_post["u_pass_mode"].value = 1
            prog_post["u_resolution"].value = (float(bw), float(bh))
            prog_post["u_bloom_thresh"].value = BLOOM_THRESHOLD
            fbo_bloom_a.use()
            ctx.viewport = (0, 0, bw, bh)
            vao_post.render(moderngl.TRIANGLES, vertices=3)

            for offset, src_tex, dst_fbo in ((0.5, tex_bloom_a, fbo_bloom_b), (1.5, tex_bloom_b, fbo_bloom_a)):
                src_tex.use(location=0)
                prog_post["u_pass_mode"].value = 2
                prog_post["u_kawase_offset"].value = offset
                dst_fbo.use()
                vao_post.render(moderngl.TRIANGLES, vertices=3)

            tex_p2_col.use(location=0)
            tex_bloom_a.use(location=4)
            prog_post["u_pass_mode"].value = 3
            prog_post["u_resolution"].value = (float(w), float(h))
            prog_post["u_flash_boost"].value = 0.0
            fbo_final.use()
            ctx.viewport = (0, 0, w, h)
            vao_post.render(moderngl.TRIANGLES, vertices=3)

            proc.stdin.write(fbo_final.read(components=4))
            if (idx + 1) % 36 == 0 or (idx + 1) == SHOT_FRAMES:
                print(f"[SHOT 0140 SLOWMO] {idx + 1}/{SHOT_FRAMES} frames", flush=True)

        proc.stdin.close()
        stderr = proc.stderr.read().decode("utf-8", errors="replace") if proc.stderr else ""
        rc = proc.wait()
        if rc != 0:
            raise RuntimeError(f"FFmpeg exited with code {rc}:\n{stderr}")
    finally:
        if proc.poll() is None:
            proc.kill()

    elapsed = time.perf_counter() - t0
    print(f"[EXAMPLE OK] Rendered {SHOT_FRAMES} frames (6.00s @ 1080p) -> {out_mp4} in {elapsed:.2f}s")
    return out_mp4


if __name__ == "__main__":
    render_shot_0140_slowmo()
