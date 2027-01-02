shader_type canvas_item;
// How the world looks from outside the circle: smoky at the rim of the sight; each blow is a pulse of red.
uniform float amount = 0.0;
uniform float pain = 0.0;
void fragment() {
	vec2 p = (UV - 0.5) * vec2(1.0, 0.9);
	float rim = smoothstep(0.28, 0.72, length(p));
	COLOR = vec4(mix(vec3(0.33, 0.12, 0.03), vec3(0.50, 0.02, 0.01), pain * 0.7), clamp(amount * (0.05 + 0.42 * rim) + pain * rim * 0.28, 0.0, 0.85));
}
