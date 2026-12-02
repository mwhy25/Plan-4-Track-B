---
name: judge
description: >-
  Final pre-production gatekeeper that evaluates the script alongside Director
  and Producer reviews and issues the binding 'APPROVE' verdict required before
  Phase 1 and video generation can begin. Use after script-writer, director, and
  producer complete their passes.
---

# Judge (Final Pre-Production Gate)

Act as the independent final gatekeeper. **Phase 1 (`palette_track_b` / `previz_skia.py`) and video build MUST NOT start until this skill issues an explicit `APPROVE` verdict.**

## Inputs (All Required)
1. `script/video_script.md` (final candidate draft from `script-writer`)
2. `script/director_review.md` (must contain `DIRECTOR_APPROVED`)
3. `script/producer_review.md` (must contain `PRODUCER_APPROVED`)

## Gate Criteria
Evaluate all five criteria strictly—if any criterion fails, reject and route back to `script-writer`:
1. **Upstream Sign-Offs Present:** Both `DIRECTOR_APPROVED` and `PRODUCER_APPROVED` are present and refer to the latest script version (no stale reviews after edits).
2. **16-Shot Plan 4 Completeness:** Shots `0010`–`0160` match Plan 4's camera blueprint, lens progressions, cut motivations, and Track B visual motifs.
3. **Track B Graphic Rules Enforced:** Explicit luminance contrast (`|dY| >= 0.40`, `|Y_hero - Y_companion| >= 0.25`), saturation locks, hard-stepped cel + halftone shadows, `4 px` `ObjectID` outlines, `2.5 px` dark-overlap rim halos, and Skia vector overlays are accounted for.
4. **Pure-Code Feasibility:** Every visual and audio beat can be synthesized deterministically in Python (`moderngl`, `skia-python`, `numpy`, `scipy`) + `FFmpeg` with zero external assets.
5. **Sync & Build Handoff:** Frame-accurate `24 fps` timecodes, `12 fps`/`24 fps` motion cadence markers, `foot_contact_frames`, and `impact_frames` are unambiguously specified for Phase 1–5 implementation.

## Verdict Output (`script/judge_verdict.md`)
Write `script/judge_verdict.md` with:
- Scorecard (`PASS` / `FAIL` per gate criterion)
- Any blocking defects (if `REJECTED`)
- Final binding decision token on its own line:
  - **`FINAL VERDICT: APPROVE`** — Unlocks **Phase 1 (Contrast Validation & Graphic Skia Previz)** and subsequent video build phases.
  - **`FINAL VERDICT: REJECT — REVISION REQUIRED`** — Blocks Phase 1 until `script-writer` resolves all listed defects and obtains fresh `director` and `producer` sign-offs.
