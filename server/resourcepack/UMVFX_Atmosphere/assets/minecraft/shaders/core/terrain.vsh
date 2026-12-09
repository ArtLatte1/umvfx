#version 150

// UMVFX Atmosphere (vanilla core shader "shader pack" look)
//  - plant sway (cutout layer), water ripple (translucent layer)
//  - passes raw light levels, normal and positions to terrain.fsh for fake sun shadows and water reflection

#moj_import <minecraft:light.glsl>
#moj_import <minecraft:fog.glsl>

in vec3 Position;
in vec4 Color;
in vec2 UV0;
in ivec2 UV2;
in vec3 Normal;

uniform sampler2D Sampler2;

uniform mat4 ModelViewMat;
uniform mat4 ProjMat;
uniform vec3 ModelOffset;
uniform int FogShape;
uniform float GameTime;

out float vertexDistance;
out vec4 vertexColor;
out vec2 texCoord0;
out vec2 lightLevel;   // x = block light 0..1, y = sky light 0..1
out vec3 worldNormal;
out vec3 viewPos;      // camera-relative position
out vec3 localPos;     // section-local position (0..16)
out float isWater;
out float isPlant;

const float TAU = 6.2831853;

void main() {
    vec3 pos = Position + ModelOffset;

    float t = GameTime * 1200.0;
    // section-local phases with periods dividing 16 → seamless across chunk sections
    float ph = TAU * (Position.x + Position.z) / 16.0;
    float ph2 = TAU * (Position.x - Position.z) / 8.0;
    vec3 c = Color.rgb;
    isWater = 0.0;
    isPlant = 0.0;

#ifdef ALPHA_CUTOUT
    if (ALPHA_CUTOUT < 0.3) {
        isPlant = 1.0;
        // biome-tinted green plants → gentle wind
        if (c.g > c.r * 1.04 && c.g > c.b * 1.08) {
            float gust = 0.6 + 0.4 * sin(t * 0.35 + ph * 0.5);
            float sway = (sin(t * 2.1 + ph) * 0.025 + sin(t * 4.7 + ph2) * 0.006) * gust;
            pos.x += sway;
            pos.z += sway * 0.55;
        }
    }
#else
    // biome-tinted water
    if (c.b > c.r * 1.25 && c.b > c.g * 1.05) {
        isWater = 1.0;
        float fy = fract(Position.y);
        if (fy > 0.84 && fy < 0.95) {
            pos.y += sin(t * 1.2 + ph) * 0.012 + sin(t * 2.0 + ph2) * 0.006 - 0.015;
        }
    }
#endif

    gl_Position = ProjMat * ModelViewMat * vec4(pos, 1.0);

    vertexDistance = fog_distance(pos, FogShape);
    vertexColor = Color * minecraft_sample_lightmap(Sampler2, UV2);
    texCoord0 = UV0;
    lightLevel = clamp(vec2(UV2) / 240.0, 0.0, 1.0);
    worldNormal = Normal;
    viewPos = pos;
    localPos = Position;
}
