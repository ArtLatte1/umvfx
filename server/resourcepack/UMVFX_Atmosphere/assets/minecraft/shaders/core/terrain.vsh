#version 150

// UMVFX Atmosphere: vanilla terrain.vsh + plant sway (cutout layer) + water ripple (translucent layer)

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

const float TAU = 6.2831853;

void main() {
    vec3 pos = Position + ModelOffset;

    // seconds since day start (GameTime = 0..1 over 24000 ticks)
    float t = GameTime * 1200.0;
    // Position is section-local (0..16): phases use periods that divide 16 so waves stay seamless across sections
    float ph = TAU * (Position.x + Position.z) / 16.0;
    float ph2 = TAU * (Position.x - Position.z) / 8.0;
    vec3 c = Color.rgb;

#ifdef ALPHA_CUTOUT
    // cutout layer (grass, flowers, ferns, crops, vines): biome-tinted green → gentle wind
    if (ALPHA_CUTOUT < 0.3 && c.g > c.r * 1.04 && c.g > c.b * 1.08) {
        float gust = 0.6 + 0.4 * sin(t * 0.35 + ph * 0.5);
        float sway = (sin(t * 2.1 + ph) * 0.025 + sin(t * 4.7 + ph2) * 0.006) * gust;
        pos.x += sway;
        pos.z += sway * 0.55;
    }
#else
    // translucent layer: biome-tinted water surface (height 14/16) → slow ripple
    float fy = fract(Position.y);
    if (fy > 0.84 && fy < 0.95 && c.b > c.r * 1.25 && c.b > c.g * 1.05) {
        pos.y += sin(t * 1.2 + ph) * 0.012 + sin(t * 2.0 + ph2) * 0.006 - 0.015;
    }
#endif

    gl_Position = ProjMat * ModelViewMat * vec4(pos, 1.0);

    vertexDistance = fog_distance(pos, FogShape);
    vertexColor = Color * minecraft_sample_lightmap(Sampler2, UV2);
    texCoord0 = UV0;
}
