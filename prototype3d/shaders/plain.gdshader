shader_type spatial;
render_mode cull_disabled;
#include "tri.gdshaderinc"
uniform sampler2D noise_nor : repeat_enable, hint_normal, filter_linear_mipmap_anisotropic;
uniform vec3 color : source_color;
uniform float wear = 0.25;
uniform float metal = 0.0;
uniform float rough = 0.6;
uniform float bump = 0.0;
uniform float size = 40.0;
uniform float emit = 0.0;
uniform float flow = 0.0;         // falling water runs along itself
void vertex() { opos = VERTEX; onrm = NORMAL; }
void fragment() {
	vec3 n = normalize(onrm), w = tri_w(n);
	float t = clamp(0.5 + 1.15 * (-0.5 + tri_noise((opos + vec3(0.0, TIME * flow, 0.0)) * vec3(1.1, flow > 0.0 ? 0.25 : 1.1, 1.1), w)), 0.0, 1.0);
	vec3 c = mix(color * (1.0 - wear), min(color * (1.0 + wear), vec3(1.0)), t);
	vec3 nn = bump > 0.0 ? tri_nrm(noise_nor, opos * size / 16.0, w, n, bump * 0.55) : n;
	ALBEDO = c;
	METALLIC = metal;
	ROUGHNESS = rough;
	SPECULAR = 0.4;
	EMISSION = color * emit;
	NORMAL = normalize((VIEW_MATRIX * MODEL_MATRIX * vec4(nn, 0.0)).xyz) * (FRONT_FACING ? 1.0 : -1.0);
}
