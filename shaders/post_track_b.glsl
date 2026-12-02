#version 330 core

in vec2 v_uv;
layout(location = 0) out vec4 out_frag;

uniform int u_pass_mode;  // 0=Outline+Rim+Crease+Skia, 1=BloomPrefilter, 2=KawaseBlur, 3=FinalComposite
uniform vec2 u_resolution;

uniform sampler2D u_color_tex;
uniform sampler2D u_normal_depth_tex;
uniform usampler2D u_object_id_tex;
uniform sampler2D u_skia_tex;
uniform sampler2D u_bloom_tex;

uniform vec3 u_rim_halo;
uniform float u_kawase_offset;
uniform float u_bloom_thresh;
uniform float u_flash_boost;
uniform int u_force_rim_halo;

const vec3 INK_COLOR_LIN = vec3(0.003, 0.004, 0.007); // #0B0D14 in linear light

float luma(vec3 c) {
    return dot(c, vec3(0.2126, 0.7152, 0.0722));
}

vec3 srgbToLinear(vec3 c) {
    return pow(max(c, vec3(0.0)), vec3(2.2));
}

vec3 linearToSrgb(vec3 c) {
    return pow(clamp(c, 0.0, 1.0), vec3(1.0 / 2.2));
}

vec4 passOutlineAndSkia() {
    ivec2 res = ivec2(u_resolution);
    ivec2 pix = clamp(ivec2(gl_FragCoord.xy), ivec2(0), res - ivec2(1));

    vec3 col = texelFetch(u_color_tex, pix, 0).rgb;
    vec4 nd_c = texelFetch(u_normal_depth_tex, pix, 0);
    uint id_c = texelFetch(u_object_id_tex, pix, 0).r;

    float scale = max(1.0, u_resolution.y / 1080.0);
    int r_out = int(round(4.0 * scale));
    int r_rim = int(round(6.5 * scale));
    int r_crease = max(1, int(round(1.2 * scale)));

    bool is_silhouette_edge = false;
    bool is_rim_halo = false;
    float min_bg_luma = 1.0;

    // 4px ObjectID dilation outline + 2.5px bright rim halo check
    for (int dy = -r_rim; dy <= r_rim; dy++) {
        for (int dx = -r_rim; dx <= r_rim; dx++) {
            if (dx == 0 && dy == 0) continue;
            float dist_px = length(vec2(float(dx), float(dy)));
            ivec2 q = clamp(pix + ivec2(dx, dy), ivec2(0), res - ivec2(1));
            uint id_q = texelFetch(u_object_id_tex, q, 0).r;

            if (id_q != id_c) {
                // Non-world object draws outer ink boundary onto world or lower-ID overlap
                bool draw_edge = (id_c == 0u && id_q != 0u) || (id_c != 0u && id_q > id_c);
                if (draw_edge && dist_px <= float(r_out) + 0.35) {
                    is_silhouette_edge = true;
                }
                if (id_c == 0u && id_q != 0u && dist_px > float(r_out) && dist_px <= float(r_rim) + 0.35) {
                    is_rim_halo = true;
                    min_bg_luma = min(min_bg_luma, luma(texelFetch(u_color_tex, q, 0).rgb));
                }
            }
        }
    }

    // Check own background pixel luminance for dark-patch rim halo trigger (Y_bg < 0.25)
    float bg_luma_here = (id_c == 0u) ? luma(col) : min_bg_luma;

    // Crisp 1.2px interior normal/depth crease lines within the same ObjectID
    bool is_crease = false;
    if (!is_silhouette_edge) {
        ivec2 offsets[4] = ivec2[4](
            ivec2(r_crease, 0),
            ivec2(-r_crease, 0),
            ivec2(0, r_crease),
            ivec2(0, -r_crease)
        );
        for (int i = 0; i < 4; i++) {
            ivec2 q = clamp(pix + offsets[i], ivec2(0), res - ivec2(1));
            uint id_q = texelFetch(u_object_id_tex, q, 0).r;
            if (id_q == id_c) {
                vec4 nd_q = texelFetch(u_normal_depth_tex, q, 0);
                float n_dot = dot(normalize(nd_c.xyz), normalize(nd_q.xyz));
                float d_rel = abs(nd_c.w - nd_q.w) / max(nd_c.w, 0.8);
                if (n_dot < 0.72 || d_rel > 0.08) {
                    is_crease = true;
                    break;
                }
            }
        }
    }

    if (is_silhouette_edge) {
        col = INK_COLOR_LIN;
    } else if (is_rim_halo && (bg_luma_here < 0.25 || u_force_rim_halo == 1)) {
        col = mix(col, u_rim_halo * 1.35, 0.92);
    } else if (is_crease) {
        col = mix(col, INK_COLOR_LIN, 0.80);
    }

    // Composite top-down Skia RGBA overlay onto bottom-up OpenGL FBO
    vec4 skia_px = texture(u_skia_tex, vec2(v_uv.x, 1.0 - v_uv.y));
    vec3 skia_lin = srgbToLinear(skia_px.rgb);
    col = mix(col, skia_lin, clamp(skia_px.a, 0.0, 1.0));

    return vec4(col, 1.0);
}

vec4 passBloomPrefilter() {
    vec3 col = texture(u_color_tex, v_uv).rgb;
    float y = luma(col);
    float contrib = max(y - u_bloom_thresh, 0.0) / max(y, 1e-4);
    return vec4(col * contrib, 1.0);
}

vec4 passKawaseBlur() {
    vec2 texel = (u_kawase_offset + 0.5) / max(u_resolution, vec2(1.0));
    vec3 acc = vec3(0.0);
    acc += texture(u_color_tex, v_uv + vec2( texel.x,  texel.y)).rgb;
    acc += texture(u_color_tex, v_uv + vec2(-texel.x,  texel.y)).rgb;
    acc += texture(u_color_tex, v_uv + vec2( texel.x, -texel.y)).rgb;
    acc += texture(u_color_tex, v_uv + vec2(-texel.x, -texel.y)).rgb;
    return vec4(acc * 0.25, 1.0);
}

vec4 passFinalComposite() {
    vec3 col = texture(u_color_tex, v_uv).rgb;
    vec3 bloom = texture(u_bloom_tex, v_uv).rgb;
    col += bloom * 0.45 + vec3(u_flash_boost);

    // High-contrast Track B graphic Rec.709 curve (zero muddy haze)
    vec3 x = max(col - 0.008, 0.0);
    vec3 curved = (x * (2.6 * x + 0.06)) / (x * (2.35 * x + 0.42) + 0.035);
    curved = clamp(curved, 0.0, 1.0);
    return vec4(linearToSrgb(curved), 1.0);
}

void main() {
    if (u_pass_mode == 0) {
        out_frag = passOutlineAndSkia();
    } else if (u_pass_mode == 1) {
        out_frag = passBloomPrefilter();
    } else if (u_pass_mode == 2) {
        out_frag = passKawaseBlur();
    } else {
        out_frag = passFinalComposite();
    }
}
