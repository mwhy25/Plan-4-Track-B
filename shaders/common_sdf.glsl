// Shared SDF primitives, boolean operators, and procedural pattern helpers

struct HitInfo {
    float dist;
    uint obj_id;
    float mat_id;
    vec3 custom_normal;
    float custom_normal_mix;
};

HitInfo hitMin(HitInfo a, HitInfo b) {
    return (a.dist <= b.dist) ? a : b;
}

float opSmoothUnion(float d1, float d2, float k) {
    float h = clamp(0.5 + 0.5 * (d2 - d1) / max(k, 1e-4), 0.0, 1.0);
    return mix(d2, d1, h) - k * h * (1.0 - h);
}

float opSubtract(float d1, float d2) {
    return max(-d1, d2);
}

mat2 rot2D(float a) {
    float c = cos(a);
    float s = sin(a);
    return mat2(c, -s, s, c);
}

float sdSphere(vec3 p, float r) {
    return length(p) - r;
}

float sdBox(vec3 p, vec3 b) {
    vec3 q = abs(p) - b;
    return length(max(q, 0.0)) + min(max(q.x, max(q.y, q.z)), 0.0);
}

float sdRoundBox(vec3 p, vec3 b, float r) {
    vec3 q = abs(p) - b;
    return length(max(q, 0.0)) + min(max(q.x, max(q.y, q.z)), 0.0) - r;
}

float sdCapsule(vec3 p, vec3 a, vec3 b, float r) {
    vec3 pa = p - a;
    vec3 ba = b - a;
    float h = clamp(dot(pa, ba) / max(dot(ba, ba), 1e-5), 0.0, 1.0);
    return length(pa - ba * h) - r;
}

float sdCylinder(vec3 p, float h, float r) {
    vec2 d = abs(vec2(length(p.xz), p.y)) - vec2(r, h);
    return min(max(d.x, d.y), 0.0) + length(max(d, 0.0));
}

float sdOctahedron(vec3 p, float s) {
    p = abs(p);
    return (p.x + p.y + p.z - s) * 0.57735027;
}

// Sharp involute-style polar gear SDF extruded along Z
float sdPolarGear(vec3 p, float radius, float thickness, float teeth) {
    float ang = atan(p.y, p.x);
    float tooth_wave = smoothstep(-0.35, 0.35, cos(ang * teeth));
    float r = length(p.xy) - (radius + 0.14 * tooth_wave);
    float ring = max(r, -(length(p.xy) - radius * 0.36));
    vec2 d = vec2(ring, abs(p.z) - thickness);
    return min(max(d.x, d.y), 0.0) + length(max(d, 0.0)) - 0.02;
}

// Analytic 2D Voronoi edge metric for plaza mosaic tiles
vec2 voronoi2D(vec2 x) {
    vec2 n = floor(x);
    vec2 f = fract(x);
    float md = 8.0;
    float id = 0.0;
    for (int j = -1; j <= 1; j++) {
        for (int i = -1; i <= 1; i++) {
            vec2 g = vec2(float(i), float(j));
            vec2 o = fract(sin(vec2(dot(n + g, vec2(127.1, 311.7)), dot(n + g, vec2(269.5, 183.3)))) * 43758.5453);
            vec2 r = g + o - f;
            float d = dot(r, r);
            if (d < md) {
                md = d;
                id = o.x;
            }
        }
    }
    return vec2(sqrt(md), id);
}
