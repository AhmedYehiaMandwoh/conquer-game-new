shader_type spatial;
render_mode cull_disabled, diffuse_burley;
uniform vec3 a : source_color;
uniform vec3 b : source_color;
uniform vec3 c : source_color;
uniform float sway = 0.05;
uniform vec3 heart = vec3(0.0, 3.6, 0.0);  // leaves are lit as a crown, not each alone
uniform float round_ = 0.55;
uniform float through = 0.5;
varying float shade;
void vertex() {
	shade = COLOR.r;
	vec3 wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	float k = sway * clamp(VERTEX.y * 0.3, 0.0, 1.6);
	VERTEX += vec3(sin(TIME * 1.1 + wp.x * 0.35 + wp.z * 0.2), 0.0, cos(TIME * 0.9 + wp.z * 0.4)) * k;
	VERTEX += vec3(sin(TIME * 5.0 + wp.x * 7.0 + shade * 6.0), cos(TIME * 4.3 + wp.z * 8.0), sin(TIME * 4.7 + wp.y * 6.0)) * sway * 0.13;
	NORMAL = normalize(mix(NORMAL * sign(dot(NORMAL, VERTEX - heart) + 0.001), normalize(VERTEX - heart), round_));
}
void fragment() {
	vec3 k = shade < 0.5 ? mix(a, b, shade * 2.0) : mix(b, c, shade * 2.0 - 1.0);
	ALBEDO = k;
	ROUGHNESS = 0.5;
	SPECULAR = 0.25;
	BACKLIGHT = k * through;
	NORMAL = normalize(NORMAL);
}
