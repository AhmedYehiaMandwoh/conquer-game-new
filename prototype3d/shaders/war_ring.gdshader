shader_type spatial;
render_mode unshaded, cull_disabled, depth_draw_never, fog_disabled, shadows_disabled;
// The curtain of the closing circle: rays of bronze light standing on the ground, waves of the bell's sound climbing through
// them, and a bright seam where it cuts the land, the walls and the water.
uniform sampler2D noise_tex : repeat_enable, filter_linear_mipmap;
uniform sampler2D depth_tex : hint_depth_texture, filter_nearest;
uniform vec3 low : source_color = vec3(1.0, 0.36, 0.05);
uniform vec3 high : source_color = vec3(1.0, 0.72, 0.28);
uniform float wide = 70.0;
uniform float haste = 0.0;
varying vec3 at;
varying vec3 flat_at;
void vertex() {
	at = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	flat_at = VERTEX;
}
// the same grain at every width: rays double in number as it grows, one set melting into the next
float rays(float a, float y, float l) {
	float n = exp2(floor(l));
	float k = smoothstep(0.0, 1.0, fract(l));
	return mix(textureLod(noise_tex, vec2(a * n, y), 1.0).r, textureLod(noise_tex, vec2(a * n * 2.0, y), 1.0).r, k);
}
void fragment() {
	float a = atan(flat_at.z, flat_at.x) / 6.2831853;
	float l = max(log2(wide / 5.0), 0.0);
	float y = at.y;
	float up = clamp((y + 4.0) / 75.0, 0.0, 1.0);
	float n = rays(a, y * 0.006 - TIME * 0.02, l) * 0.6 + rays(a * 3.0, y * 0.012 - TIME * 0.045, l) * 0.4;
	float ray = smoothstep(0.46, 0.74, n);
	float wave = fract(y * 0.055 - TIME * mix(0.16, 0.42, haste));
	wave = smoothstep(0.80, 0.97, wave) * smoothstep(1.0, 0.97, wave);
	float body = (0.07 + 0.40 * ray + 0.14 * wave) * pow(1.0 - up, 1.5);
	float z = texture(depth_tex, SCREEN_UV).r;
	vec4 v = INV_PROJECTION_MATRIX * vec4(SCREEN_UV * 2.0 - 1.0, z, 1.0);
	float gap = (VERTEX.z - v.z / v.w) * abs(dot(normalize(NORMAL), VIEW) * 0.8 + 0.2);
	float d = length(VERTEX);
	float seam = exp(-max(gap, 0.0) * mix(3.2, 1.0, clamp(d / 90.0, 0.0, 1.0)));
	vec3 c = mix(low, high, clamp(ray * 0.7 + seam * 0.8 + wave * 0.4, 0.0, 1.0));
	ALBEDO = c * (1.0 + seam * 1.3 + haste * 0.25);
	ALPHA = clamp(body * (1.0 + haste * 0.35) + seam * 0.8, 0.0, 0.92) * smoothstep(0.2, 2.5, d);
}
