"""Global render specifications, budgets, and ObjectID constants for Plan 4."""

from dataclasses import dataclass
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
BUILD_DIR = ROOT_DIR / "build"
SHADERS_DIR = ROOT_DIR / "shaders"

FPS: int = 24
TOTAL_FRAMES: int = 828
DURATION_SECONDS: float = TOTAL_FRAMES / FPS  # 34.50s

# Integer ObjectID attachment constants (Pass 1 -> Pass 2)
OBJ_WORLD: int = 0
OBJ_HERO: int = 1
OBJ_COMPANION: int = 2
OBJ_PROPS: int = 3

# Raymarch & Track B post-processing constants
SDF_MAX_STEPS: int = 96
SDF_MAX_DIST: float = 140.0
SDF_SURFACE_EPS: float = 0.0015

OUTLINE_PX: float = 4.0
CREASE_PX: float = 1.2
RIM_HALO_PX: float = 2.5
DARK_BG_Y_THRESHOLD: float = 0.25
BLOOM_THRESHOLD: float = 0.90
HALFTONE_LIT_THRESHOLD: float = 0.45

INK_HEX: str = "#0B0D14"


@dataclass(frozen=True)
class RenderSpec:
    """Resolution and quality profile for previz, draft, or final output."""

    name: str
    width: int
    height: int
    fps: int = FPS
    crf: int = 15
    sdf_max_steps: int = SDF_MAX_STEPS


PREVIZ_SPEC = RenderSpec(name="previz", width=1280, height=720, crf=18, sdf_max_steps=64)
DRAFT_SPEC = RenderSpec(name="draft", width=960, height=540, crf=18, sdf_max_steps=72)
FINAL_1080P_SPEC = RenderSpec(name="final_1080p", width=1920, height=1080, crf=15, sdf_max_steps=96)
FINAL_4K_SPEC = RenderSpec(name="final_4k", width=3840, height=2160, crf=14, sdf_max_steps=96)
