# Plan 4 Pure-Code Video Pipeline — Track B (Template)

Pure-code 3D SDF raymarching (`moderngl`), 2D vector graphic kinetics (`skia-python`), and procedural FM synth audio (`numpy` + `scipy` + `FFmpeg`) with zero external 3D meshes, textures, WAVs, Blender scenes, or neural weights.

## Repository Structure

```text
├── .agents/skills/          # Pre-production workflow skills (script-writer, director, producer, judge)
├── script/                  # Example approved script, director/producer reviews, and Judge verdict
├── config/                  # Render specs, Track B luminance/hue gate, and 16-shot manifest
├── animation/               # Snappy 12/24 fps kinematics, camera splines, angular spark field
├── shaders/                 # GLSL SDF world/characters, Pass 1 raymarch, Pass 2/3 ObjectID + Kawase post
├── skia_layers/             # Phase 1 graphic animatic previz + transparent Skia kinetic overlays
├── audio_synth/             # Procedural FM foley and 136 BPM synth score
├── examples/                # Standalone single-shot / slow-motion 1080p showcase renders
└── build_video.py           # Single entry point piping GPU RGBA frames + synth audio to FFmpeg
```

## Using This Repo as a GitHub Template

1. On GitHub, enable **Settings → General → Template repository** (or click **Use this template** / **Fork**).
2. For each new video project:
   - Replace `script/video_script.md` and run the `.agents/skills/` pre-production gate (`script-writer` → `director` → `producer` → `judge`) until `script/judge_verdict.md` issues `FINAL VERDICT: APPROVE`.
   - Update `config/specs.py`, `config/palette_track_b.py`, and `config/shots_manifest.py` (plus scene/shot logic in `shaders/world_sdf.glsl`, `animation/`, and `skia_layers/`).

## Quickstart

1. **Prerequisites:** Python 3.12+ with an OpenGL 3.3+ driver and `FFmpeg` on `PATH`.
2. **Install dependencies:**
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   ```
3. **Phase 1 — Contrast Validation & Graphic Skia Previz:**
   ```powershell
   python -m config.palette_track_b
   python -m skia_layers.previz_skia
   ```
4. **Verify Shaders & Audio (`--dry-run`):**
   ```powershell
   python build_video.py --dry-run
   ```
5. **Render Full Video (or Single-Shot Slow-Mo Examples):**
   ```powershell
   python build_video.py --profile draft    # 960x540 fast preview
   python build_video.py --profile 1080p    # 1920x1080 final render
   python build_video.py --profile 4k       # 3840x2160 final render

   # Standalone 1080p slow-motion examples
   python -m examples.shot_0140_slowmo
   python -m examples.shot_12_14s_slowmo
   python -m examples.shot_16_18s_slowmo
   ```

All generated `.mp4`, `.wav`, `.png` outputs and `.venv/` are ignored by `.gitignore`.
