#version 150

// UMVFX Atmosphere (Fabulous graphics only):
//  - sky light scatter: bright sky bleeds softly into distant mist (light through tree gaps)
//  - bloom tuned for magic VFX (only very bright pixels)
//  - cool low-saturation grade + soft vignette

uniform sampler2D InSampler;
uniform sampler2D DepthSampler;

in vec2 texCoord;

out vec4 fragColor;

const vec3 LUMA = vec3(0.2126, 0.7152, 0.0722);

vec3 bright(vec2 uv) {
    vec3 c = texture(InSampler, uv).rgb;
    return c * smoothstep(0.78, 1.0, dot(c, LUMA));
}

vec3 skyLight(vec2 uv) {
    float d = texture(DepthSampler, uv).r;
    vec3 c = texture(InSampler, uv).rgb;
    return c * step(0.99999, d) * smoothstep(0.55, 0.95, dot(c, LUMA));
}

void main() {
    vec2 px = 1.0 / vec2(textureSize(InSampler, 0));
    vec3 col = texture(InSampler, texCoord).rgb;
    float depth = texture(DepthSampler, texCoord).r;

    vec3 bloom = vec3(0.0);
    vec3 scatter = vec3(0.0);
    for (int i = 0; i < 12; i++) {
        float a = float(i) * 0.5235988;
        vec2 d = vec2(cos(a), sin(a));
        vec2 d2 = vec2(cos(a + 0.2617994), sin(a + 0.2617994));
        bloom += bright(texCoord + d * px * 4.0);
        bloom += bright(texCoord + d2 * px * 11.0) * 0.7;
        bloom += bright(texCoord + d * px * 24.0) * 0.4;
        scatter += skyLight(texCoord + d2 * px * 40.0);
        scatter += skyLight(texCoord + d * px * 90.0) * 0.7;
    }
    bloom /= 12.0 * 2.1;
    scatter /= 12.0 * 1.7;

    // distant geometry (and sky edges) receive more scattered light
    float far = smoothstep(0.990, 0.9995, depth);
    col += bloom * 0.55;
    col += scatter * (0.18 + 0.32 * far) * vec3(0.95, 0.98, 1.05);

    // grade: slightly desaturated, cool shadows, soft highlights
    float l = dot(col, LUMA);
    col = mix(vec3(l), col, 0.92);
    col += vec3(-0.006, 0.002, 0.018) * (1.0 - l) * (1.0 - l);
    col += vec3(0.010, 0.006, -0.004) * l * l;
    col = clamp(col, 0.0, 1.0);
    col = mix(col, col * col * (3.0 - 2.0 * col), 0.10);

    vec2 v = texCoord - 0.5;
    col *= 1.0 - dot(v, v) * 0.35;

    fragColor = vec4(col, 1.0);
}
