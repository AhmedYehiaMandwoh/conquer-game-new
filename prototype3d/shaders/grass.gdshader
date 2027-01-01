shader_type spatial;
render_mode cull_disabled;
uniform vec3 a : source_color = vec3(0.12, 0.25, 0.06);
uniform vec3 c : source_color = vec3(0.40, 0.52, 0.19);
varying float h;
varying float r;
void vertex() {
	h = UV.y;
	r = INSTANCE_CUSTOM.r;
	vec3 wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	VERTEX.xz += vec2(sin(TIME * 1.7 + wp.x * 0.7 + wp.z * 0.4), cos(TIME * 1.4 + wp.z * 0.8)) * 0.05 * h * h;
	NORMAL = vec3(0.0, 1.0, 0.0);
}
void fragment() {
	vec3 k = mix(a, c, clamp(h * 0.65 + r * 0.4 - 0.1, 0.0, 1.0));
	ALBEDO = k * mix(0.55, 1.0, h);
	ROUGHNESS = 0.7;
	SPECULAR = 0.15;
	BACKLIGHT = k * 0.22;
	NORMAL = normalize((VIEW_MATRIX * vec4(0.0, 1.0, 0.0, 0.0)).xyz);
}
