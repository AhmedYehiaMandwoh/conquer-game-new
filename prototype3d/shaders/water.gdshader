shader_type spatial;
#include "tri.gdshaderinc"
uniform sampler2D noise_nor : repeat_enable, hint_normal, filter_linear_mipmap_anisotropic;
uniform vec3 col : source_color;
uniform vec3 deep : source_color;
uniform float wave = 0.3;
void vertex() { opos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; }
void fragment() {
	vec2 p = opos.xz;
	float n = texture(noise_tex, p * wave * 0.3 + vec2(TIME * 0.012, TIME * 0.02)).r * 0.5 + texture(noise_tex, p * wave * 0.5 - vec2(TIME * 0.02, 0.0)).r * 0.5;
	vec3 a = texture(noise_nor, p * wave * 0.7 + vec2(TIME * 0.03, TIME * 0.015)).xyz * 2.0 - 1.0;
	vec3 b = texture(noise_nor, p * wave * 1.3 - vec2(TIME * 0.02, TIME * 0.035)).xyz * 2.0 - 1.0;
	ALBEDO = mix(deep, col, smoothstep(0.2, 0.95, n));
	ROUGHNESS = 0.06;
	SPECULAR = 0.6;
	NORMAL = normalize((VIEW_MATRIX * vec4(normalize(vec3((a.x + b.x) * 0.28, 1.0, (a.y + b.y) * 0.28)), 0.0)).xyz);
}
