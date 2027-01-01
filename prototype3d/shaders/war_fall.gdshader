shader_type spatial;
render_mode cull_disabled;
uniform sampler2D noise_tex : repeat_enable, filter_linear_mipmap_anisotropic;
void fragment() {
	float a = texture(noise_tex, vec2(UV.x * 2.6, UV.y * 0.35 - TIME * 0.55)).r, b = texture(noise_tex, vec2(UV.x * 5.0 + 0.3, UV.y * 0.5 - TIME * 0.8)).r;
	float w = smoothstep(0.30, 0.68, a * 0.6 + b * 0.4 + UV.y * 0.16);
	ALBEDO = mix(vec3(0.30, 0.52, 0.50), vec3(0.90, 0.96, 0.96), w);
	ALPHA = mix(0.45, 0.95, w) * smoothstep(0.0, 0.06, UV.x) * smoothstep(1.0, 0.94, UV.x) * smoothstep(1.0, 0.85, UV.y);
	ROUGHNESS = 0.4;
}
