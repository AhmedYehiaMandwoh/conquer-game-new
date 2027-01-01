shader_type spatial;
render_mode cull_disabled;
#include "tri.gdshaderinc"
// Old bronze, with the green run down it. Lies in the bell's own space, so the streaks lean with the bell.
uniform sampler2D noise_nor : repeat_enable, hint_normal, filter_linear_mipmap_anisotropic;
void vertex() { opos = VERTEX; onrm = NORMAL; }
void fragment() {
	vec3 n = normalize(onrm), w = tri_w(n);
	float a = tri_noise(opos * vec3(0.075, 0.018, 0.075), w), c = tri_noise(opos * 0.42 + 0.3, w);
	float g = a * 0.8 + c * 0.2;
	vec3 k = mix(vec3(0.30, 0.155, 0.050), vec3(0.155, 0.105, 0.050), smoothstep(0.38, 0.49, g));
	k = mix(k, vec3(0.075, 0.20, 0.165), smoothstep(0.49, 0.62, g));
	ALBEDO = k * mix(0.6, 1.5, c);
	METALLIC = mix(0.85, 0.15, smoothstep(0.45, 0.60, g));
	ROUGHNESS = mix(0.36, 0.72, smoothstep(0.42, 0.62, g)) + (c - 0.5) * 0.2;
	vec3 nn = tri_nrm(noise_nor, opos * 0.5, w, n, 0.35);
	NORMAL = normalize((VIEW_MATRIX * MODEL_MATRIX * vec4(nn, 0.0)).xyz) * (FRONT_FACING ? 1.0 : -1.0);
}
