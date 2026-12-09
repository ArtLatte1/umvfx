#version 150

// UMVFX Atmosphere: deeper zenith, brighter horizon

#moj_import <minecraft:fog.glsl>

uniform vec4 ColorModulator;
uniform float FogStart;
uniform float FogEnd;
uniform vec4 FogColor;

in float vertexDistance;
in vec3 skyPos;

out vec4 fragColor;

void main() {
    vec4 col = ColorModulator;
    float len = length(skyPos);
    if (len > 0.001) {
        float h = clamp(skyPos.y / len, 0.0, 1.0);
        col.rgb *= mix(vec3(1.03, 1.02, 1.01), vec3(0.90, 0.93, 1.0), h);
    }
    fragColor = linear_fog(col, vertexDistance, FogStart, FogEnd, FogColor);
}
