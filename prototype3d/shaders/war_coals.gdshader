shader_type spatial;
// A bed of coals in a hearth: black lumps, and the fire in the cracks between them that breathes.
uniform float lumps = 9.0;
instance uniform float heat = 1.0;
vec2 h2(vec2 p) {
	return fract(sin(vec2(dot(p, vec2(127.1, 311.7)), dot(p, vec2(269.5, 183.3)))) * 43758.5453);
}
void fragment() {
	vec2 p = UV * vec2(lumps, lumps * 1.1);
	vec2 c = floor(p);
	float a = 9.0;
	float b = 9.0;
	vec2 who = vec2(0.0);
	for (int y = -1; y <= 1; y++) {
		for (int x = -1; x <= 1; x++) {
			vec2 q = c + vec2(float(x), float(y));
			float d = length(q + 0.15 + h2(q) * 0.7 - p);
			if (d < a) {
				b = a;
				a = d;
				who = h2(q + 7.0);
			} else if (d < b) {
				b = d;
			}
		}
	}
	float crack = 1.0 - smoothstep(0.02, 0.30, b - a);
	float mid = 1.0 - smoothstep(0.25, 0.75, length(UV - 0.5) * 1.3);          // hottest in the middle
	float breath = 0.75 + 0.25 * sin(TIME * 1.7 + who.x * 6.28);
	float glow = (crack * 0.9 + step(0.72, who.y) * 0.35 * breath) * (0.35 + mid) * breath * heat;
	ALBEDO = mix(vec3(0.02, 0.017, 0.016), vec3(0.16, 0.14, 0.13), who.x * (1.0 - crack) * 0.6);
	EMISSION = mix(vec3(0.8, 0.06, 0.005), vec3(1.0, 0.36, 0.06), clamp(glow, 0.0, 1.0)) * glow * 1.1;
	ROUGHNESS = 0.9;
}
