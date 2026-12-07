#version 150

// UMVFX Atmosphere: vanilla fog + aerial haze (distant terrain softly fades toward the sky/fog colour)

vec4 linear_fog(vec4 inColor, float vertexDistance, float fogStart, float fogEnd, vec4 fogColor) {
    if (fogEnd <= 0.0 || fogStart > fogEnd) {
        return inColor; // fog disabled (GUI etc.)
    }

    float fogValue = 0.0;
    if (vertexDistance > fogStart) {
        fogValue = vertexDistance < fogEnd ? smoothstep(fogStart, fogEnd, vertexDistance) : 1.0;
    }
    float haze = smoothstep(fogEnd * 0.12, fogEnd * 1.05, vertexDistance) * 0.18;
    float f = 1.0 - (1.0 - fogValue) * (1.0 - haze);
    return vec4(mix(inColor.rgb, fogColor.rgb, f * fogColor.a), inColor.a);
}

float linear_fog_fade(float vertexDistance, float fogStart, float fogEnd) {
    if (vertexDistance <= fogStart) {
        return 1.0;
    } else if (vertexDistance >= fogEnd) {
        return 0.0;
    }

    return smoothstep(fogEnd, fogStart, vertexDistance);
}

float fog_distance(vec3 pos, int shape) {
    if (shape == 0) {
        return length(pos);
    } else {
        float distXZ = length(pos.xz);
        float distY = abs(pos.y);
        return max(distXZ, distY);
    }
}
