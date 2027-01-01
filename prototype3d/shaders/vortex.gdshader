shader_type spatial;
render_mode cull_disabled, unshaded;
varying vec3 o;
void vertex() { o = VERTEX; }
void fragment() {
	vec2 p = vec2(abs(o.x) > abs(o.z) ? o.x : o.z, o.y - 2.15);
	p = vec2(length(o.xz) * sign(o.x + o.z), o.y - 2.15);
	float r = length(p), a = atan(p.y, p.x);
	float s = 0.5 + 0.5 * sin(a * 3.0 + r * 6.0 - TIME * 2.2);
	float t = 0.5 + 0.5 * sin(a * 5.0 - r * 9.0 + TIME * 1.3);
	vec3 c = mix(vec3(0.02, 0.10, 0.34), vec3(0.20, 0.68, 1.0), s * 0.65 + t * 0.2);
	ALBEDO = mix(vec3(0.8, 0.97, 1.0) * 1.4, c, smoothstep(0.0, 0.75, r));
}
