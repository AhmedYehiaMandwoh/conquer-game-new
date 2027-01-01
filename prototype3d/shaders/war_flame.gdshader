shader_type spatial;
render_mode unshaded, blend_mix, cull_disabled, depth_draw_never, shadows_disabled;
// The fire of a smith's hearth on a standing card that turns to the eye: tongues that climb and tear off.
uniform sampler2D noise_tex : repeat_enable, filter_linear_mipmap;
instance uniform float heat = 1.0;
void vertex() {
	vec3 to = INV_VIEW_MATRIX[3].xyz - MODEL_MATRIX[3].xyz;
	vec2 d = normalize(to.xz + vec2(0.0001));
	mat4 m = mat4(vec4(d.y, 0, -d.x, 0), vec4(0, 1, 0, 0), vec4(d.x, 0, d.y, 0), MODEL_MATRIX[3]);
	m[0] *= length(MODEL_MATRIX[0].xyz);
	m[1] *= length(MODEL_MATRIX[1].xyz);
	MODELVIEW_MATRIX = VIEW_MATRIX * m;
}
void fragment() {
	float up = 1.0 - UV.y;
	float who = NODE_POSITION_WORLD.x + NODE_POSITION_WORLD.z;
	vec2 q = vec2(UV.x * 0.16 + who, up * 0.10 - TIME * 0.17);
	float n = textureLod(noise_tex, q, 2.5).r * 0.7 + textureLod(noise_tex, q * 2.6 - vec2(0.0, TIME * 0.16), 2.0).r * 0.3;
	float x = abs(UV.x - 0.5 + (n - 0.5) * 0.45 * up) * 2.0;
	float body = smoothstep(0.0, 0.34, (1.0 - x) * (1.06 - up) + (n - 0.5) * 1.3 * (0.25 + up) - 0.16 * up);
	body *= smoothstep(0.0, 0.06, up) * smoothstep(1.0, 0.75, up) * smoothstep(1.0, 0.7, x);
	vec3 c = mix(vec3(0.85, 0.07, 0.008), vec3(1.0, 0.46, 0.10), smoothstep(0.3, 1.0, body * (1.15 - up)));
	ALBEDO = c * (0.75 + 0.5 * body) * heat;
	ALPHA = clamp(body * 1.15, 0.0, 0.92);
}
