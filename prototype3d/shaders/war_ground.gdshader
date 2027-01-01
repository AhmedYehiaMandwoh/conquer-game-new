shader_type spatial;
// Grass, trodden earth, clay and soot, mixed by what the land says of each spot (COLOR: earth, clay, char, dry).
uniform sampler2D grass_tex : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D grass_nor : hint_normal, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D stone_tex : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D noise_tex : repeat_enable, filter_linear_mipmap_anisotropic;
varying vec3 wp;
varying vec3 wn;
varying vec4 k;
void vertex() {
	wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	wn = NORMAL;
	k = COLOR * 3.0 - 1.0;
}
float edge(float a, float n) { return smoothstep(0.86, 1.14, a + n); }
void fragment() {
	vec2 p = wp.xz;
	float n1 = texture(noise_tex, p * 0.055).r, n2 = texture(noise_tex, p * 0.013 + 0.37).r, n3 = texture(noise_tex, p * 0.0037 + 0.11).r, n4 = texture(noise_tex, p * 0.21 + 0.6).r;
	vec3 tex = mix(texture(grass_tex, p * 0.32).rgb, texture(grass_tex, p.yx * 0.071 + 0.3).rgb, 0.4);
	vec3 grass = mix(tex, tex * vec3(1.05, 1.5, 0.55), 0.75);
	grass *= mix(vec3(0.50, 0.66, 0.44), vec3(0.80, 0.90, 0.58), smoothstep(0.25, 0.75, n3 * 0.5 + n2 * 0.5));
	grass = mix(grass, grass * vec3(1.22, 1.03, 0.80), edge(k.a, n2));
	float st = dot(texture(stone_tex, p * 0.5).rgb, vec3(0.333)) * 0.5 + dot(texture(grass_tex, p * 0.9).rgb, vec3(0.5));
	vec3 earth = mix(vec3(0.20, 0.135, 0.078), vec3(0.37, 0.27, 0.165), n1) * mix(0.72, 1.3, n4) * (0.75 + st * 1.1);
	vec3 clay = mix(vec3(0.20, 0.085, 0.04), vec3(0.40, 0.20, 0.09), n1) * mix(0.75, 1.25, n4);
	float steep = smoothstep(0.80, 0.62, wn.y);                // cut banks show their earth, in layers
	earth *= mix(1.0, 0.82 + 0.3 * sin(wp.y * 7.0 + n1 * 9.0), steep);
	clay *= mix(1.0, 0.80 + 0.35 * sin(wp.y * 6.0 + n1 * 8.0), steep);
	float e = max(edge(k.r, n1), steep * 0.9), c = edge(k.g, n1);
	vec3 col = mix(mix(grass, earth, e), clay, c);
	col = mix(col, vec3(0.03, 0.027, 0.024), edge(k.b, n1));
	ALBEDO = col * 0.85;
	ROUGHNESS = 0.95;
	SPECULAR = 0.25;
	vec3 t = texture(grass_nor, p * 0.32).xyz * 2.0 - 1.0;
	float q = texture(noise_tex, p * 0.21 + vec2(0.62, 0.6)).r - n4, r = texture(noise_tex, p * 0.21 + vec2(0.6, 0.62)).r - n4;
	vec3 nn = wn + vec3(t.x, 0.0, -t.y) * 0.45 * (1.0 - e) - vec3(q, 0.0, r) * 1.6 * max(e, c);
	NORMAL = normalize((VIEW_MATRIX * vec4(normalize(nn), 0.0)).xyz);
}
