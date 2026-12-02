"""Production transparent RGBA Skia overlay renderer for Plan 4 Pass 3 composite."""

from __future__ import annotations

import math

import skia

from animation.snappy_kinematics import FramePoseState
from animation.spark_field import drifting_shards, radial_sparks, sky_starbursts
from config.palette_track_b import PALETTES, TrackBPalette
from config.specs import INK_HEX
from skia_layers.draw_utils import draw_outlined_polygon, make_paint


class SkiaOverlayRenderer:
    """Renders per-frame graphic vector kinetic accents onto a transparent RGBA surface."""

    def __init__(self, width: int, height: int) -> None:
        self.width = width
        self.height = height
        self._info = skia.ImageInfo.Make(
            width,
            height,
            skia.kRGBA_8888_ColorType,
            skia.kUnpremul_AlphaType,
        )
        self._surface = skia.Surface.MakeRaster(self._info)
        self._canvas = self._surface.getCanvas()

    def render_frame_bytes(self, pose: FramePoseState) -> bytes:
        """Draw the kinetic vector layer for pose and return raw unpremultiplied RGBA bytes."""
        canvas = self._canvas
        canvas.clear(skia.Color4f(0.0, 0.0, 0.0, 0.0))

        w, h = float(self.width), float(self.height)
        shot = pose.shot
        pal = PALETTES[shot.palette_id]
        t = pose.local_t
        kind = shot.kinetic_overlay

        if kind == "canopy_wipe" and t > 0.72:
            wipe_w = w * ((t - 0.72) / 0.28) * 1.25
            canvas.drawRect(skia.Rect.MakeXYWH(w - wipe_w, 0.0, wipe_w, h), make_paint(INK_HEX))

        elif kind == "wildflowers_smears":
            self._draw_wildflowers_and_smears(canvas, w, h, pal, t)

        elif kind in ("horizontal_speedlines", "radial_speedlines"):
            self._draw_speedlines(canvas, w, h, pal, t, radial=(kind == "radial_speedlines"))

        elif kind == "black_birds":
            for i in range(6):
                bx = w * 0.12 + t * w * 0.75 + i * (w * 0.045)
                by = h * 0.22 - t * (h * 0.12) + (i % 3) * (h * 0.04)
                bird = [
                    (bx - w * 0.018, by + h * 0.009),
                    (bx, by - h * 0.014),
                    (bx + w * 0.018, by + h * 0.006),
                    (bx, by),
                ]
                draw_outlined_polygon(canvas, bird, INK_HEX, outline_px=0.0)

        elif kind == "coat_smear" and 0.62 <= t <= 0.92:
            # Trailing motion streaks on left flank without blocking torso
            for sy, dx in ((0.46, 0.14), (0.54, 0.18), (0.62, 0.12)):
                wedge = [
                    (w * 0.20, h * sy),
                    (w * (0.20 + dx), h * (sy - 0.015)),
                    (w * (0.20 + dx), h * (sy + 0.015)),
                ]
                draw_outlined_polygon(canvas, wedge, pal.hero_accent, outline_px=2.0)

        elif kind == "eye_spark" and pose.frame_idx in (319, 320, 321):
            self._draw_star(canvas, w * 0.575, h * 0.47, min(w, h) * 0.042, pal.prop_key)

        elif kind == "lever_smear_wedge":
            self._draw_impact_burst(canvas, w, h, pal, pose, center=(0.66, 0.48))

        elif kind in ("shock_ring_shards", "threshold_flash_wedges"):
            self._draw_impact_burst(canvas, w, h, pal, pose)

        elif kind == "angular_motes":
            shards = drifting_shards(20, t, seed=10, vx=0.14, vy=-0.08)
            self._draw_shards(canvas, w, h, shards, pal.prop_key)

        elif kind == "petal_shards":
            shards = drifting_shards(18, t, seed=13, vx=-0.95, vy=0.45)
            self._draw_shards(canvas, w, h, shards, pal.kinetic_accent)

        elif kind == "arm_sweep_arc" and 0.60 <= t <= 0.90:
            arc_paint = make_paint(pal.companion_key, alpha=0.85, style=skia.Paint.kStroke_Style, stroke_width=6.0)
            oval = skia.Rect.MakeXYWH(w * 0.46, h * 0.24, w * 0.28, h * 0.36)
            canvas.drawArc(oval, -140.0, 110.0, False, arc_paint)

        elif kind == "sky_starbursts" and pose.frame_idx >= 795:
            stars = sky_starbursts(float(pose.frame_idx - 795))
            for sx, sy, rad in stars:
                self._draw_star(canvas, float(sx) * w, float(sy) * h, float(rad) * min(w, h), pal.kinetic_accent)

        arr = self._surface.toarray(
            colorType=skia.kRGBA_8888_ColorType,
            alphaType=skia.kUnpremul_AlphaType,
        )
        return arr.tobytes()

    def _draw_wildflowers_and_smears(
        self, canvas: skia.Canvas, w: float, h: float, pal: TrackBPalette, t: float
    ) -> None:
        for i in range(7):
            fx = ((i * w * 0.18 - t * w * 0.85) % (w * 1.15)) - w * 0.08
            flower = [(fx, h), (fx - w * 0.02, h * 0.82), (fx + w * 0.02, h * 0.85)]
            draw_outlined_polygon(canvas, flower, pal.kinetic_accent, outline_px=2.5)
        if 0.32 <= t <= 0.46 or 0.78 <= t <= 0.94:
            smear = [(w * 0.25, h * 0.72), (w * 0.56, h * 0.65), (w * 0.48, h * 0.78)]
            draw_outlined_polygon(canvas, smear, pal.hero_key, outline_px=2.5)

    def _draw_speedlines(
        self, canvas: skia.Canvas, w: float, h: float, pal: TrackBPalette, t: float, radial: bool
    ) -> None:
        paint = make_paint(pal.kinetic_accent, alpha=0.82, style=skia.Paint.kStroke_Style, stroke_width=3.5)
        if radial:
            cx, cy = w * 0.5, h * 0.48
            for i in range(26):
                ang = (i / 26.0) * math.pi * 2.0 + t * 0.35
                r0 = min(w, h) * (0.20 + 0.06 * (i % 3))
                r1 = max(w, h) * 0.78
                canvas.drawLine(
                    cx + math.cos(ang) * r0,
                    cy + math.sin(ang) * r0,
                    cx + math.cos(ang) * r1,
                    cy + math.sin(ang) * r1,
                    paint,
                )
        else:
            whip = max(0.0, (t - 0.82) / 0.18)
            for i in range(16):
                yy = (i + 0.5) * (h / 16.0)
                x0 = (i * w * 0.14 - t * w * 1.2) % w
                canvas.drawLine(x0, yy, x0 - w * 0.14, yy - whip * h * 0.16, paint)

    def _draw_impact_burst(
        self,
        canvas: skia.Canvas,
        w: float,
        h: float,
        pal: TrackBPalette,
        pose: FramePoseState,
        center: tuple[float, float] = (0.5, 0.5),
    ) -> None:
        if not pose.shot.impact_frames:
            return
        nearest = min(pose.shot.impact_frames, key=lambda imp: abs(pose.frame_idx - imp))
        elapsed = pose.frame_idx - nearest
        if 0 <= elapsed <= 12:
            cx_off = center[0] - 0.5
            cy_off = center[1] - 0.5
            sparks = radial_sparks(12, float(elapsed), seed=int(pose.shot.shot_id))
            for sx, sy, ang, length in sparks:
                px, py = (float(sx) + cx_off) * w, (float(sy) + cy_off) * h
                dx, dy = math.cos(float(ang)) * float(length) * w, math.sin(float(ang)) * float(length) * w
                nx, ny = -math.sin(float(ang)) * (h * 0.012), math.cos(float(ang)) * (h * 0.012)
                wedge = [(px - nx, py - ny), (px + dx, py + dy), (px + nx, py + ny)]
                draw_outlined_polygon(canvas, wedge, pal.kinetic_accent, outline_px=2.0)

    def _draw_shards(self, canvas: skia.Canvas, w: float, h: float, shards, fill_hex: str) -> None:
        for sx, sy, ang, size in shards:
            px, py = float(sx) * w, float(sy) * h
            dx = math.cos(float(ang)) * float(size) * w
            dy = math.sin(float(ang)) * float(size) * w
            nx = -math.sin(float(ang)) * float(size) * h * 0.35
            ny = math.cos(float(ang)) * float(size) * h * 0.35
            tri = [(px, py), (px - dx + nx, py - dy + ny), (px - dx * 0.6 - nx, py - dy * 0.6 - ny)]
            draw_outlined_polygon(canvas, tri, fill_hex, outline_px=1.8)

    def _draw_star(self, canvas: skia.Canvas, cx: float, cy: float, rad: float, fill_hex: str) -> None:
        pts = [
            (cx, cy - rad),
            (cx + rad * 0.22, cy - rad * 0.22),
            (cx + rad, cy),
            (cx + rad * 0.22, cy + rad * 0.22),
            (cx, cy + rad),
            (cx - rad * 0.22, cy + rad * 0.22),
            (cx - rad, cy),
            (cx - rad * 0.22, cy - rad * 0.22),
        ]
        draw_outlined_polygon(canvas, pts, fill_hex, outline_px=1.5)
