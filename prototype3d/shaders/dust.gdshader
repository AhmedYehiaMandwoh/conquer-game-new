shader_type spatial;
render_mode blend_mix, cull_disabled, depth_draw_never, shadows_disabled, specular_disabled, diffuse_burley;
// one puff of dust: red of its colour is its age, green which one it is
uniform sampler2D noise : repeat_enable, filter_linear_mipmap;
uniform vec3 tone : source_color = vec3(0.62, 0.55, 0.46);
void vertex() {
	mat4 m = mat4(INV_VIEW_MATRIX[0], INV_VIEW_MATRIX[1], INV_VIEW_MATRIX[2], MODEL_MATRIX[3]);
	float big = length(MODEL_MATRIX[0].xyz);
	MODELVIEW_MATRIX = VIEW_MATRIX * m * mat4(vec4(big, 0, 0, 0), vec4(0, big, 0, 0), vec4(0, 0, big, 0), vec4(0, 0, 0, 1));
	NORMAL = (inverse(MODEL_MATRIX) * vec4(0.0, 1.0, 0.0, 0.0)).xyz;
}
void fragment() {
	vec2 p = UV * 2.0 - 1.0;
	float n = texture(noise, UV * 0.5 + vec2(COLOR.g * 7.0, COLOR.g * 3.0)).r;
	float a = smoothstep(0.0, 0.7, 1.0 - length(p) + (n - 0.5) * 0.7) * smoothstep(0.0, 0.25, 1.0 - length(p));
	ALBEDO = tone * (0.75 + 0.5 * n);
	NORMAL = normalize((VIEW_MATRIX * vec4(0.0, 1.0, 0.0, 0.0)).xyz);
	ROUGHNESS = 1.0;
	ALPHA = a * (1.0 - COLOR.r) * (1.0 - COLOR.r) * 0.75;
}
