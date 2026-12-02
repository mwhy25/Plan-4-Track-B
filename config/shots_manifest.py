"""Shot manifest for all 16 Plan 4 Track B shots matching script/video_script.md v1.1."""

from __future__ import annotations

from dataclasses import dataclass

from config.specs import FPS, TOTAL_FRAMES


@dataclass(frozen=True)
class ShotSpec:
    """Declarative shot definition driving camera, kinematics, Skia, and audio."""

    shot_id: str
    title: str
    start_frame: int
    end_frame: int  # inclusive
    lens_mm: float
    cadence_fps: int  # 12 for 2s holds, 24 for snappy action bursts
    palette_id: str
    camera_style: str
    transition_out: str
    kinetic_overlay: str
    foot_contact_frames: tuple[int, ...] = ()
    impact_frames: tuple[int, ...] = ()
    has_companion: bool = False
    rim_halo_forced: bool = False

    @property
    def frame_count(self) -> int:
        return self.end_frame - self.start_frame + 1

    @property
    def duration_sec(self) -> float:
        return self.frame_count / FPS


SHOTS: tuple[ShotSpec, ...] = (
    ShotSpec(
        shot_id="0010",
        title="Extreme High-Angle Crane Descent",
        start_frame=0,
        end_frame=59,
        lens_mm=21.0,
        cadence_fps=24,
        palette_id="PAL_VALLEY_DAY",
        camera_style="crane_dive",
        transition_out="canopy_wipe",
        kinetic_overlay="canopy_wipe",
    ),
    ShotSpec(
        shot_id="0020",
        title="Low-Angle Worm's-Eye Tracking",
        start_frame=60,
        end_frame=107,
        lens_mm=24.0,
        cadence_fps=24,
        palette_id="PAL_VALLEY_DAY",
        camera_style="worms_eye_backtrack",
        transition_out="stride_velocity_cut",
        kinetic_overlay="wildflowers_smears",
        foot_contact_frames=(68, 80, 92, 104),
    ),
    ShotSpec(
        shot_id="0030",
        title="Side-Profile Parallax Dolly",
        start_frame=108,
        end_frame=155,
        lens_mm=50.0,
        cadence_fps=24,
        palette_id="PAL_VALLEY_DAY",
        camera_style="lateral_dolly_whip",
        transition_out="upward_whip_pan",
        kinetic_overlay="horizontal_speedlines",
        foot_contact_frames=(116, 128, 140, 150),
    ),
    ShotSpec(
        shot_id="0040",
        title="Dutch-Tilt Whip-Pan Reveal",
        start_frame=156,
        end_frame=203,
        lens_mm=28.0,
        cadence_fps=24,
        palette_id="PAL_VALLEY_DAY",
        camera_style="dutch_roll_crane_drop",
        transition_out="shoulder_settle",
        kinetic_overlay="black_birds",
        rim_halo_forced=True,
    ),
    ShotSpec(
        shot_id="0050",
        title="Over-the-Shoulder Compression",
        start_frame=204,
        end_frame=251,
        lens_mm=85.0,
        cadence_fps=12,
        palette_id="PAL_CLIFF_GOLD",
        camera_style="ots_telephoto_push",
        transition_out="focus_snap",
        kinetic_overlay="none",
        rim_halo_forced=True,
    ),
    ShotSpec(
        shot_id="0060",
        title="Orbital 180-Degree Hero Push-In",
        start_frame=252,
        end_frame=299,
        lens_mm=35.0,
        cadence_fps=24,
        palette_id="PAL_CLIFF_GOLD",
        camera_style="orbit_180_push",
        transition_out="head_whip_cut",
        kinetic_overlay="coat_smear",
        impact_frames=(292,),
    ),
    ShotSpec(
        shot_id="0070",
        title="Telephoto Extreme Close-Up",
        start_frame=300,
        end_frame=335,
        lens_mm=135.0,
        cadence_fps=12,
        palette_id="PAL_VAULT_CYAN",
        camera_style="locked_ecu",
        transition_out="blink_accent_cut",
        kinetic_overlay="eye_spark",
        impact_frames=(334,),
        rim_halo_forced=True,
    ),
    ShotSpec(
        shot_id="0080",
        title="Top-Down God's-Eye Pivot",
        start_frame=336,
        end_frame=383,
        lens_mm=35.0,
        cadence_fps=24,
        palette_id="PAL_VAULT_CYAN",
        camera_style="top_down_spin",
        transition_out="radial_gear_match",
        kinetic_overlay="shock_ring_shards",
        foot_contact_frames=(350,),
        impact_frames=(350,),
        rim_halo_forced=True,
    ),
    ShotSpec(
        shot_id="0090",
        title="Macro Insert Detail",
        start_frame=384,
        end_frame=431,
        lens_mm=100.0,
        cadence_fps=24,
        palette_id="PAL_VAULT_CYAN",
        camera_style="macro_gear_sweep",
        transition_out="lever_impact_cut",
        kinetic_overlay="lever_smear_wedge",
        impact_frames=(424,),
        rim_halo_forced=True,
    ),
    ShotSpec(
        shot_id="0100",
        title="Symmetrical Deep-Focus Wide",
        start_frame=432,
        end_frame=491,
        lens_mm=24.0,
        cadence_fps=24,
        palette_id="PAL_VAULT_DARK",
        camera_style="symmetrical_push",
        transition_out="pillar_pass_through",
        kinetic_overlay="angular_motes",
        foot_contact_frames=(468, 480),
        impact_frames=(434,),
        rim_halo_forced=True,
    ),
    ShotSpec(
        shot_id="0110",
        title="Z-Axis Fly-Through Tunneling",
        start_frame=492,
        end_frame=539,
        lens_mm=18.0,
        cadence_fps=24,
        palette_id="PAL_VAULT_DARK",
        camera_style="z_tunnel_rocket",
        transition_out="door_burst_reverse",
        kinetic_overlay="radial_speedlines",
        foot_contact_frames=(500, 512, 524),
        impact_frames=(538,),
        rim_halo_forced=True,
    ),
    ShotSpec(
        shot_id="0120",
        title="Reverse Low-Angle Threshold",
        start_frame=540,
        end_frame=587,
        lens_mm=28.0,
        cadence_fps=24,
        palette_id="PAL_CLIFF_GOLD",
        camera_style="reverse_low_tilt",
        transition_out="kawase_flash",
        kinetic_overlay="threshold_flash_wedges",
        foot_contact_frames=(548,),
        impact_frames=(540, 584),
        rim_halo_forced=True,
    ),
    ShotSpec(
        shot_id="0130",
        title="Three-Quarter Aerial Orbit",
        start_frame=588,
        end_frame=647,
        lens_mm=40.0,
        cadence_fps=24,
        palette_id="PAL_COAST_TWILIGHT",
        camera_style="diagonal_terrace_orbit",
        transition_out="petal_handoff",
        kinetic_overlay="petal_shards",
        rim_halo_forced=True,
    ),
    ShotSpec(
        shot_id="0140",
        title="Two-Shot Dynamic Diagonal",
        start_frame=648,
        end_frame=707,
        lens_mm=50.0,
        cadence_fps=12,
        palette_id="PAL_COAST_TWILIGHT",
        camera_style="diagonal_two_shot",
        transition_out="arm_sweep_punch",
        kinetic_overlay="arm_sweep_arc",
        foot_contact_frames=(676, 688),
        impact_frames=(696,),
        has_companion=True,
        rim_halo_forced=True,
    ),
    ShotSpec(
        shot_id="0150",
        title="Axial Medium Close-Up",
        start_frame=708,
        end_frame=755,
        lens_mm=75.0,
        cadence_fps=12,
        palette_id="PAL_COAST_TWILIGHT",
        camera_style="axial_mcu_ease",
        transition_out="crane_pull_start",
        kinetic_overlay="none",
        has_companion=True,
        rim_halo_forced=True,
    ),
    ShotSpec(
        shot_id="0160",
        title="Pull-Back Crane Ascent Finale",
        start_frame=756,
        end_frame=827,
        lens_mm=35.0,
        cadence_fps=12,
        palette_id="PAL_COAST_NIGHT",
        camera_style="crane_ascent_finale",
        transition_out="hold_end",
        kinetic_overlay="sky_starbursts",
        impact_frames=(800,),
        has_companion=True,
        rim_halo_forced=True,
    ),
)


def validate_manifest() -> None:
    """Assert contiguous frame coverage and valid sync markers across all 16 shots."""
    expected_start = 0
    for shot in SHOTS:
        assert shot.start_frame == expected_start, (
            f"Shot {shot.shot_id} starts at {shot.start_frame}, expected {expected_start}"
        )
        assert shot.end_frame >= shot.start_frame
        for f in shot.foot_contact_frames + shot.impact_frames:
            assert shot.start_frame <= f <= shot.end_frame, (
                f"Shot {shot.shot_id}: sync frame {f} out of range "
                f"[{shot.start_frame}, {shot.end_frame}]"
            )
        expected_start = shot.end_frame + 1
    assert expected_start == TOTAL_FRAMES, f"Total frames {expected_start} != {TOTAL_FRAMES}"


def shot_for_frame(frame_idx: int) -> tuple[ShotSpec, float]:
    """Return (ShotSpec, local_t in [0, 1]) for a global frame index."""
    for shot in SHOTS:
        if shot.start_frame <= frame_idx <= shot.end_frame:
            span = max(1, shot.frame_count - 1)
            return shot, (frame_idx - shot.start_frame) / span
    raise IndexError(f"Frame {frame_idx} out of range [0, {TOTAL_FRAMES - 1}]")
