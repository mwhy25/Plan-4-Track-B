// Pass 1: SDF Raymarcher -> G-Buffers (Color + Halftone, Normal+Depth, Int ObjectID)

in vec2 v_uv;

layout(location = 0) out vec4 out_color;
layout(location = 1) out vec4 out_normal_depth;
layout(location = 2) out uint out_object_id;

uniform vec2 u_resolution;
uniform vec3 u_cam_pos;
uniform vec3 u_cam_forward;
uniform vec3 u_cam_right;
uniform vec3 u_cam_up;
uniform float u_fov_tan;

uniform vec3 u_light_dir;
uniform float u_cel_thresh;
uniform int u_max_steps;
uniform float u_max_dist;

// Track B palette colors (linear RGB)
uniform vec3 u_bg_primary;
uniform vec3 u_bg_secondary;
uniform vec3 u_sky_highlight;
uniform vec3 u_hero_key;
uniform vec3 u_hero_accent;
uniform vec3 u_comp_key;
uniform vec3 u_prop_key;
uniform vec3 u_rim_halo;

#include "common_sdf.glsl"
#include "world_sdf.glsl"
#include "char_sdf.glsl"

HitInfo mapScene(vec3 p) {
    return hitMin(mapWorld(p), mapCharacters(p));
}

vec3 calcNormal(vec3 p, HitInfo hit) {
    const float h = 0.0025;
    const vec2 k = vec2(1.0, -1.0);
    vec3 geom_n = normalize(
        k.xyy * mapScene(p + k.xyy * h).dist +
        k.yyx * mapScene(p + k.yyx * h).dist +
        k.yxy * mapScene(p + k.yxy * h).dist +
        k.xxx * mapScene(p + k.xxx * h).dist
    );
    return normalize(mix(geom_n, hit.custom_normal, hit.custom_normal_mix));
}

// 45-degree rotated screen-space comic halftone dot mask
float halftoneDots(vec2 frag_xy) {
    float c = 0.70710678;
    vec2 rot_uv = mat2(c, -c, c, c) * (frag_xy / 9.0);
    float d = length(fract(rot_uv) - 0.5);
    return 1.0 - step(0.24, d);
}

void main() {
    vec2 ndc = v_uv * 2.0 - 1.0;
    float aspect = u_resolution.x / max(u_resolution.y, 1.0);
    vec3 rd = normalize(
        u_cam_forward +
        ndc.x * aspect * u_fov_tan * u_cam_right +
        ndc.y * u_fov_tan * u_cam_up
    );

    float t = 0.0;
    HitInfo hit = HitInfo(u_max_dist, 0u, 0.0, vec3(0.0), 0.0);
    bool did_hit = false;

    for (int i = 0; i < 128; i++) {
        if (i >= u_max_steps || t >= u_max_dist) {
            break;
        }
        vec3 p = u_cam_pos + rd * t;
        hit = mapScene(p);
        if (hit.dist < 0.0015 * (1.0 + t * 0.04)) {
            did_hit = true;
            break;
        }
        t += max(hit.dist * 0.92, 0.004);
    }

    if (!did_hit) {
        // Stepped Track B sky: muted cobalt mid-sky + upper stepped cloud tier
        float upper_band = step(0.68, v_uv.y);
        float cloud_step = step(0.55, sin(rd.x * 5.0 + u_time * 0.4) * 0.5 + 0.5);
        vec3 sky_col = mix(u_bg_primary, u_sky_highlight, upper_band * cloud_step);
        out_color = vec4(sky_col, 1.0);
        out_normal_depth = vec4(0.0, 0.0, 1.0, u_max_dist);
        out_object_id = 0u;
        return;
    }

    vec3 p = u_cam_pos + rd * t;
    vec3 n = calcNormal(p, hit);
    vec3 l = normalize(u_light_dir);

    // Base albedo by ObjectID & material sub-id
    vec3 base_col = u_bg_primary;
    float emissive = 0.0;
    if (hit.obj_id == 0u) {
        base_col = (hit.mat_id > 0.15) ? vec3(0.015, 0.018, 0.025) : mix(u_bg_primary, u_bg_secondary, step(0.05, hit.mat_id));
    } else if (hit.obj_id == 1u) {
        if (hit.mat_id > 1.4) {
            base_col = vec3(0.12, 0.96, 1.0);
            emissive = 1.25;
        } else {
            base_col = (hit.mat_id > 1.1) ? u_hero_accent : u_hero_key;
        }
    } else if (hit.obj_id == 2u) {
        base_col = (hit.mat_id > 2.4) ? vec3(1.0) : u_comp_key;
        if (hit.mat_id > 2.4) {
            emissive = 1.15;
        }
    } else {
        if (hit.mat_id > 3.05) {
            base_col = u_prop_key;
            emissive = 1.25;
        } else {
            // Warm brass clockwork & threshold lever contrasting against cyan runes
            base_col = vec3(0.92, 0.56, 0.06);
        }
    }

    // Hard-stepped 2-tone cel lighting + 45-degree halftone shadow dots
    float ndotl = dot(n, l);
    float lit = step(u_cel_thresh, ndotl);
    float dots = halftoneDots(gl_FragCoord.xy);
    vec3 shadow_col = mix(base_col * 0.42, base_col * 0.24, dots);
    vec3 lit_col = base_col * 1.12;
    vec3 shaded = mix(shadow_col, lit_col, lit);

    // Crisp Fresnel rim light for Track B character/prop pop
    float fresnel = step(0.68, 1.0 - max(dot(n, -rd), 0.0));
    if (hit.obj_id != 0u) {
        shaded += u_rim_halo * fresnel * 0.55;
    }
    shaded += base_col * emissive;

    out_color = vec4(shaded, 1.0);
    out_normal_depth = vec4(n, t);
    out_object_id = hit.obj_id;
}
