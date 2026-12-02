// Faceted Track B world environments + brass clockwork & cyan rune props
// ObjectID: 0u = World, 3u = Hero Props (gears, lever, runes)

uniform int u_scene_id;       // 0=Valley, 1=CliffArch, 2=ClockworkPlaza, 3=Corridor, 4=CoastSteps
uniform float u_time;
uniform float u_lever_angle;  // Shot 0090 lever snap
uniform float u_door_open;    // Shot 0110/0120 door burst

HitInfo mapWorld(vec3 p) {
    // Base faceted ground plane with gentle beveled terrace steps
    float ground_y = -0.02;
    if (u_scene_id == 0) {
        // Valley slope with subtle faceted terrace ridges
        ground_y += 0.25 * floor(sin(p.z * 0.14) * 3.0) * 0.15;
    }

    float d_ground = p.y - ground_y;
    float ground_mat = 0.0;
    if (u_scene_id == 2 && length(p.xz) < 7.5) {
        vec2 vor = voronoi2D(p.xz * 1.4);
        d_ground += 0.025 * smoothstep(0.42, 0.55, vor.x);
        ground_mat = (vor.y > 0.5) ? 0.1 : 0.0;
    }
    HitInfo res = HitInfo(d_ground, 0u, ground_mat, vec3(0.0, 1.0, 0.0), 0.0);

    if (u_scene_id == 0) {
        // Valley: stark black SDF fence posts along Z + wind turbine landmark
        vec3 fp = p - vec3(-1.8, 0.7, 0.0);
        fp.z = mod(fp.z + 2.0, 4.0) - 2.0;
        float post = sdRoundBox(fp, vec3(0.11, 0.85, 0.11), 0.03);
        res = hitMin(res, HitInfo(post, 0u, 0.2, vec3(0.0), 0.0));

        // Geometric wind turbine tower & blades at (-6.0, 0.0, 18.0)
        vec3 tp = p - vec3(-5.5, 0.0, 18.0);
        float tower = sdCylinder(tp - vec3(0.0, 4.5, 0.0), 4.5, 0.28);
        vec3 bp = tp - vec3(0.0, 8.8, -0.5);
        bp.xy = rot2D(u_time * 1.6) * bp.xy;
        float blades = 1e5;
        for (int i = 0; i < 3; i++) {
            vec3 rbp = bp;
            rbp.xy = rot2D(float(i) * 2.0943951) * rbp.xy;
            blades = min(blades, sdRoundBox(rbp - vec3(0.0, 1.85, 0.0), vec3(0.16, 1.85, 0.05), 0.02));
        }
        res = hitMin(res, HitInfo(min(tower, blades), 0u, 0.2, vec3(0.0), 0.0));

    } else if (u_scene_id == 1) {
        // Cliffside terrace & golden archway landmark
        vec3 ap = p - vec3(0.0, 0.0, 14.0);
        float pillar_l = sdRoundBox(ap - vec3(-2.4, 3.0, 0.0), vec3(0.55, 3.0, 0.65), 0.06);
        float pillar_r = sdRoundBox(ap - vec3(2.4, 3.0, 0.0), vec3(0.55, 3.0, 0.65), 0.06);
        float lintel = sdRoundBox(ap - vec3(0.0, 6.2, 0.0), vec3(3.4, 0.55, 0.75), 0.08);
        res = hitMin(res, HitInfo(min(min(pillar_l, pillar_r), lintel), 0u, 0.1, vec3(0.0), 0.0));

        // Glowing golden archway crest (ObjectID 3)
        float crest = sdOctahedron(ap - vec3(0.0, 4.8, 0.0), 0.85);
        res = hitMin(res, HitInfo(crest, 3u, 3.0, vec3(0.0), 0.0));

    } else if (u_scene_id == 2) {
        // Voronoi plaza ring + interlocking brass clockwork & neon cyan rune slabs (ObjectID 3)
        vec3 gp = p - vec3(0.0, 1.1, 2.2);
        vec3 gp1 = gp;
        gp1.xy = rot2D(u_time * 0.9) * gp1.xy;
        float gear1 = sdPolarGear(gp1, 1.15, 0.14, 12.0);

        vec3 gp2 = gp - vec3(1.95, -0.35, 0.15);
        gp2.xy = rot2D(-u_time * 1.35 + 0.2) * gp2.xy;
        float gear2 = sdPolarGear(gp2, 0.75, 0.12, 8.0);

        // Threshold brass lever snapping downward
        vec3 lp = gp - vec3(-1.35, -0.1, -0.4);
        lp.yz = rot2D(u_lever_angle) * lp.yz;
        float lever = sdCapsule(lp, vec3(0.0, 0.0, 0.0), vec3(0.0, 0.85, -0.35), 0.07);
        float knob = sdSphere(lp - vec3(0.0, 0.85, -0.35), 0.14);
        float props = min(min(gear1, gear2), min(lever, knob));
        res = hitMin(res, HitInfo(props, 3u, 3.0, vec3(0.0), 0.0));

        // Neon cyan rune pillars
        vec3 rp = p - vec3(0.0, 0.9, 3.6);
        rp.x = abs(rp.x) - 2.6;
        float rune_slab = sdRoundBox(rp, vec3(0.24, 1.1, 0.18), 0.04);
        res = hitMin(res, HitInfo(rune_slab, 3u, 3.1, vec3(0.0), 0.0));

    } else if (u_scene_id == 3) {
        // Symmetrical monumental corridor pillars + threshold doors
        vec3 cp = p;
        cp.x = abs(cp.x) - 3.0;
        cp.z = mod(cp.z + 3.0, 6.0) - 3.0;
        float pillar = sdRoundBox(cp - vec3(0.0, 3.5, 0.0), vec3(0.55, 3.5, 0.55), 0.06);
        float ceiling = 6.8 - p.y;
        float walls = 5.4 - abs(p.x);
        res = hitMin(res, HitInfo(min(pillar, min(ceiling, walls)), 0u, 0.1, vec3(0.0), 0.0));

        // Split threshold doors at z = 18.0 sliding open on u_door_open
        vec3 dp = p - vec3(0.0, 2.5, 18.0);
        float slide = u_door_open * 2.4;
        float door_l = sdRoundBox(dp - vec3(-1.35 - slide, 0.0, 0.0), vec3(1.3, 2.6, 0.28), 0.04);
        float door_r = sdRoundBox(dp - vec3(1.35 + slide, 0.0, 0.0), vec3(1.3, 2.6, 0.28), 0.04);
        res = hitMin(res, HitInfo(min(door_l, door_r), 3u, 3.1, vec3(0.0), 0.0));

    } else if (u_scene_id == 4) {
        // Coastal cliff terrace with clean beveled SDF steps & outer cliff balustrade
        float cliff_edge = sdRoundBox(p - vec3(-6.2, -1.8, 0.0), vec3(2.4, 2.0, 14.0), 0.2);
        float rail = sdRoundBox(p - vec3(-3.8, 0.45, 2.0), vec3(0.10, 0.45, 9.0), 0.03);
        float steps = 1e5;
        for (int s = 1; s <= 4; s++) {
            float x_edge = -0.75 + float(s - 1) * 1.25;
            float top_y = -0.02 + float(s) * 0.38;
            float half_h = (top_y + 0.05) * 0.5;
            steps = min(steps, sdRoundBox(p - vec3(x_edge + 3.0, top_y - half_h, 2.0), vec3(3.0, half_h, 10.0), 0.03));
        }
        res = hitMin(res, HitInfo(min(min(cliff_edge, rail), steps), 0u, 0.1, vec3(0.0), 0.0));
    }

    return res;
}
