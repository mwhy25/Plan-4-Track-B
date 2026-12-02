"""Phase 1 high-contrast graphic silhouette animatic renderer using skia-python + FFmpeg."""

from __future__ import annotations

import math
import subprocess
import time
from pathlib import Path

import skia

from config.palette_track_b import PALETTES, TrackBPalette, hex_to_srgb, validate_all
from config.shots_manifest import SHOTS, ShotSpec, shot_for_frame, validate_manifest
from config.specs import BUILD_DIR, FPS, INK_HEX, PREVIZ_SPEC, TOTAL_FRAMES


def skia_color(hex_color: str, alpha: float = 1.0) -> int:
    """Convert #RRGGBB hex string and [0, 1] alpha to an ARGB skia Color int."""
    r, g, b = hex_to_srgb(hex_color)
    return skia.ColorSetARGB(
        max(0, min(255, round(alpha * 255))),
        max(0, min(255, round(r * 255))),
        max(0, min(255, round(g * 255))),
        max(0, min(255, round(b * 255))),
    )


def make_paint(
    hex_color: str,
    alpha: float = 1.0,
    style: skia.Paint.Style = skia.Paint.kFill_Style,
    stroke_width: float = 0.0,
) -> skia.Paint:
    """Create an antialiased Skia paint."""
    paint = skia.Paint(
        Color=skia_color(hex_color, alpha),
        AntiAlias=True,
        Style=style,
    )
    if stroke_width > 0.0:
        paint.setStrokeWidth(stroke_width)
        paint.setStrokeJoin(skia.Paint.kMiter_Join)
    return paint


def quantized_progress(shot: ShotSpec, global_frame: int, local_t: float) -> float:
    """Quantize motion to 12 fps (step=2) during pose-hold shots for snappy timing."""
    if shot.cadence_fps == 12:
        local_idx = global_frame - shot.start_frame
        held_idx = (local_idx // 2) * 2
        span = max(1, shot.frame_count - 1)
        return min(1.0, held_idx / span)
    return local_t


def draw_outlined_polygon(
    canvas: skia.Canvas,
    points: list[tuple[float, float]],
    fill_hex: str,
    outline_px: float = 4.0,
    halo_hex: str | None = None,
    halo_px: float = 2.5,
) -> None:
    """Draw a graphic polygon with optional bright rim halo and 4px ink contour."""
    path = skia.Path()
    path.moveTo(*points[0])
    for x, y in points[1:]:
        path.lineTo(x, y)
    path.close()

    if halo_hex is not None:
        canvas.drawPath(
            path,
            make_paint(halo_hex, style=skia.Paint.kStroke_Style, stroke_width=outline_px + halo_px * 2.0),
        )
    canvas.drawPath(path, make_paint(INK_HEX, style=skia.Paint.kStroke_Style, stroke_width=outline_px * 2.0))
    canvas.drawPath(path, make_paint(fill_hex))


def draw_character_silhouette(
    canvas: skia.Canvas,
    cx: float,
    cy: float,
    scale: float,
    fill_hex: str,
    accent_hex: str,
    halo_hex: str | None,
    stride_phase: float,
    lean_deg: float = 10.0,
) -> None:
    """Draw stylized angular Track B silhouette with flowing scarf and stride."""
    canvas.save()
    canvas.translate(cx, cy)
    canvas.scale(scale, scale)
    canvas.rotate(lean_deg)

    # Flowing angular scarf
    wave = math.sin(stride_phase * 2.0) * 14.0
    scarf = [
        (-10.0, -78.0),
        (-95.0, -92.0 + wave),
        (-135.0, -68.0 - wave * 0.5),
        (-78.0, -56.0 + wave * 0.3),
        (-8.0, -60.0),
    ]
    draw_outlined_polygon(canvas, scarf, accent_hex, outline_px=3.5, halo_hex=halo_hex)

    # Striding legs
    leg_swing = math.sin(stride_phase) * 28.0
    back_leg = [(-8.0, -8.0), (-26.0 - leg_swing, 58.0), (-8.0 - leg_swing, 62.0), (6.0, -6.0)]
    front_leg = [(4.0, -8.0), (24.0 + leg_swing, 58.0), (42.0 + leg_swing, 56.0), (16.0, -8.0)]
    draw_outlined_polygon(canvas, back_leg, accent_hex, outline_px=3.5, halo_hex=halo_hex)
    draw_outlined_polygon(canvas, front_leg, fill_hex, outline_px=3.5, halo_hex=halo_hex)

    # Angular torso coat
    coat = [
        (-22.0, -72.0),
        (18.0, -74.0),
        (30.0, -4.0),
        (-34.0, 4.0),
    ]
    draw_outlined_polygon(canvas, coat, fill_hex, outline_px=4.0, halo_hex=halo_hex)

    # Stylized head
    head_rect = skia.Rect.MakeXYWH(-18.0, -114.0, 36.0, 38.0)
    if halo_hex is not None:
        canvas.drawOval(head_rect, make_paint(halo_hex, style=skia.Paint.kStroke_Style, stroke_width=9.0))
    canvas.drawOval(head_rect, make_paint(INK_HEX, style=skia.Paint.kStroke_Style, stroke_width=7.0))
    canvas.drawOval(head_rect, make_paint(fill_hex))

    canvas.restore()


def draw_backdrop(
    canvas: skia.Canvas,
    w: int,
    h: int,
    shot: ShotSpec,
    pal: TrackBPalette,
    t: float,
) -> None:
    """Draw Track B low-saturation world blocking + upper sky tier."""
    canvas.drawRect(skia.Rect.MakeWH(w, h), make_paint(pal.bg_primary))

    # Upper stepped cloud band strictly above character horizon in daylight valley
    if shot.shot_id in ("0010", "0020", "0030", "0040"):
        sky_h = h * (0.28 if shot.shot_id != "0040" else 0.45)
        canvas.drawRect(skia.Rect.MakeWH(w, sky_h), make_paint(pal.sky_highlight))
        # Stepped graphic cloud blocks
        for idx in range(4):
            cx = ((idx * 360.0 - t * 90.0) % (w + 300)) - 150.0
            canvas.drawRect(
                skia.Rect.MakeXYWH(cx, sky_h - 48.0 + (idx % 2) * 20.0, 240.0, 56.0),
                make_paint(pal.bg_secondary),
            )

    # Faceted world silhouettes per act
    if shot.shot_id in ("0010", "0020", "0030"):
        slope = skia.Path()
        slope.moveTo(0, h * 0.62)
        slope.lineTo(w * 0.55, h * 0.52)
        slope.lineTo(w, h * 0.64)
        slope.lineTo(w, h)
        slope.lineTo(0, h)
        slope.close()
        canvas.drawPath(slope, make_paint(pal.bg_secondary))

        if shot.shot_id == "0030":
            # Stark black SDF fence posts
            for i in range(6):
                px = ((i * 260.0 - t * 620.0) % (w + 260)) - 80.0
                canvas.drawRect(skia.Rect.MakeXYWH(px, h * 0.46, 20.0, h * 0.34), make_paint(INK_HEX))

    elif shot.shot_id == "0040":
        # Rotating geometric wind turbine
        cx, cy = w * 0.68, h * 0.38
        canvas.drawRect(skia.Rect.MakeXYWH(cx - 10, cy, 20, h * 0.65), make_paint(INK_HEX))
        for b in range(3):
            ang = t * math.pi * 1.8 + b * (2.0 * math.pi / 3.0)
            bx = cx + math.cos(ang) * 190.0
            by = cy + math.sin(ang) * 190.0
            canvas.drawLine(cx, cy, bx, by, make_paint(INK_HEX, style=skia.Paint.kStroke_Style, stroke_width=14.0))

    elif shot.shot_id in ("0050", "0060", "0120"):
        # Cliffside golden archway silhouette
        arch_w = 240.0 + t * 90.0
        arch_rect = skia.Rect.MakeXYWH(w * 0.5 - arch_w * 0.5, h * 0.24, arch_w, h * 0.60)
        canvas.drawRect(arch_rect, make_paint(pal.prop_key, alpha=0.85))
        canvas.drawRect(arch_rect, make_paint(INK_HEX, style=skia.Paint.kStroke_Style, stroke_width=6.0))

    elif shot.shot_id in ("0080", "0090"):
        # Voronoi ring / involute brass gear motif
        cx, cy = w * 0.5, h * 0.5
        rot = t * math.pi * 0.8
        ring_paint = make_paint(pal.prop_key, style=skia.Paint.kStroke_Style, stroke_width=18.0)
        canvas.drawCircle(cx, cy, 210.0, ring_paint)
        for tooth in range(12):
            ang = rot + tooth * (2.0 * math.pi / 12.0)
            tx = cx + math.cos(ang) * 235.0
            ty = cy + math.sin(ang) * 235.0
            canvas.drawCircle(tx, ty, 18.0, make_paint(pal.prop_key))

    elif shot.shot_id in ("0100", "0110"):
        # Symmetrical corridor perspective pillars & shadow shafts
        vp_x, vp_y = w * 0.5, h * 0.46
        for i in range(4):
            depth = ((i / 4.0 + t * 1.4) % 1.0)
            spread = 90.0 + depth * 520.0
            pillar_w = 26.0 + depth * 64.0
            for sign in (-1.0, 1.0):
                px = vp_x + sign * spread - pillar_w * 0.5
                canvas.drawRect(skia.Rect.MakeXYWH(px, 0, pillar_w, h), make_paint(pal.bg_secondary))
                canvas.drawRect(
                    skia.Rect.MakeXYWH(px, 0, pillar_w, h),
                    make_paint(INK_HEX, style=skia.Paint.kStroke_Style, stroke_width=3.0),
                )
        canvas.drawCircle(vp_x, vp_y, 38.0 + t * 140.0, make_paint(pal.sky_highlight, alpha=0.85))

    elif shot.shot_id in ("0130", "0140", "0150", "0160"):
        # Coastal cliffside steps descending bottom-left to upper-right
        for step_i in range(5):
            sx = w * (0.45 + step_i * 0.11)
            sy = h * (0.84 - step_i * 0.09)
            canvas.drawRect(skia.Rect.MakeXYWH(sx, sy, w - sx, h - sy), make_paint(pal.bg_secondary))
            canvas.drawLine(sx, sy, w, sy, make_paint(INK_HEX, style=skia.Paint.kStroke_Style, stroke_width=4.0))


def draw_kinetic_overlay(
    canvas: skia.Canvas,
    w: int,
    h: int,
    shot: ShotSpec,
    pal: TrackBPalette,
    t: float,
    global_frame: int,
) -> None:
    """Draw shot-specific Skia vector kinetics (speed-lines, smears, shards, bursts)."""
    kind = shot.kinetic_overlay
    if kind == "canopy_wipe" and t > 0.72:
        wipe_w = w * ((t - 0.72) / 0.28) * 1.25
        canvas.drawRect(skia.Rect.MakeXYWH(w - wipe_w, 0, wipe_w, h), make_paint(INK_HEX))

    elif kind == "wildflowers_smears":
        for i in range(7):
            fx = ((i * 230.0 - t * 880.0) % (w + 200)) - 100.0
            flower = [(fx, h), (fx - 26.0, h - 125.0), (fx + 26.0, h - 110.0)]
            draw_outlined_polygon(canvas, flower, pal.kinetic_accent, outline_px=3.0)

    elif kind in ("horizontal_speedlines", "radial_speedlines"):
        cx, cy = w * 0.5, h * 0.48
        line_paint = make_paint(pal.kinetic_accent, alpha=0.85, style=skia.Paint.kStroke_Style, stroke_width=4.0)
        count = 16 if kind == "horizontal_speedlines" else 24
        for i in range(count):
            if kind == "horizontal_speedlines":
                yy = (i + 0.5) * (h / count)
                x0 = ((i * 190.0 - t * 1400.0) % w)
                canvas.drawLine(x0, yy, x0 - 180.0, yy - (t > 0.82) * 120.0, line_paint)
            else:
                ang = (i / count) * math.pi * 2.0 + t * 0.4
                r0 = 150.0 + ((i % 3) * 45.0)
                r1 = 760.0
                canvas.drawLine(
                    cx + math.cos(ang) * r0,
                    cy + math.sin(ang) * r0,
                    cx + math.cos(ang) * r1,
                    cy + math.sin(ang) * r1,
                    line_paint,
                )

    elif kind == "black_birds":
        for i in range(6):
            bx = w * 0.12 + t * w * 0.75 + i * 58.0
            by = h * 0.22 - t * 90.0 + (i % 3) * 28.0
            bird = [(bx - 22.0, by + 6.0), (bx, by - 10.0), (bx + 22.0, by + 4.0), (bx, by)]
            draw_outlined_polygon(canvas, bird, INK_HEX, outline_px=1.5)

    elif kind in ("shock_ring_shards", "lever_smear_wedge", "threshold_flash_wedges"):
        is_hit = any(abs(global_frame - imp) <= 8 for imp in shot.impact_frames)
        if is_hit:
            cx, cy = w * 0.5, h * 0.5
            for i in range(10):
                ang = (i / 10.0) * math.pi * 2.0 + 0.2
                r0 = 70.0 + t * 140.0
                r1 = r0 + 140.0
                wedge = [
                    (cx + math.cos(ang - 0.08) * r0, cy + math.sin(ang - 0.08) * r0),
                    (cx + math.cos(ang) * r1, cy + math.sin(ang) * r1),
                    (cx + math.cos(ang + 0.08) * r0, cy + math.sin(ang + 0.08) * r0),
                ]
                draw_outlined_polygon(canvas, wedge, pal.kinetic_accent, outline_px=2.5)

    elif kind == "petal_shards":
        for i in range(14):
            px = w - ((t * 950.0 + i * 165.0) % (w + 260)) + 130.0
            py = ((t * 520.0 + i * 115.0) % (h + 180)) - 90.0
            shard = [(px, py), (px - 44.0, py + 14.0), (px - 18.0, py + 30.0)]
            draw_outlined_polygon(canvas, shard, pal.kinetic_accent, outline_px=2.0)

    elif kind == "sky_starbursts" and global_frame >= 795:
        alpha = min(1.0, (global_frame - 795) / 14.0)
        for sx, sy, rad in ((w * 0.24, h * 0.18, 28.0), (w * 0.52, h * 0.12, 36.0), (w * 0.78, h * 0.22, 24.0)):
            star = [
                (sx, sy - rad),
                (sx + rad * 0.22, sy - rad * 0.22),
                (sx + rad, sy),
                (sx + rad * 0.22, sy + rad * 0.22),
                (sx, sy + rad),
                (sx - rad * 0.22, sy + rad * 0.22),
                (sx - rad, sy),
                (sx - rad * 0.22, sy - rad * 0.22),
            ]
            path = skia.Path()
            path.moveTo(*star[0])
            for pt in star[1:]:
                path.lineTo(*pt)
            path.close()
            canvas.drawPath(path, make_paint(pal.kinetic_accent, alpha=alpha))


HUD_FONT = skia.Font(skia.Typeface("Arial"), 18.0)


def draw_hud(canvas: skia.Canvas, w: int, h: int, shot: ShotSpec, global_frame: int) -> None:
    """Draw clean shot/timecode/sync HUD bar for Phase 1 editorial review."""
    canvas.drawRect(skia.Rect.MakeXYWH(0, 0, w, 40), make_paint(INK_HEX, alpha=0.82))
    label = (
        f"SHOT {shot.shot_id} | {shot.title} | {shot.lens_mm:.0f}mm | "
        f"{shot.cadence_fps}fps | {shot.palette_id} | F {global_frame:03d}/{TOTAL_FRAMES - 1}"
    )
    canvas.drawString(label, 18.0, 26.0, HUD_FONT, make_paint("#FFFFFF"))

    if global_frame in shot.foot_contact_frames:
        canvas.drawCircle(w - 72.0, 20.0, 10.0, make_paint("#FFA61E"))
        canvas.drawString("STEP", w - 54.0, 26.0, HUD_FONT, make_paint("#FFA61E"))
    if global_frame in shot.impact_frames:
        canvas.drawCircle(w - 170.0, 20.0, 10.0, make_paint("#17F2FF"))
        canvas.drawString("HIT!", w - 152.0, 26.0, HUD_FONT, make_paint("#17F2FF"))


def render_previz(output_path: Path | None = None) -> Path:
    """Validate Track B palettes + manifest and render the Phase 1 Skia animatic MP4."""
    validate_all()
    validate_manifest()

    BUILD_DIR.mkdir(parents=True, exist_ok=True)
    out_mp4 = output_path or (BUILD_DIR / "previz_track_b.mp4")

    w, h = PREVIZ_SPEC.width, PREVIZ_SPEC.height
    info = skia.ImageInfo.Make(w, h, skia.kRGBA_8888_ColorType, skia.kUnpremul_AlphaType)
    surface = skia.Surface.MakeRaster(info)
    canvas = surface.getCanvas()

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
        "-c:v",
        "libx264",
        "-crf",
        str(PREVIZ_SPEC.crf),
        "-pix_fmt",
        "yuv420p",
        str(out_mp4),
    ]

    t0 = time.perf_counter()
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=subprocess.PIPE)
    assert proc.stdin is not None

    try:
        for frame_idx in range(TOTAL_FRAMES):
            shot, local_t = shot_for_frame(frame_idx)
            pal = PALETTES[shot.palette_id]
            t = quantized_progress(shot, frame_idx, local_t)

            draw_backdrop(canvas, w, h, shot, pal, t)

            halo = pal.rim_halo if shot.rim_halo_forced else None
            # Character staging per shot archetype
            if shot.shot_id == "0070":
                # Telephoto ECU eyes
                eye_y = h * 0.48
                blink_scale = 0.12 if frame_idx == 334 else 1.0
                for ex in (w * 0.38, w * 0.62):
                    rect = skia.Rect.MakeXYWH(ex - 58, eye_y - 26 * blink_scale, 116, 52 * blink_scale)
                    canvas.drawOval(rect, make_paint(INK_HEX, style=skia.Paint.kStroke_Style, stroke_width=8.0))
                    canvas.drawOval(rect, make_paint(pal.prop_key))
            elif shot.shot_id in ("0140", "0150", "0160"):
                # Two-shot staging: Vermilion Hero lower-left, Ice-Teal Companion upper-right
                pull = 1.0 - 0.62 * t if shot.shot_id == "0160" else (1.35 if shot.shot_id == "0150" else 1.0)
                hero_x = w * (0.34 if shot.shot_id != "0160" else 0.44)
                hero_y = h * (0.64 if shot.shot_id != "0160" else 0.64 - 0.08 * t)
                comp_x = w * (0.66 if shot.shot_id != "0160" else 0.58)
                comp_y = h * (0.48 if shot.shot_id != "0160" else 0.56 - 0.08 * t)
                draw_character_silhouette(canvas, hero_x, hero_y, 1.35 * pull, pal.hero_key, pal.hero_accent, halo, 0.2, 6.0)
                draw_character_silhouette(canvas, comp_x, comp_y, 1.30 * pull, pal.companion_key, "#FFFFFF", halo, t * 4.0, -4.0)
            else:
                hero_x = w * (0.18 + 0.64 * t if shot.shot_id in ("0030", "0100") else 0.50)
                hero_y = h * (0.64 if shot.shot_id != "0080" else 0.30 + 0.25 * min(1.0, t * 2.2))
                scale = 1.45 if shot.shot_id in ("0050", "0060", "0120") else (0.75 + 0.85 * t if shot.shot_id == "0110" else 1.15)
                draw_character_silhouette(
                    canvas,
                    hero_x,
                    hero_y,
                    scale,
                    pal.hero_key,
                    pal.hero_accent,
                    halo,
                    t * 10.0,
                    lean_deg=14.0 if shot.cadence_fps == 24 else 4.0,
                )

            draw_kinetic_overlay(canvas, w, h, shot, pal, t, frame_idx)
            draw_hud(canvas, w, h, shot, frame_idx)

            proc.stdin.write(surface.toarray(colorType=skia.kRGBA_8888_ColorType, alphaType=skia.kUnpremul_AlphaType).tobytes())

        proc.stdin.close()
        stderr = proc.stderr.read().decode("utf-8", errors="replace") if proc.stderr else ""
        rc = proc.wait()
        if rc != 0:
            raise RuntimeError(f"FFmpeg exited with code {rc}:\n{stderr}")
    finally:
        if proc.poll() is None:
            proc.kill()

    elapsed = time.perf_counter() - t0
    print(f"[PHASE 1 OK] Rendered {TOTAL_FRAMES} frames -> {out_mp4} in {elapsed:.2f}s")
    return out_mp4


if __name__ == "__main__":
    render_previz()
