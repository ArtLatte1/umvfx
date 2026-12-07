#version 150

// UMVFX Atmosphere (Fabulous graphics only): soft bloom + colour grade + vignette

uniform sampler2D InSampler;

in vec2 texCoord;

out vec4 fragColor;

const vec3 LUMA = vec3(0.2126, 0.7152, 0.0722);

vec3 bright(vec2 uv) {
    vec3 c = texture(InSampler, uv).rgb;
    float l = dot(c, LUMA);
    return c * smoothstep(0.60, 0.98, l);
}

void main() {
    vec2 px = 1.0 / vec2(textureSize(InSampler, 0));
    vec3 col = texture(InSampler, texCoord).rgb;

    // bloom: two rings of 12 taps
    vec3 bloom = vec3(0.0);
    for (int i = 0; i < 12; i++) {
        float a = float(i) * 0.5235988;
        vec2 d = vec2(cos(a), sin(a));
        vec2 d2 = vec2(cos(a + 0.2617994), sin(a + 0.2617994));
        bloom += bright(texCoord + d * px * 5.0);
        bloom += bright(texCoord + d2 * px * 13.0) * 0.65;
        bloom += bright(texCoord + d * px * 26.0) * 0.35;
    }
    bloom /= 12.0 * 2.0;
    col += bloom * 0.6;

    // grade: saturation, split toning (cool shadows / warm highlights), gentle S-curve
    float l = dot(col, LUMA);
    col = mix(vec3(l), col, 1.14);
    col += vec3(-0.010, 0.004, 0.030) * (1.0 - l) * (1.0 - l);
    col += vec3(0.030, 0.012, -0.020) * l * l;
    col = clamp(col, 0.0, 1.0);
    col = mix(col, col * col * (3.0 - 2.0 * col), 0.22);

    // vignette
    vec2 v = texCoord - 0.5;
    col *= 1.0 - dot(v, v) * 0.62;

    fragColor = vec4(col, 1.0);
}
