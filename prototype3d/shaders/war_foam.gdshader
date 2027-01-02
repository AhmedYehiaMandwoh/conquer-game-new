shader_type spatial;
render_mode cull_disabled, depth_draw_never, shadows_disabled;
// White water where the fall strikes the pool: thick at the foot, torn to flecks as it runs off.
uniform sampler2D noise_tex : repeat_enable, filter_linear_mipmap;
uniform float turn = 1.0;
varying vec2 p;
void vertex() { p = VERTEX.xz; }
void fragment() {
	float away = (turn > 0.0 ? UV.y : 1.0 - UV.y);
	float side = smoothstep(0.0, 0.16, UV.x) * smoothstep(1.0, 0.84, UV.x);
	vec2 q = vec2(p.x, p.y * turn);
	float a = texture(noise_tex, q * 0.16 - vec2(0.0, TIME * 0.11)).r, b = texture(noise_tex, q * 0.37 + vec2(TIME * 0.03, -TIME * 0.17)).r;
	float n = a * 0.55 + b * 0.45;
	float line = mix(0.30, 0.70, pow(away, 0.7));
	ALBEDO = vec3(0.90, 0.95, 0.95);
	ROUGHNESS = 0.7;
	ALPHA = smoothstep(line, line + 0.16, n) * side * smoothstep(1.0, 0.7, away) * 0.9;
}
