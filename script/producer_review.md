# Producer Audit — *Clockwork Threshold*

- **Audited Script:** `script/video_script.md` (`Draft v1.1`)
- **Upstream Director Status:** `DIRECTOR_APPROVED` (`script/director_review.md`)
- **Auditor Role:** `producer`

## 1. Schedule, Frame Math & Determinism Check
- **Frame Rate:** `24 fps`
- **Shot Count:** `16` (`0010`–`0160`, contiguous indices `0`–`827`)
- **Total Frames:** `60 + 48 + 48 + 48 + 48 + 48 + 36 + 48 + 48 + 60 + 48 + 48 + 60 + 60 + 48 + 72 = 828 frames`
- **Total Runtime:** `34.50 seconds`
- **Audio Sync Determinism:** All `foot_contact_frames` (`[68, 80, 92, 104, 116, 128, 140, 150, 350, 468, 480, 500, 512, 524, 548, 676, 688]`) and `impact_frames` (`[292, 334, 350, 424, 434, 538, 540, 584, 696, 800]`) fall strictly inside their assigned shot boundaries and map directly to `audio_synth/synth_foley_b.py` and `animation/snappy_kinematics.py`.

## 2. Zero-External-Asset Compliance
- **3D Geometry:** Analytical/beveled SDF primitives (`common_sdf.glsl`, `world_sdf.glsl`, `char_sdf.glsl`) + `std140` bone `mat4` UBOs (`ObjectID`: `0` World, `1` Kestrel, `2` Vesper, `3` Brass Clockwork/Runes). **PASS.**
- **2D Overlays:** `skia-python` procedural paths (canopy wipe, wildflowers, birds, speed-lines, smear wedges, petal shards, star-bursts). **PASS.**
- **Audio:** `numpy` + `scipy` synthesized FM bass, arpeggio score, and transient foley mixed and normalized via `FFmpeg` `loudnorm=I=-14:TP=-1.0:LRA=11`. **PASS.**
- **External Dependencies:** Zero Blender files, zero external meshes/textures, zero WAVs, zero neural weights. **PASS.**

## 3. GPU & Render Budget Sanity
| Risk Area | Affected Shots | Mitigation Baked into Specs |
| :--- | :--- | :--- |
| Raymarch step count in detailed terrain/corridor | `0010`, `0100`, `0110` | Bound `MAX_STEPS <= 96`, `MAX_DIST <= 140.0`, and validate first at `960x540` draft before `1920x1080` final encode. |
| Dual-character bone UBO evaluation | `0140`, `0150`, `0160` | Bounding-sphere early skip around Hero (`ObjectID=1`) and Companion (`ObjectID=2`) SDFs before evaluating bone transforms. |
| Voronoi mosaic & involute gear SDF cost | `0080`, `0090` | Evaluate analytical 2D Voronoi / polar gear distance only within local plaza/mechanism bounding volumes. |
| Skia premultiplied alpha + OpenGL Y-flip | All shots | Upload straight/premul alpha consistently in `post_track_b.glsl` and apply `-vf vflip` in `FFmpeg` pipe. |

## 4. Phase 1 Readiness
- All `6` palette presets (`PAL_VALLEY_DAY`, `PAL_CLIFF_GOLD`, `PAL_VAULT_CYAN`, `PAL_VAULT_DARK`, `PAL_COAST_TWILIGHT`, `PAL_COAST_NIGHT`) and `16` shot descriptors are completely specified for immediate implementation in `config/palette_track_b.py`, `config/shots_manifest.py`, and `skia_layers/previz_skia.py`.

---

**PRODUCER_APPROVED**
