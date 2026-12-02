"""Single entry point: compiles GLSL + Skia + synth audio and pipes GPU RGBA frames to FFmpeg."""

from __future__ import annotations

import argparse
import subprocess
import time
from pathlib import Path

import moderngl
import numpy as np

from animation.camera_rig import evaluate_camera
from animation.snappy_kinematics import evaluate_pose
from audio_synth.synth_score_b import synthesize_master_wav
from config.palette_track_b import PALETTES, hex_to_srgb, srgb_to_linear_channel, validate_all
from config.shots_manifest import validate_manifest
from config.specs import (
    BLOOM_THRESHOLD,
    BUILD_DIR,
    DRAFT_SPEC,
    FINAL_4K_SPEC,
    FINAL_1080P_SPEC,
    FPS,
    SDF_MAX_DIST,
    TOTAL_FRAMES,
    RenderSpec,
)
from shaders.loader import load_glsl
from skia_layers.kinetic_vectors import SkiaOverlayRenderer

PROFILES: dict[str, RenderSpec] = {
    "draft": DRAFT_SPEC,
    "1080p": FINAL_1080P_SPEC,
    "4k": FINAL_4K_SPEC,
}


def _hex_to_linear(hex_color: str) -> tuple[float, float, float]:
    r, g, b = hex_to_srgb(hex_color)
    return (
        srgb_to_linear_channel(r),
        srgb_to_linear_channel(g),
        srgb_to_linear_channel(b),
    )


def _set_uniform(prog: moderngl.Program, name: str, value) -> None:
    if name in prog:
        prog[name].value = value


def render_video(
    spec: RenderSpec,
    start_frame: int = 0,
    frame_count: int = TOTAL_FRAMES,
    output_path: Path | None = None,
    dry_run: bool = False,
) -> Path:
    """Validate specs, synthesize audio, run 3-pass moderngl + Skia pipeline, and encode MP4."""
    validate_all()
    validate_manifest()

    if start_frame < 0 or start_frame + frame_count > TOTAL_FRAMES:
        raise ValueError(
            f"Frame slice [{start_frame}, {start_frame + frame_count}) exceeds [0, {TOTAL_FRAMES})"
        )

    BUILD_DIR.mkdir(parents=True, exist_ok=True)
    out_mp4 = output_path or (BUILD_DIR / f"output_track_b_{spec.name}.mp4")
    wav_path = synthesize_master_wav(
        BUILD_DIR / f"audio_track_b_{spec.name}.wav",
        start_frame=start_frame,
        frame_count=frame_count,
    )

    ctx = moderngl.create_standalone_context()
    vert_src = load_glsl("fullscreen.vert")
    prog_p1 = ctx.program(vertex_shader=vert_src, fragment_shader=load_glsl("raymarch_pass.glsl"))
    prog_post = ctx.program(vertex_shader=vert_src, fragment_shader=load_glsl("post_track_b.glsl"))

    vao_p1 = ctx.vertex_array(prog_p1, [])
    vao_post = ctx.vertex_array(prog_post, [])

    ubo = ctx.buffer(reserve=1024)
    prog_p1["BoneBlock"].binding = 0
    ubo.bind_to_uniform_block(0)

    w, h = spec.width, spec.height
    bw, bh = max(1, w // 2), max(1, h // 2)

    # Pass 1 G-Buffers
    tex_p1_col = ctx.texture((w, h), 4, dtype="f2")
    tex_p1_nd = ctx.texture((w, h), 4, dtype="f2")
    tex_p1_id = ctx.texture((w, h), 1, dtype="u4")
    tex_p1_id.filter = (moderngl.NEAREST, moderngl.NEAREST)
    fbo_p1 = ctx.framebuffer(color_attachments=[tex_p1_col, tex_p1_nd, tex_p1_id])

    # Skia overlay texture (RGBA8 straight alpha)
    tex_skia = ctx.texture((w, h), 4, dtype="f1")
    tex_skia.filter = (moderngl.LINEAR, moderngl.LINEAR)
    skia_overlay = SkiaOverlayRenderer(w, h)

    # Pass 2 output (outline + rim halo + crease + Skia composite)
    tex_p2_col = ctx.texture((w, h), 4, dtype="f2")
    fbo_p2 = ctx.framebuffer(color_attachments=[tex_p2_col])

    # Half-res Kawase bloom ping-pong FBOs
    tex_bloom_a = ctx.texture((bw, bh), 4, dtype="f2")
    tex_bloom_b = ctx.texture((bw, bh), 4, dtype="f2")
    tex_bloom_a.filter = (moderngl.LINEAR, moderngl.LINEAR)
    tex_bloom_b.filter = (moderngl.LINEAR, moderngl.LINEAR)
    fbo_bloom_a = ctx.framebuffer(color_attachments=[tex_bloom_a])
    fbo_bloom_b = ctx.framebuffer(color_attachments=[tex_bloom_b])

    # Final RGBA8 FBO for direct FFmpeg readback
    tex_final = ctx.texture((w, h), 4, dtype="f1")
    fbo_final = ctx.framebuffer(color_attachments=[tex_final])

    # Bind static sampler unit slots
    _set_uniform(prog_post, "u_color_tex", 0)
    _set_uniform(prog_post, "u_normal_depth_tex", 1)
    _set_uniform(prog_post, "u_object_id_tex", 2)
    _set_uniform(prog_post, "u_skia_tex", 3)
    _set_uniform(prog_post, "u_bloom_tex", 4)

    if dry_run:
        print(
            f"[DRY RUN OK] GLSL Pass 1 + Pass 2/3 compiled on {ctx.info.get('GL_RENDERER')}; "
            f"audio={wav_path.name}; target={out_mp4}"
        )
        return out_mp4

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
        for idx in range(frame_count):
            frame_idx = start_frame + idx
            pose = evaluate_pose(frame_idx)
            cam = evaluate_camera(pose)
            pal = PALETTES[pose.shot.palette_id]

            # Upload bone UBO & Pass 1 uniforms
            bone_bytes = np.concatenate(
                [pose.hero_inv_bones.ravel(), pose.comp_inv_bones.ravel()]
            ).tobytes()
            ubo.write(bone_bytes)

            _set_uniform(prog_p1, "u_resolution", (float(w), float(h)))
            _set_uniform(prog_p1, "u_cam_pos", tuple(cam.pos.tolist()))
            _set_uniform(prog_p1, "u_cam_forward", tuple(cam.forward.tolist()))
            _set_uniform(prog_p1, "u_cam_right", tuple(cam.right.tolist()))
            _set_uniform(prog_p1, "u_cam_up", tuple(cam.up.tolist()))
            _set_uniform(prog_p1, "u_fov_tan", cam.fov_tan)
            _set_uniform(prog_p1, "u_light_dir", (0.45, 0.78, 0.44))
            _set_uniform(prog_p1, "u_cel_thresh", 0.25)
            _set_uniform(prog_p1, "u_max_steps", spec.sdf_max_steps)
            _set_uniform(prog_p1, "u_max_dist", SDF_MAX_DIST)
            _set_uniform(prog_p1, "u_scene_id", pose.scene_id)
            _set_uniform(prog_p1, "u_time", frame_idx / float(FPS))
            _set_uniform(prog_p1, "u_lever_angle", pose.lever_angle)
            _set_uniform(prog_p1, "u_door_open", pose.door_open)
            _set_uniform(prog_p1, "u_hero_center", pose.hero_center)
            _set_uniform(prog_p1, "u_comp_center", pose.comp_center)
            _set_uniform(prog_p1, "u_has_companion", 1 if pose.shot.has_companion else 0)
            _set_uniform(prog_p1, "u_eye_blink", pose.eye_blink)
            _set_uniform(prog_p1, "u_bg_primary", _hex_to_linear(pal.bg_primary))
            _set_uniform(prog_p1, "u_bg_secondary", _hex_to_linear(pal.bg_secondary))
            _set_uniform(prog_p1, "u_sky_highlight", _hex_to_linear(pal.sky_highlight))
            _set_uniform(prog_p1, "u_hero_key", _hex_to_linear(pal.hero_key))
            _set_uniform(prog_p1, "u_hero_accent", _hex_to_linear(pal.hero_accent))
            _set_uniform(prog_p1, "u_comp_key", _hex_to_linear(pal.companion_key))
            _set_uniform(prog_p1, "u_prop_key", _hex_to_linear(pal.prop_key))
            _set_uniform(prog_p1, "u_rim_halo", _hex_to_linear(pal.rim_halo))

            # Pass 1: SDF Raymarch
            fbo_p1.use()
            ctx.viewport = (0, 0, w, h)
            vao_p1.render(moderngl.TRIANGLES, vertices=3)

            # Upload Skia vector overlay
            tex_skia.write(skia_overlay.render_frame_bytes(pose))

            # Pass 2: ObjectID 4px outline + 2.5px rim halo + 1.2px crease + Skia composite
            tex_p1_col.use(location=0)
            tex_p1_nd.use(location=1)
            tex_p1_id.use(location=2)
            tex_skia.use(location=3)
            _set_uniform(prog_post, "u_pass_mode", 0)
            _set_uniform(prog_post, "u_resolution", (float(w), float(h)))
            _set_uniform(prog_post, "u_rim_halo", _hex_to_linear(pal.rim_halo))
            _set_uniform(prog_post, "u_force_rim_halo", 1 if pose.shot.rim_halo_forced else 0)
            fbo_p2.use()
            ctx.viewport = (0, 0, w, h)
            vao_post.render(moderngl.TRIANGLES, vertices=3)

            # Pass 3a: Kawase bloom prefilter (threshold 0.90) -> bloom_a
            tex_p2_col.use(location=0)
            _set_uniform(prog_post, "u_pass_mode", 1)
            _set_uniform(prog_post, "u_resolution", (float(bw), float(bh)))
            _set_uniform(prog_post, "u_bloom_thresh", BLOOM_THRESHOLD)
            fbo_bloom_a.use()
            ctx.viewport = (0, 0, bw, bh)
            vao_post.render(moderngl.TRIANGLES, vertices=3)

            # Pass 3b: 2-step Kawase blur ping-pong (0.5 -> 1.5) -> bloom_a
            for offset, src_tex, dst_fbo in (
                (0.5, tex_bloom_a, fbo_bloom_b),
                (1.5, tex_bloom_b, fbo_bloom_a),
            ):
                src_tex.use(location=0)
                _set_uniform(prog_post, "u_pass_mode", 2)
                _set_uniform(prog_post, "u_kawase_offset", offset)
                dst_fbo.use()
                vao_post.render(moderngl.TRIANGLES, vertices=3)

            # Pass 3c: Final bloom composite + Track B Rec.709 curve -> RGBA8
            flash = 0.0
            if 581 <= frame_idx <= 587:
                flash = max(0.0, 1.0 - abs(frame_idx - 584) / 3.5) * 0.85

            tex_p2_col.use(location=0)
            tex_bloom_a.use(location=4)
            _set_uniform(prog_post, "u_pass_mode", 3)
            _set_uniform(prog_post, "u_resolution", (float(w), float(h)))
            _set_uniform(prog_post, "u_flash_boost", flash)
            fbo_final.use()
            ctx.viewport = (0, 0, w, h)
            vao_post.render(moderngl.TRIANGLES, vertices=3)

            proc.stdin.write(fbo_final.read(components=4))
            if (idx + 1) % 60 == 0 or (idx + 1) == frame_count:
                elapsed_so_far = time.perf_counter() - t0
                fps_rate = (idx + 1) / max(elapsed_so_far, 1e-4)
                print(
                    f"[RENDER] {idx + 1}/{frame_count} frames "
                    f"({fps_rate:.2f} fps, {elapsed_so_far:.1f}s elapsed)",
                    flush=True,
                )

        proc.stdin.close()
        stderr = proc.stderr.read().decode("utf-8", errors="replace") if proc.stderr else ""
        rc = proc.wait()
        if rc != 0:
            raise RuntimeError(f"FFmpeg exited with code {rc}:\n{stderr}")
    finally:
        if proc.poll() is None:
            proc.kill()

    elapsed = time.perf_counter() - t0
    print(f"[BUILD OK] {frame_count} frames ({spec.width}x{spec.height}) -> {out_mp4} in {elapsed:.2f}s")
    return out_mp4


def main() -> None:
    parser = argparse.ArgumentParser(description="Plan 4 Track B pure-code GPU video builder.")
    parser.add_argument("--profile", choices=tuple(PROFILES.keys()), default="1080p")
    parser.add_argument("--start-frame", type=int, default=0)
    parser.add_argument("--frames", type=int, default=None, help="Optional frame count subset.")
    parser.add_argument("--output", type=Path, default=None)
    parser.add_argument("--audio-only", action="store_true", help="Synthesize WAV stem only.")
    parser.add_argument("--dry-run", action="store_true", help="Compile shaders and verify setup without encoding.")
    args = parser.parse_args()

    count = args.frames if args.frames is not None else (TOTAL_FRAMES - args.start_frame)
    if args.audio_only:
        wav = synthesize_master_wav(start_frame=args.start_frame, frame_count=count)
        print(f"[AUDIO ONLY OK] {wav}")
        return

    render_video(
        spec=PROFILES[args.profile],
        start_frame=args.start_frame,
        frame_count=count,
        output_path=args.output,
        dry_run=args.dry_run,
    )


if __name__ == "__main__":
    main()
