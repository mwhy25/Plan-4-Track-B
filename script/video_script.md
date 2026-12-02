# Plan 4 Production Script — *"Clockwork Threshold"* (Track B)

- **Version:** `Draft v1.1` (Revised per Director Review)
- **Author Role:** `script-writer`
- **Pipeline Target:** Plan 4 Pure-Code (`moderngl` GLSL SDF Raymarcher + `skia-python` + `numpy`/`scipy` + `FFmpeg`)
- **Format:** `1920x1080` (Draft preview: `960x540`), `24 fps`, Total Runtime: **34.50 s (`828` frames, `0`–`827`)**
- **Asset Guarantee:** Zero external 3D meshes, textures, WAVs, Blender files, or neural weights.

---

## 1. Story Spine & Character Sheet

### Characters & `ObjectID` Assignments
- **World / Environment (`ObjectID = 0`):** Faceted beveled valley cliffs, black SDF fence posts, geometric wind turbine, cliffside archway, Voronoi mosaic plaza, monumental corridor pillars, dark coastal cliff terrace. Background saturation locked `S <= 0.45`.
- **Hero — "Kestrel" (`ObjectID = 1`):** Angular stylized runner in **vivid vermilion coat & scarf (`#FF331F`) + bright gold trim (`#FFD21F`)**, cyan-rimmed eyes (`#14F0FF`). Saturation `S >= 0.85`.
- **Companion — "Vesper" (`ObjectID = 2`):** Agile signal-keeper in **bright luminous teal & crisp ice-white (`#19FFE6` / `#F2FCFF`)**, higher luminance than Hero (`|Y_hero - Y_companion| >= 0.25`).
- **Hero Props (`ObjectID = 3`):** Involute brass clockwork gears & threshold lever (`#FFB81A`), glowing neon cyan SDF rune slabs (`#00F5FF`).

### Narrative Arc (3 Acts in 34.50s)
1. **Act I — The Valley Sprint (`0010`–`0070`, `0`–`335`):** Kestrel races across a cobalt-and-emerald hillside toward a distant golden cliffside town, leaping past wind turbines and locking focus on the inner sanctum.
2. **Act II — The Clockwork Vault (`0080`–`0120`, `336`–`587`):** Dropping onto a Voronoi plaza, Kestrel throws a brass rune lever that awakens monumental shadow shafts, rockets down a speed-lined corridor, and bursts through the blazing threshold.
3. **Act III — The Coastal Rendezvous (`0130`–`0160`, `588`–`827`):** Emerging onto a petal-swept cliffside terrace, Kestrel joins Vesper atop the twilight steps as sky star-bursts ignite above the dark coast.

---

## 2. Master Shot & Sync Summary Table (`24 fps`)

| Shot | Frames | Dur (s) | Lens | Cadence | Palette Preset | `foot_contact_frames` | `impact_frames` |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `0010` | `0–59` | `2.50` | `21mm` | `24 fps` crane | `PAL_VALLEY_DAY` | — | — |
| `0020` | `60–107` | `2.00` | `24mm` | `24 fps` stride | `PAL_VALLEY_DAY` | `68, 80, 92, 104` | — |
| `0030` | `108–155` | `2.00` | `50mm` | `24 fps` sprint | `PAL_VALLEY_DAY` | `116, 128, 140, 150` | — |
| `0040` | `156–203` | `2.00` | `28mm` | `24 fps` roll/drop | `PAL_VALLEY_DAY` | — | — |
| `0050` | `204–251` | `2.00` | `85mm` | `12 fps` pose hold | `PAL_CLIFF_GOLD` | — | — |
| `0060` | `252–299` | `2.00` | `35mm` | `12->24 fps` whip | `PAL_CLIFF_GOLD` | — | `292` (coat/head whip) |
| `0070` | `300–335` | `1.50` | `135mm` | `12 fps` + 1f blink | `PAL_VAULT_CYAN` | — | `334` (1-frame blink) |
| `0080` | `336–383` | `2.00` | `35mm` | `24 fps` drop/spin | `PAL_VAULT_CYAN` | `350` | `350` (plaza landing) |
| `0090` | `384–431` | `2.00` | `100mm` | `12->24 fps` snap | `PAL_VAULT_CYAN` | — | `424` (lever snap) |
| `0100` | `432–491` | `2.50` | `24mm` | `12->24 fps` surge | `PAL_VAULT_DARK` | `468, 480` | `434` (hall boom) |
| `0110` | `492–539` | `2.00` | `18mm` | `24 fps` rocket | `PAL_VAULT_DARK` | `500, 512, 524` | `538` (door burst) |
| `0120` | `540–587` | `2.00` | `28mm` | `24 fps` burst | `PAL_CLIFF_GOLD` | `548` | `540, 584` (Kawase flash) |
| `0130` | `588–647` | `2.50` | `40mm` | `24 fps` orbit | `PAL_COAST_TWILIGHT` | — | — |
| `0140` | `648–707` | `2.50` | `50mm` | `12->24 fps` sweep | `PAL_COAST_TWILIGHT` | `676, 688` | `696` (arm sweep cue) |
| `0150` | `708–755` | `2.00` | `75mm` | `12 fps` hold | `PAL_COAST_TWILIGHT` | — | — |
| `0160` | `756–827` | `3.00` | `35mm` | `12 fps` + burst | `PAL_COAST_NIGHT` | — | `800` (sky starburst) |

### Palette Luminance Targets (`|Y_char - Y_bg| >= 0.40`, `|Y_hero - Y_companion| >= 0.25`)
- `PAL_VALLEY_DAY`: Low-sat deep cobalt/emerald terrain & mid-sky horizon behind Kestrel (`S <= 0.40`, `Y_bg <= 0.14`) vs. high-chroma key-lit Vermilion/Gold Hero (`S = 0.88`, `Y_hero >= 0.58`), guaranteeing `|Y_hero - Y_bg| >= 0.44`. Upper stepped cloud tier (`Y_sky_upper >= 0.90`) is reserved exclusively behind `#0B0D14` (`Y = 0.01`) Skia canopy/bird silhouettes (`|0.01 - 0.90| = 0.89`) and never overlaps Kestrel (`2.5 px` gold rim halo active whenever `Y_bg < 0.25`).
- `PAL_CLIFF_GOLD`: Muted cool slate cliffs (`S <= 0.35`, `Y_bg <= 0.14`) vs. Hero (`Y_hero >= 0.58`) + bright gold rim accent (`Y_rim ≈ 0.92`), with `2.5 px` rim halo active on dark foreground shadows (`Y_bg < 0.25`).
- `PAL_VAULT_CYAN` / `PAL_VAULT_DARK`: Deep desaturated indigo stone (`S <= 0.38`, `Y_bg <= 0.08`) vs. Hero (`Y_hero >= 0.58`) & Neon Cyan Runes (`S = 0.95`, `Y_prop ≈ 0.72`). Automatic `2.5 px` rim halo active (`Y_bg < 0.25`), with `4 px` `#0B0D14` `ObjectID` outline separating `ObjectID = 1` from `ObjectID = 3`.
- `PAL_COAST_TWILIGHT` / `PAL_COAST_NIGHT`: Flattened desaturated twilight navy (`S <= 0.42`, `Y_bg <= 0.10`) vs. Hero Vermilion (`Y_hero = 0.54`, `S = 0.88`) and Companion Ice-Teal (`Y_comp = 0.84`, `S = 0.78`), guaranteeing `|Y_hero - Y_bg| >= 0.44`, `|Y_comp - Y_bg| >= 0.74`, and `|Y_comp - Y_hero| = 0.30 >= 0.25`.

---

## 3. Shot-by-Shot Script Breakdown

### Shot 0010 — Extreme High-Angle Crane Descent (`0–59`, `2.50s`)
- **Action & Staging:** Camera plunges through hard-edged stepped cel SDF cloud decks (`ObjectID = 0`) toward a vivid emerald-and-cobalt valley where Kestrel (`ObjectID = 1`) is a bright vermilion streak descending the ridge.
- **Camera & Cut:** `21mm` ultra-wide crane dive. Outgoing cut wipes cleanly across dark Skia foreground canopy silhouettes (`#0B0D14`) directly into Shot `0020`.
- **Skia Kinetic Cues:** Flat stylized dark tree-canopy wipe silhouettes across frames `48–59`.
- **Audio & Score:** Air-rush whoosh (`0–55`); bright FM synth arpeggio enters on frame `12` over pulsing FM sub-bass (`136 BPM`).

### Shot 0020 — Low-Angle Worm's-Eye Tracking (`60–107`, `2.00s`)
- **Action & Staging:** Ground-skimming pursuit beneath foreground crimson Skia wildflowers as Kestrel's bold `4 px`-outlined SDF boots stride rapidly past the lens.
- **Camera & Cut:** `24mm` reverse tracking dolly matching Kestrel's stride velocity directly into a lateral cut to Shot `0030`.
- **Skia Kinetic Cues:** Foreground stylized crimson wildflower silhouettes + sharp triangular boot smear wedges on frames `78–82` and `102–106`.
- **Audio & Score:** Four punchy sub-thump footsteps at `foot_contact_frames = [68, 80, 92, 104]` + crisp cloth whoosh.

### Shot 0030 — Side-Profile Parallax Dolly (`108–155`, `2.00s`)
- **Action & Staging:** Kestrel (`ObjectID = 1`) sprints left-to-right at full `24 fps` stride past stark black SDF fence posts (`ObjectID = 0`) against a low-sat cobalt hillside.
- **Camera & Cut:** `50mm` lateral tracking dolly locked onto Kestrel's torso; frames `148–155` execute a fast upward whip-pan motivating Shot `0040`.
- **Skia Kinetic Cues:** Horizontal speed-line streaks behind scarf (`120–147`) tilting upward into whip-pan smears (`148–155`).
- **Audio & Score:** Four tight footsteps `[116, 128, 140, 150]` + rising pitch FM sweep during whip-pan (`148–155`).

### Shot 0040 — Dutch-Tilt Whip-Pan Reveal (`156–203`, `2.00s`)
- **Action & Staging:** Upward rolled view catches a stark rotating geometric SDF wind-turbine (`ObjectID = 0`) and crisp black `#0B0D14` Skia birds crossing the bright upper stepped cobalt cloud tier (`Y >= 0.90`), before the camera cranes down onto deep cobalt cliff walls (`Y_bg <= 0.14`) behind Kestrel's shoulder (`2.5 px` gold rim halo active).
- **Camera & Cut:** `28mm` with `+18°` Dutch roll leveling to `0°` as crane arc settles behind Kestrel (`184–203`), cutting cleanly into Shot `0050`.
- **Skia Kinetic Cues:** Razor-sharp black geometric bird silhouettes (`160–185`) arcing upper-left to right.
- **Audio & Score:** Wind-turbine blade whoosh pulses (`164, 180`); FM bass briefly filters down for dramatic arrival.

### Shot 0050 — Over-the-Shoulder Compression (`204–251`, `2.00s`)
- **Action & Staging:** Kestrel pauses in a sharp `12 fps` (`2s`) held silhouette pose; the glowing golden cliffside town and archway (`ObjectID = 0`) sit framed between Kestrel's `4 px`-outlined scarf and hair.
- **Camera & Cut:** `85mm` telephoto compression, subtle rack-push from foreground scarf rim light to distant golden arch.
- **Skia Kinetic Cues:** Minimal—clean silhouette discipline (`2.5 px` rim halo on dark shoulder shadow).
- **Audio & Score:** Sustained bright synth pad + restrained arpeggio heartbeat; scarf flutter foley (`216–232`).

### Shot 0060 — Orbital 180-Degree Hero Push-In (`252–299`, `2.00s`)
- **Action & Staging:** Camera arcs 180 degrees from behind Kestrel's billowing coat (`12 fps` hold `252–275`) around to a sharp three-quarter front pose with bold 45-degree halftone shadow regions (`dot(N, L) < 0.45`, `24 fps` burst `276–299`).
- **Camera & Cut:** `35mm` high-speed orbital push-in; Kestrel whips head toward camera at `292`, cutting on momentum into Shot `0070`.
- **Skia Kinetic Cues:** Subtle angular coat-edge smear wedge (`288–296`).
- **Audio & Score:** Rising snare-synth roll (`276–296`), crisp whip transient at `impact_frames = [292]`.

### Shot 0070 — Telephoto Extreme Close-Up (`300–335`, `1.50s`)
- **Action & Staging:** Eye-level ECU isolating Kestrel's luminous cyan-rimmed eyes (`ObjectID = 1`) against a flattened complementary backdrop, punctuated by a sharp 1-frame blink accent.
- **Camera & Cut:** `135mm` locked telephoto (`12 fps` micro-breath); 1-frame blink at `334` hard-cuts on frame `335/336` into overhead Shot `0080`.
- **Skia Kinetic Cues:** Crisp 1-frame graphic eye-gleam star spark on frame `320`.
- **Audio & Score:** Bass drops out to tense high synth drone (`300–333`), sharp percussive click/snap on `impact_frames = [334]`.

### Shot 0080 — Top-Down God's-Eye Pivot (`336–383`, `2.00s`)
- **Action & Staging:** 90-degree top-down camera rotates briskly clockwise as Kestrel drops and lands squarely at the center of a high-contrast Voronoi mosaic plaza (`ObjectID = 0`).
- **Camera & Cut:** `35mm` top-down rotating pivot; circular stone ring graphically match-cuts directly into the spinning SDF brass gear of Shot `0090`.
- **Skia Kinetic Cues:** Radial impact shock-ring + 8 angular spark shards (`spark_field.py` / Skia) bursting outward on frames `350–364`.
- **Audio & Score:** Heavy sub-thump landing at `foot_contact_frames = [350]` / `impact_frames = [350]` + metallic stone ring.

### Shot 0090 — Macro Insert Detail (`384–431`, `2.00s`)
- **Action & Staging:** Macro sweep across interlocking involute brass clockwork (`ObjectID = 3`) and neon cyan SDF runes before Kestrel's `4 px`-outlined hand snaps a brass lever downward.
- **Camera & Cut:** `100mm` macro tracking pan (`384–414`), holding `12 fps` tension (`415–421`) then `24 fps` snap (`422–431`), cutting on mechanical lock into Shot `0100`.
- **Skia Kinetic Cues:** Sharp triangular downward smear wedge on lever throw (`422–426`) + cyan spark ticks.
- **Audio & Score:** Mechanical gear ticks (`390, 398, 406`), heavy FM brass lever clank + sub drop at `impact_frames = [424]`.

### Shot 0100 — Symmetrical Deep-Focus Wide (`432–491`, `2.50s`)
- **Action & Staging:** Monumental symmetrical hall (`ObjectID = 0`) awakens with sharp diagonal SDF shadow shafts and angular floating motes as Kestrel stands small in center frame, then accelerates forward between twin pillars.
- **Camera & Cut:** `24mm` one-point perspective push accelerating smoothly from `462–491` between pillars into Shot `0110`.
- **Skia Kinetic Cues:** Crisp angular floating dust-shard highlights (`432–491`).
- **Audio & Score:** Deep cavern boom at `impact_frames = [434]`, FM bassline + driving 16th-note arpeggio return full force, footsteps `[468, 480]`.

### Shot 0110 — Z-Axis Fly-Through Tunneling (`492–539`, `2.00s`)
- **Action & Staging:** Ultra-wide rocket run down the illuminated SDF corridor (`ObjectID = 0`) as Kestrel charges toward the glowing end-seal and slams through the threshold doors.
- **Camera & Cut:** `18mm` high-velocity Z-axis dolly; cuts cleanly on door burst (`538`) into reverse counter-angle Shot `0120`.
- **Skia Kinetic Cues:** Full-frame radial Skia speed-lines (`492–539`) intensifying into white-gold burst shards at `536–539`.
- **Audio & Score:** Rapid footsteps `[500, 512, 524]`, rising synth riser (`510–537`), massive FM breach impact at `impact_frames = [538]`.

### Shot 0120 — Reverse Low-Angle Threshold (`540–587`, `2.00s`)
- **Action & Staging:** Reverse low angle beyond the threshold as blazing white-gold Fresnel rim light carves Kestrel's `ObjectID = 1` silhouette (`2.5 px` bright rim halo active against dark interior), triggering a high-threshold Kawase bloom flash.
- **Camera & Cut:** `28mm` sharp upward tilt; transitions on the bright Kawase flash (`threshold 0.90`, peak frame `584`) into coastal orbit Shot `0130`.
- **Skia Kinetic Cues:** Radial starburst flash wedges framing the doorway (`540–546`, `580–587`).
- **Audio & Score:** Initial shockwave tail (`impact_frames = [540]`), landing step `[548]`, bright shimmer swell (`572–587`, `impact_frames = [584]`).

### Shot 0130 — Three-Quarter Aerial Orbit (`588–647`, `2.50s`)
- **Action & Staging:** Diagonal orbit sweeps around the sun-bleached/twilight cliffside terrace (`ObjectID = 0`) where Kestrel stands looking toward the upper steps, as saturated magenta/vermilion Skia petal shards streak across the foreground lens.
- **Camera & Cut:** `40mm` diagonal orbit; hands off diagonal foreground petal motion directly into Shot `0140` framing.
- **Skia Kinetic Cues:** Crisp angular Skia petal shards (`588–647`) moving upper-right to lower-left across foreground.
- **Audio & Score:** Open coastal wind sweep; score shifts into triumphant major-lift FM arpeggio.

### Shot 0140 — Two-Shot Dynamic Diagonal (`648–707`, `2.50s`)
- **Action & Staging:** Low diagonal composition separates Vermilion Kestrel (`ObjectID = 1`, lower-left foreground, `Y = 0.54`) from bright Ice-Teal Companion Vesper (`ObjectID = 2`, ascending upper-right SDF steps, `Y = 0.84`, luminance delta `0.30 >= 0.25`). Kestrel holds `12 fps` (`648–685`) as Vesper steps up (`676, 688`) and sweeps an arm across (`696`), motivating an axial punch-in.
- **Camera & Cut:** `50mm` low diagonal lock; Vesper's arm sweep (`696`) motivates cut into Shot `0150`.
- **Skia Kinetic Cues:** Subtle kinetic arc line trailing Vesper's arm sweep (`693–700`).
- **Audio & Score:** Companion footsteps `[676, 688]`, crisp cloth/air sweep at `impact_frames = [696]`.

### Shot 0150 — Axial Medium Close-Up (`708–755`, `2.00s`)
- **Action & Staging:** Tight chest-up two-shot framing Kestrel (`ObjectID = 1`, `Y >= 0.52`) and Vesper (`ObjectID = 2`, `Y >= 0.82`) with `4 px` ink outlines and `2.5 px` bright complementary rim halos against a flattened twilight backdrop (`Y_bg <= 0.10`). Calm `12 fps` pose cadence.
- **Camera & Cut:** `75mm` steady chest-up axial frame, easing subtly backward on `744–755` into the crane ascent of Shot `0160`.
- **Skia Kinetic Cues:** None (pure character silhouette & cel-lighting clarity).
- **Audio & Score:** Warm FM bass sustain + duet bell-synth harmony over steady pulse.

### Shot 0160 — Pull-Back Crane Ascent Finale (`756–827`, `3.00s`)
- **Action & Staging:** Crane rockets steadily upward and backward from the cliff terrace until Kestrel and Vesper shine like sharp vermilion-and-teal graphic jewels (`2.5 px` rim halos active against `Y_bg <= 0.10` dark coastline), resolving as crisp Skia star-burst highlights ignite across the upper sky.
- **Camera & Cut:** `35mm` continuous ascending crane pullback (`756–827`), holding final graphic tableau cleanly to frame `827`.
- **Skia Kinetic Cues:** Geometric 4-point and 8-point Skia star-burst highlights igniting across upper sky (`795–827`, peak ignition at `800`).
- **Audio & Score:** Crystalline FM chime burst at `impact_frames = [800]`, full harmonic chord resolve and clean EBU R128 tail (`812–827`).
