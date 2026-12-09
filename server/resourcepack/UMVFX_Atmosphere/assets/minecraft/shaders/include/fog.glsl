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
    // misty aerial haze: starts close, cool blue-grey version of the horizon colour
    float haze = smoothstep(fogEnd * 0.04, fogEnd * 0.85, vertexDistance) * 0.42;
    float fl = dot(fogColor.rgb, vec3(0.3333));
    vec3 hazeCol = mix(fogColor.rgb, vec3(fl) * vec3(0.93, 0.98, 1.08), 0.55);
    vec3 c = mix(inColor.rgb, hazeCol, haze * fogColor.a);
    return vec4(mix(c, fogColor.rgb, fogValue * fogColor.a), inColor.a);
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
