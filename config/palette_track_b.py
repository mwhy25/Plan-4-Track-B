"""Track B high-chroma palette presets with strict Rec.709 luminance & hue gates."""

from __future__ import annotations

import colorsys
from dataclasses import dataclass


def hex_to_srgb(hex_color: str) -> tuple[float, float, float]:
    """Convert #RRGGBB hex string to normalized sRGB floats in [0, 1]."""
    cleaned = hex_color.lstrip("#")
    if len(cleaned) != 6:
        raise ValueError(f"Expected #RRGGBB hex color, got {hex_color!r}")
    r = int(cleaned[0:2], 16) / 255.0
    g = int(cleaned[2:4], 16) / 255.0
    b = int(cleaned[4:6], 16) / 255.0
    return (r, g, b)


def srgb_to_linear_channel(c: float) -> float:
    """Convert an sRGB channel to linear light using IEC 61966-2-1."""
    if c <= 0.04045:
        return c / 12.92
    return ((c + 0.055) / 1.055) ** 2.4


def relative_luminance(hex_color: str) -> float:
    """Compute Rec.709 linear relative luminance Y in [0, 1]."""
    r, g, b = hex_to_srgb(hex_color)
    rl = srgb_to_linear_channel(r)
    gl = srgb_to_linear_channel(g)
    bl = srgb_to_linear_channel(b)
    return 0.2126 * rl + 0.7152 * gl + 0.0722 * bl


def hsv_of(hex_color: str) -> tuple[float, float, float]:
    """Return (hue, saturation, value) in [0, 1] for an #RRGGBB color."""
    r, g, b = hex_to_srgb(hex_color)
    return colorsys.rgb_to_hsv(r, g, b)


def circular_hue_distance(h1: float, h2: float) -> float:
    """Shortest angular distance between two normalized hues in [0, 0.5]."""
    diff = abs((h1 % 1.0) - (h2 % 1.0))
    return min(diff, 1.0 - diff)


@dataclass(frozen=True)
class TrackBPalette:
    """Color swatch bundle for a shot environment in Track B."""

    name: str
    bg_primary: str
    bg_secondary: str
    sky_highlight: str
    hero_key: str
    hero_accent: str
    companion_key: str
    prop_key: str
    rim_halo: str
    kinetic_accent: str
    has_companion: bool = False

    def validate(self) -> dict[str, float]:
        """Verify luminance separation, saturation gates, and hue opposition."""
        y_bg = relative_luminance(self.bg_primary)
        y_bg2 = relative_luminance(self.bg_secondary)
        y_hero = relative_luminance(self.hero_key)
        y_comp = relative_luminance(self.companion_key)
        y_prop = relative_luminance(self.prop_key)
        y_sky = relative_luminance(self.sky_highlight)

        h_hero, s_hero, _ = hsv_of(self.hero_key)
        h_bg, s_bg, _ = hsv_of(self.bg_primary)
        _, s_bg2, _ = hsv_of(self.bg_secondary)
        _, s_comp, _ = hsv_of(self.companion_key)
        _, s_prop, _ = hsv_of(self.prop_key)

        dy_hero_bg = abs(y_hero - y_bg)
        dy_hero_bg2 = abs(y_hero - y_bg2)
        dy_comp_bg = abs(y_comp - y_bg)
        dy_hero_comp = abs(y_hero - y_comp)
        dy_prop_bg = abs(y_prop - y_bg)

        target_opp_hue = (h_hero + 0.5) % 1.0
        opp_hue_err = circular_hue_distance(h_bg, target_opp_hue)

        assert dy_hero_bg >= 0.40, (
            f"{self.name}: |Y_hero - Y_bg_primary|={dy_hero_bg:.3f} < 0.40"
        )
        assert dy_hero_bg2 >= 0.40, (
            f"{self.name}: |Y_hero - Y_bg_secondary|={dy_hero_bg2:.3f} < 0.40"
        )
        assert dy_prop_bg >= 0.40, (
            f"{self.name}: |Y_prop - Y_bg_primary|={dy_prop_bg:.3f} < 0.40"
        )
        assert s_hero >= 0.75, f"{self.name}: hero saturation {s_hero:.3f} < 0.75"
        assert s_prop >= 0.75, f"{self.name}: prop saturation {s_prop:.3f} < 0.75"
        assert s_bg <= 0.45, f"{self.name}: bg_primary saturation {s_bg:.3f} > 0.45"
        assert s_bg2 <= 0.45, f"{self.name}: bg_secondary saturation {s_bg2:.3f} > 0.45"
        assert opp_hue_err <= 0.08, (
            f"{self.name}: bg hue {h_bg:.3f} not complementary to hero {h_hero:.3f} "
            f"(target {target_opp_hue:.3f}, err={opp_hue_err:.3f})"
        )

        if self.has_companion:
            assert dy_comp_bg >= 0.40, (
                f"{self.name}: |Y_comp - Y_bg|={dy_comp_bg:.3f} < 0.40"
            )
            assert dy_hero_comp >= 0.25, (
                f"{self.name}: |Y_hero - Y_comp|={dy_hero_comp:.3f} < 0.25"
            )
            assert s_comp >= 0.75, f"{self.name}: companion saturation {s_comp:.3f} < 0.75"

        return {
            "y_bg": y_bg,
            "y_hero": y_hero,
            "y_comp": y_comp,
            "y_sky": y_sky,
            "dy_hero_bg": dy_hero_bg,
            "dy_hero_comp": dy_hero_comp,
            "s_hero": s_hero,
            "s_bg": s_bg,
            "opp_hue_err": opp_hue_err,
        }


# High-chroma Hero Vermilion-Amber (#FFA61E -> H~0.10, S=0.88, Y_lin~0.49)
# Complementary Cobalt/Indigo BG (H~0.58-0.63, S<=0.43, Y_lin~0.04-0.08)
# High-luminance Companion Ice-Teal (#24FFF0 -> S=0.86, Y_lin~0.79)
PALETTES: dict[str, TrackBPalette] = {
    "PAL_VALLEY_DAY": TrackBPalette(
        name="PAL_VALLEY_DAY",
        bg_primary="#344257",
        bg_secondary="#2E4742",
        sky_highlight="#EDF6FF",
        hero_key="#FFA61E",
        hero_accent="#FF2E1F",
        companion_key="#24FFF0",
        prop_key="#FFCB2E",
        rim_halo="#FFE45E",
        kinetic_accent="#FF2B4E",
        has_companion=False,
    ),
    "PAL_CLIFF_GOLD": TrackBPalette(
        name="PAL_CLIFF_GOLD",
        bg_primary="#303B4F",
        bg_secondary="#293242",
        sky_highlight="#FFF3C4",
        hero_key="#FFA61E",
        hero_accent="#FF361F",
        companion_key="#24FFF0",
        prop_key="#FFD43B",
        rim_halo="#FFF08A",
        kinetic_accent="#FFB703",
        has_companion=False,
    ),
    "PAL_VAULT_CYAN": TrackBPalette(
        name="PAL_VAULT_CYAN",
        bg_primary="#2D374A",
        bg_secondary="#252C3D",
        sky_highlight="#C7FBFF",
        hero_key="#FFA21A",
        hero_accent="#FF331F",
        companion_key="#24FFF0",
        prop_key="#17F2FF",
        rim_halo="#4DF7FF",
        kinetic_accent="#17F2FF",
        has_companion=False,
    ),
    "PAL_VAULT_DARK": TrackBPalette(
        name="PAL_VAULT_DARK",
        bg_primary="#232B3B",
        bg_secondary="#202736",
        sky_highlight="#FFF8DC",
        hero_key="#FFA21A",
        hero_accent="#FF331F",
        companion_key="#24FFF0",
        prop_key="#17F2FF",
        rim_halo="#FFF4B8",
        kinetic_accent="#FFFFFF",
        has_companion=False,
    ),
    "PAL_COAST_TWILIGHT": TrackBPalette(
        name="PAL_COAST_TWILIGHT",
        bg_primary="#2B3547",
        bg_secondary="#262F40",
        sky_highlight="#FFDFD6",
        hero_key="#FFA21A",
        hero_accent="#FF331F",
        companion_key="#24FFF0",
        prop_key="#FFCB2E",
        rim_halo="#FFE270",
        kinetic_accent="#FF2E63",
        has_companion=True,
    ),
    "PAL_COAST_NIGHT": TrackBPalette(
        name="PAL_COAST_NIGHT",
        bg_primary="#232B3B",
        bg_secondary="#1E2533",
        sky_highlight="#F5FBFF",
        hero_key="#FFA21A",
        hero_accent="#FF331F",
        companion_key="#24FFF0",
        prop_key="#FFD43B",
        rim_halo="#FFF394",
        kinetic_accent="#70FFF5",
        has_companion=True,
    ),
}


def validate_all() -> dict[str, dict[str, float]]:
    """Run Track B palette validation across every preset and return metrics."""
    results: dict[str, dict[str, float]] = {}
    for key, palette in PALETTES.items():
        results[key] = palette.validate()
    return results


if __name__ == "__main__":
    summary = validate_all()
    for name, m in summary.items():
        print(
            f"[PASS] {name:18s} | Y_bg={m['y_bg']:.3f} Y_hero={m['y_hero']:.3f} "
            f"|dY|={m['dy_hero_bg']:.3f} |Y_h-Y_c|={m['dy_hero_comp']:.3f} "
            f"S_hero={m['s_hero']:.2f} S_bg={m['s_bg']:.2f} hue_err={m['opp_hue_err']:.3f}"
        )
