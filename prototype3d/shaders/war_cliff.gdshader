shader_type spatial;
render_mode cull_disabled;
// Bare rock beside falling water: beds of lighter and darker stone, moss where it lies level, dark and shining where it is wet.
// COLOR.r wet, COLOR.g how far down the face.
uniform sampler2D stone_tex : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D stone_nor : repeat_enable, filter_linear_mipmap_anisotropic;
#include "tri.gdshaderinc"
instance uniform float loose = -1.0;      // a boulder: how wet it is
varying vec2 k;
void vertex() {
	opos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	onrm = normalize(MODEL_NORMAL_MATRIX * NORMAL);
	k = loose < 0.0 ? COLOR.rg : vec2(loose, 0.9);
}
void fragment() {
	vec3 n = normalize(onrm) * (FRONT_FACING ? 1.0 : -1.0), w = tri_w(n);
	float n1 = tri_noise(opos * 0.07, w), n2 = tri_noise(opos * 0.31 + 0.3, w), n3 = tri_noise(opos * 1.1 + 0.7, w);
	vec3 t = tri_tex(stone_tex, opos * 0.13, w).rgb;
	float l = dot(t, vec3(0.2126, 0.7152, 0.0722));
	float bed = texture(noise_tex, vec2(opos.y * 0.21 + n1 * 0.25, 0.37)).r;
	vec3 tone = mix(vec3(0.27, 0.245, 0.21), vec3(0.47, 0.44, 0.385), smoothstep(0.35, 0.65, bed));
	tone = mix(tone, vec3(0.42, 0.33, 0.22), smoothstep(0.52, 0.72, n1) * 0.6);
	vec3 col = tone * (0.62 + l * 1.5) * mix(0.70, 1.25, n2) * mix(0.85, 1.12, n3);
	float wet = clamp(k.x + smoothstep(0.55, 0.7, n1) * 0.15, 0.0, 1.0);
	float moss = smoothstep(0.42, 0.78, n.y + (n2 - 0.5) * 0.9 + (n1 - 0.5) * 0.5);
	moss = max(moss, smoothstep(0.56, 0.70, n2 * 0.6 + n1 * 0.4) * (0.35 + 0.4 * k.x));
	vec3 green = mix(vec3(0.10, 0.145, 0.035), vec3(0.27, 0.32, 0.085), n3 * 0.6 + n2 * 0.4);
	col = mix(col, green, moss * 0.85);
	col *= mix(1.0, 0.50, wet);
	ALBEDO = clamp(col, 0.0, 1.0);
	ROUGHNESS = mix(0.93, 0.34, wet * (1.0 - moss * 0.6));
	SPECULAR = mix(0.25, 0.5, wet);
	vec3 nn = tri_nrm(stone_nor, opos * 0.13, w, n, 0.9 * (1.0 - moss * 0.5));
	float e = 0.05;
	nn += vec3(tri_noise((opos + vec3(e, 0, 0)) * 1.1 + 0.7, w) - n3, tri_noise((opos + vec3(0, e, 0)) * 1.1 + 0.7, w) - n3, tri_noise((opos + vec3(0, 0, e)) * 1.1 + 0.7, w) - n3) * -0.35;
	NORMAL = normalize((VIEW_MATRIX * vec4(normalize(nn), 0.0)).xyz);
}
