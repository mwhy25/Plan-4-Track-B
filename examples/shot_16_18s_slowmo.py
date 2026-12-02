"""Slow-motion (0.33x) 1080p render of the 16s-18s window (Shot 0090 Macro Insert Detail, frames 384-431)."""

from __future__ import annotations

import subprocess
import time
import wave
from pathlib import Path

import moderngl
import numpy as np

from animation.camera_rig import evaluate_camera
from animation.snappy_kinematics import evaluate_pose
from audio_synth.synth_foley_b import SAMPLE_RATE, _mix_mono_event, _synth_fm_impact
from config.palette_track_b import PALETTES, hex_to_srgb, srgb_to_linear_channel, validate_all
from config.specs import BLOOM_THRESHOLD, BUILD_DIR, FINAL_1080P_SPEC, FPS, SDF_MAX_DIST
from shaders.loader import load_glsl
from skia_layers.kinetic_vectors import SkiaOverlayRenderer

START_ORIG_FRAME: int = 384   # 16.00s
END_ORIG_FRAME: int = 432     # 18.00s
SLOW_FACTOR: int = 3          # 0.33x speed -> 48 * 3 = 144 frames = 6.00s


def _hex_to_linear(hex_color: str) -> tuple[float, float, float]:
    r, g, b = hex_to_srgb(hex_color)
    return (
        srgb_to_linear_channel(r),
        srgb_to_linear_channel(g),
        srgb_to_linear_channel(b),
    )


def _synth_16_18s_slow_audio(out_wav: Path, total_frames: int) -> Path:
    """Synthesize slowed mechanical ticks + heavy FM brass lever clank at orig frame 424."""
    dur = total_frames / FPS
    n_samples = int(round(dur * SAMPLE_RATE))
    stereo = np.zeros((n_samples, 2), dtype=np.float32)
    rng = np.random.default_rng(1618)

    t = np.linspace(0.0, dur, n_samples, endpoint=False)
    hum = np.sin(2.0 * np.pi * 110.0 * t) * 0.10
    stereo[:, 0] += hum
    stereo[:, 1] += hum

    for tick_orig in (390, 398, 406):
        slow_idx = (tick_orig - START_ORIG_FRAME) * SLOW_FACTOR
        samp = int(round((slow_idx / FPS) * SAMPLE_RATE))
        _mix_mono_event(stereo, _synth_fm_impact(334, rng) * 0.5, samp, pan=0.1)

    clank_idx = (424 - START_ORIG_FRAME) * SLOW_FACTOR
    _mix_mono_event(stereo, _synth_fm_impact(424, rng), int(round((clank_idx / FPS) * SAMPLE_RATE)), pan=0.0)

    pcm16 = np.clip(np.tanh(stereo * 1.1) * 0.88 * 32767.0, -32768, 32767).astype(np.int16)
    with wave.open(str(out_wav), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SAMPLE_RATE)
        wf.writeframes(pcm16.tobytes())
    return out_wav


def render_16_18s_slowmo() -> Path:
    """Render frames 384..431 slowed 3x (144 frames / 6.00s at 1080p, 24 fps)."""
    validate_all()
    BUILD_DIR.mkdir(parents=True, exist_ok=True)
    spec = FINAL_1080P_SPEC
    w, h = spec.width, spec.height
    bw, bh = w // 2, h // 2

    total_out_frames = (END_ORIG_FRAME - START_ORIG_FRAME) * SLOW_FACTOR
    out_mp4 = BUILD_DIR / "shot_16_18s_slowmo_1080p.mp4"
    wav_path = _synth_16_18s_slow_audio(BUILD_DIR / "shot_16_18s_slowmo.wav", total_out_frames)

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
    skia_overlay = SkiaOverlayRenderer(w, h)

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
        for out_idx in range(total_out_frames):
            orig_frame = START_ORIG_FRAME + (out_idx // SLOW_FACTOR)
            pose = evaluate_pose(orig_frame)
            cam = evaluate_camera(pose)
            pal = PALETTES[pose.shot.palette_id]

            ubo.write(
                np.concatenate([pose.hero_inv_bones.ravel(), pose.comp_inv_bones.ravel()]).tobytes()
            )
            prog_p1["u_resolution"].value = (float(w), float(h))
            prog_p1["u_cam_pos"].value = tuple(cam.pos.tolist())
            prog_p1["u_cam_forward"].value = tuple(cam.forward.tolist())
            prog_p1["u_cam_right"].value = tuple(cam.right.tolist())
            prog_p1["u_cam_up"].value = tuple(cam.up.tolist())
            prog_p1["u_fov_tan"].value = cam.fov_tan
            prog_p1["u_light_dir"].value = (0.45, 0.78, 0.44)
            prog_p1["u_cel_thresh"].value = 0.25
            prog_p1["u_max_steps"].value = spec.sdf_max_steps
            prog_p1["u_max_dist"].value = SDF_MAX_DIST
            prog_p1["u_scene_id"].value = pose.scene_id
            prog_p1["u_time"].value = orig_frame / float(FPS)
            prog_p1["u_lever_angle"].value = pose.lever_angle
            prog_p1["u_door_open"].value = pose.door_open
            prog_p1["u_hero_center"].value = pose.hero_center
            prog_p1["u_comp_center"].value = pose.comp_center
            prog_p1["u_has_companion"].value = 0
            prog_p1["u_eye_blink"].value = pose.eye_blink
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

            tex_skia.write(skia_overlay.render_frame_bytes(pose))

            tex_p1_col.use(location=0)
            tex_p1_nd.use(location=1)
            tex_p1_id.use(location=2)
            tex_skia.use(location=3)
            prog_post["u_pass_mode"].value = 0
            prog_post["u_resolution"].value = (float(w), float(h))
            prog_post["u_rim_halo"].value = _hex_to_linear(pal.rim_halo)
            prog_post["u_force_rim_halo"].value = 1 if pose.shot.rim_halo_forced else 0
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
            if (out_idx + 1) % 36 == 0 or (out_idx + 1) == total_out_frames:
                print(f"[16-18S SLOWMO] {out_idx + 1}/{total_out_frames} frames", flush=True)

        proc.stdin.close()
        stderr = proc.stderr.read().decode("utf-8", errors="replace") if proc.stderr else ""
        rc = proc.wait()
        if rc != 0:
            raise RuntimeError(f"FFmpeg exited with code {rc}:\n{stderr}")
    finally:
        if proc.poll() is None:
            proc.kill()

    elapsed = time.perf_counter() - t0
    print(f"[SLOWMO OK] Rendered {total_out_frames} frames (6.00s @ 1080p) -> {out_mp4} in {elapsed:.2f}s")
    return out_mp4


if __name__ == "__main__":
    render_16_18s_slowmo()
