shader_type spatial;
render_mode unshaded, blend_add, cull_back, depth_draw_never, fog_disabled, shadows_disabled;
// The light over the place of a drop: bright along its middle, nothing at its edges, fading into the sky.
uniform vec3 tint : source_color = vec3(1.0, 0.33, 0.16);
instance uniform float strength = 1.0;
varying float high;
void vertex() {
	high = VERTEX.y / 160.0 + 0.5;
}
void fragment() {
	vec3 side = normalize((VIEW_MATRIX * vec4(0.0, 1.0, 0.0, 0.0)).xyz);
	vec3 v = normalize(VIEW - side * dot(VIEW, side));
	float k = clamp(dot(normalize(NORMAL), v), 0.0, 1.0);
	float core = pow(k, 14.0) * 0.55 + pow(k, 3.0) * 0.28;
	ALBEDO = tint * core * strength * pow(1.0 - high, 1.6) * (0.9 + 0.1 * sin(TIME * 3.0));
}
