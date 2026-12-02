"""Shared skia-python color, paint, and outlined polygon drawing helpers."""

from __future__ import annotations

import skia

from config.palette_track_b import hex_to_srgb
from config.specs import INK_HEX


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


def draw_outlined_polygon(
    canvas: skia.Canvas,
    points: list[tuple[float, float]],
    fill_hex: str,
    outline_px: float = 3.0,
    halo_hex: str | None = None,
    halo_px: float = 2.0,
) -> None:
    """Draw a crisp graphic polygon with optional halo and dark ink border."""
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
    if outline_px > 0.0:
        canvas.drawPath(
            path,
            make_paint(INK_HEX, style=skia.Paint.kStroke_Style, stroke_width=outline_px * 2.0),
        )
    canvas.drawPath(path, make_paint(fill_hex))
