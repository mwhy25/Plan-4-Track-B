---
name: script-writer
description: >-
  Writes and revises the production video script and 16-shot narrative breakdown
  for Plan 4 (moderngl SDF + skia-python Track B) before Phase 1 begins. Use when
  drafting, expanding, or revising the shot script, character beats, kinetic cues,
  or audio sync markers prior to Director, Producer, and Judge approval.
---

# Script Writer

Author a complete, production-ready script and shot-by-shot beat sheet tailored to the **Plan 4 Pure-Code Track B** pipeline (`moderngl` GLSL SDF raymarching + `skia-python` kinetic overlays + synthesized `numpy`/`scipy` audio).

## Inputs
- Project blueprint / shot list (e.g., the 16-shot sequence in Plan 4)
- Any revision notes from `director`, `producer`, or `judge`

## Procedure
1. **Define Story Spine & Character Arc**
   - Establish the Hero (`ObjectID = 1`, vermilion/gold) and Companion (`ObjectID = 2`, teal/white) goals, emotional arc, and visual payoff across the full runtime.
   - Ensure every action can be expressed cleanly using SDF geometry, bone `mat4` transforms, and 2D Skia vector accents (no dialogue lipsync or external 3D assets unless explicitly scoped).
2. **Write the 16-Shot Beat Sheet**
   For every shot (`0010` through `0160`), specify:
   - **Duration & Cadence:** Exact duration in seconds/frames at `24 fps`, noting `12 fps` (`2s`) pose holds vs. `24 fps` overshoot/action bursts.
   - **Action & Staging:** Hero/Companion blocking, props (`ObjectID = 3`), and world landmarks (`world_sdf.glsl`).
   - **Camera & Cut Motivation:** Lens focal length (`18mm`–`135mm`), camera move, and exact incoming/outgoing cut trigger (velocity match, whip-pan, blink accent, Kawase flash).
   - **Skia Kinetic Cues:** Speed-lines, triangular smear wedges, foreground silhouettes, petal shards, or sky star-bursts.
   - **Audio & Sync Markers:** Explicit `foot_contact_frames`, `impact_frames`, foley cues (sub-thump, FM clank, air whoosh), and score energy level (FM bass / arpeggio lead).
3. **Output Format**
   - Save the draft to `script/video_script.md` with a version header (`Draft vN`), total runtime/frame count summary table, and per-shot blocks.
   - Hand off to `director` and `producer` for review; address every `CHANGES_REQUESTED` note before submitting to `judge`.

## Validation
- Confirm all 16 shots (`0010`–`0160`) are present with contiguous frame ranges, explicit cut motivations, and zero external asset dependencies.
