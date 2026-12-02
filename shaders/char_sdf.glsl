// Angular stylized Hero (ObjectID=1) & Companion (ObjectID=2) SDFs
// Bone indices: 0=Pelvis, 1=Torso, 2=Head, 3=Scarf, 4=LegL, 5=LegR, 6=ArmL, 7=ArmR

layout(std140) uniform BoneBlock {
    mat4 u_hero_inv[8];
    mat4 u_comp_inv[8];
};

uniform vec3 u_hero_center;
uniform vec3 u_comp_center;
uniform int u_has_companion;
uniform float u_eye_blink;

HitInfo mapCharacter(vec3 p, mat4 inv_bones[8], vec3 bound_center, uint obj_id, float base_mat) {
    // Bounding-sphere early skip to keep raymarch fast on Intel UHD
    float bound_d = length(p - bound_center) - 2.35;
    if (bound_d > 0.35) {
        return HitInfo(bound_d, obj_id, base_mat, vec3(0.0), 0.0);
    }

    vec3 p_torso = (inv_bones[1] * vec4(p, 1.0)).xyz;
    vec3 p_head  = (inv_bones[2] * vec4(p, 1.0)).xyz;
    vec3 p_scarf = (inv_bones[3] * vec4(p, 1.0)).xyz;
    vec3 p_leg_l = (inv_bones[4] * vec4(p, 1.0)).xyz;
    vec3 p_leg_r = (inv_bones[5] * vec4(p, 1.0)).xyz;
    vec3 p_arm_l = (inv_bones[6] * vec4(p, 1.0)).xyz;
    vec3 p_arm_r = (inv_bones[7] * vec4(p, 1.0)).xyz;

    // Stylized angular coat torso
    float torso = sdRoundBox(p_torso, vec3(0.24, 0.38, 0.15), 0.05);
    float coat_flare = sdRoundBox(p_torso - vec3(0.0, -0.32, 0.04), vec3(0.31, 0.22, 0.19), 0.04);
    float body = opSmoothUnion(torso, coat_flare, 0.08);

    // Legs + chunky beveled boots
    float leg_l = sdCapsule(p_leg_l, vec3(0.0, 0.0, 0.0), vec3(0.0, -0.58, 0.0), 0.085);
    float boot_l = sdRoundBox(p_leg_l - vec3(0.0, -0.62, 0.06), vec3(0.09, 0.08, 0.14), 0.025);
    float leg_r = sdCapsule(p_leg_r, vec3(0.0, 0.0, 0.0), vec3(0.0, -0.58, 0.0), 0.085);
    float boot_r = sdRoundBox(p_leg_r - vec3(0.0, -0.62, 0.06), vec3(0.09, 0.08, 0.14), 0.025);

    // Arms
    float arm_l = sdCapsule(p_arm_l, vec3(0.0), vec3(0.0, -0.46, 0.0), 0.07);
    float arm_r = sdCapsule(p_arm_r, vec3(0.0), vec3(0.0, -0.46, 0.0), 0.07);

    // Flowing angular scarf trailing lower off the shoulders
    float scarf = sdRoundBox(p_scarf - vec3(0.0, -0.10, -0.34), vec3(0.10, 0.045, 0.34), 0.02);

    // Stylized head + spherical face normal override for clean 2-tone cel lighting
    float head = sdSphere(p_head, 0.21);
    float d_all = opSmoothUnion(body, min(min(leg_l, boot_l), min(leg_r, boot_r)), 0.04);
    d_all = opSmoothUnion(d_all, min(arm_l, arm_r), 0.04);
    d_all = min(d_all, scarf);

    float mat_id = base_mat;
    if (scarf < d_all + 0.01) {
        mat_id = base_mat + 0.2;
    }

    // Spherical face normal blend near the head
    vec3 head_world_dir = normalize(p - (bound_center + vec3(0.0, 0.56, 0.0)));
    float head_mix = 1.0 - smoothstep(0.22, 0.34, head);
    d_all = opSmoothUnion(d_all, head, 0.03);

    // Luminous eyes on front of face (local +Z)
    vec3 pe = p_head;
    pe.x = abs(pe.x) - 0.075;
    float eye = sdRoundBox(pe - vec3(0.0, 0.02, 0.18), vec3(0.035, 0.022 * (1.0 - u_eye_blink * 0.85), 0.025), 0.008);
    if (eye < d_all) {
        d_all = eye;
        mat_id = base_mat + 0.5;
    }

    return HitInfo(d_all, obj_id, mat_id, head_world_dir, head_mix);
}

HitInfo mapCharacters(vec3 p) {
    HitInfo res = mapCharacter(p, u_hero_inv, u_hero_center, 1u, 1.0);
    if (u_has_companion == 1) {
        HitInfo comp = mapCharacter(p, u_comp_inv, u_comp_center, 2u, 2.0);
        res = hitMin(res, comp);
    }
    return res;
}
