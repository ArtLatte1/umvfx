#version 150

// UMVFX Atmosphere: fake sun shadows + time-of-day light + water fresnel reflection

#moj_import <minecraft:fog.glsl>

uniform sampler2D Sampler0;

uniform vec4 ColorModulator;
uniform float FogStart;
uniform float FogEnd;
uniform vec4 FogColor;
uniform float GameTime;

in float vertexDistance;
in vec4 vertexColor;
in vec2 texCoord0;
in vec2 lightLevel;
in vec3 worldNormal;
in vec3 viewPos;
in vec3 localPos;
in float isWater;
in float isPlant;

out vec4 fragColor;

const float TAU = 6.2831853;

void main() {
    vec4 color = texture(Sampler0, texCoord0) * vertexColor * ColorModulator;
#ifdef ALPHA_CUTOUT
    if (color.a < ALPHA_CUTOUT) {
        discard;
    }
#endif

    // ---- time of day from the fog (sky horizon) colour ----
    float fogLum = dot(FogColor.rgb, vec3(0.3, 0.5, 0.2));
    float day = smoothstep(0.08, 0.45, fogLum);
    float sunset = clamp((FogColor.r - FogColor.b) * 2.5, 0.0, 1.0);

    vec3 sunCol   = mix(vec3(1.08, 1.03, 0.93), vec3(1.16, 0.96, 0.78), sunset);
    vec3 shadeCol = mix(vec3(0.68, 0.76, 0.92), vec3(0.72, 0.70, 0.88), sunset);

    // ---- fake shadows: full sky light = sunlit, anything under a roof/tree = shadow ----
    float sunlit = smoothstep(0.90, 0.99, lightLevel.y);
    vec3 n = normalize(worldNormal);
    // the sun travels east-west: tops get full sun, east/west walls some, north/south walls little
    float facing = clamp(max(n.y, 0.0) * 0.8 + abs(n.x) * 0.55 + abs(n.z) * 0.2, 0.0, 1.0);
    facing = mix(facing, 0.9, isPlant);
    float lit = sunlit * facing;
    // torches and lamps cancel the shadow
    float amt = day * (1.0 - smoothstep(0.45, 0.95, lightLevel.x) * 0.75);
    color.rgb *= mix(vec3(1.0), mix(shadeCol, sunCol, lit), amt);

    // cool, slightly desaturated palette (misty forest mood)
    float gl = dot(color.rgb, vec3(0.2126, 0.7152, 0.0722));
    color.rgb = mix(vec3(gl), color.rgb, 0.82) * vec3(0.97, 1.0, 1.04);

    // ---- water: wavy normal + fresnel sky reflection ----
    if (isWater > 0.5) {
        float t = GameTime * 1200.0;
        vec3 wn = n;
        if (n.y > 0.5) {
            float a = TAU * (localPos.x + localPos.z) / 8.0 + t * 1.3;
            float b = TAU * (localPos.x - localPos.z) / 4.0 - t * 1.7;
            float c = TAU * localPos.x / 2.0 + t * 0.9;
            wn = normalize(vec3(cos(a) * 0.05 + cos(b) * 0.03 + cos(c) * 0.015,
                                1.0,
                                cos(a) * 0.05 - cos(b) * 0.03 + sin(c) * 0.015));
        }
        vec3 V = normalize(-viewPos);
        float ndv = clamp(dot(V, wn), 0.0, 1.0);
        float fres = pow(1.0 - ndv, 4.0);
        vec3 refl = FogColor.rgb * 1.05 + vec3(0.02, 0.03, 0.05) * day;
        color.rgb = mix(color.rgb * 0.88, refl, fres * 0.8);
        color.a = mix(color.a, 0.96, fres);
        // soft glints in daylight
        float glint = pow(max(0.0, sin(TAU * (localPos.x * 0.5 + localPos.z * 0.25) / 4.0 + t * 2.3)
                                 * sin(TAU * (localPos.z * 0.5 - localPos.x * 0.25) / 4.0 - t * 1.9)), 12.0);
        color.rgb += sunCol * glint * 0.12 * day * sunlit;
    }

    fragColor = linear_fog(color, vertexDistance, FogStart, FogEnd, FogColor);
}
