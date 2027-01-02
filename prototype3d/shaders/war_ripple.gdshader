shader_type spatial;
render_mode unshaded, blend_mix, cull_disabled, depth_draw_never, shadows_disabled;
// A ring that spreads on the water and is gone: a bright crest, a fainter one within it, both broken up like foam.
uniform sampler2D noise_tex : repeat_enable, filter_linear_mipmap;
instance uniform float age = 0.0;
void fragment() {
	vec2 q = UV * 2.0 - 1.0;
	float r = length(q);
	float at = mix(0.12, 0.92, 1.0 - pow(1.0 - age, 1.8));
	float thin = mix(26.0, 13.0, age);
	float crest = exp(-pow((r - at) * thin, 2.0)) + 0.45 * exp(-pow((r - at * 0.62) * thin, 2.0));
	float n = textureLod(noise_tex, UV * 0.7 + 0.13 * age, 1.0).r;
	float foam = (1.0 - age) * smoothstep(at, 0.0, r) * smoothstep(0.50, 0.68, n) * smoothstep(0.5, 0.0, age);
	ALBEDO = vec3(0.80, 0.90, 0.90);
	ALPHA = clamp(crest * (0.35 + 0.65 * smoothstep(0.35, 0.6, n)) * pow(1.0 - age, 1.5) * 0.55 + foam * 0.55, 0.0, 0.8) * smoothstep(1.0, 0.9, r);
}
