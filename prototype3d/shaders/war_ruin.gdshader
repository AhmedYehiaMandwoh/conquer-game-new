shader_type spatial;
render_mode cull_disabled;
#include "tri.gdshaderinc"
// Every surface of a house the war went through: grime, soot (COLOR.r), plaster fallen off its bricks, torn cloth.
uniform bool is_photo = false;
uniform bool bricks = false;       // plaster with bricks under it
uniform bool torn = false;
uniform sampler2D diff : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D nor : repeat_enable, filter_linear_mipmap_anisotropic;
uniform vec3 tint : source_color = vec3(0.5);
uniform float size = 0.5;
uniform float mixk = 0.5;
uniform float bright = 1.0;
uniform float bump = 0.5;
uniform float rough = 0.8;
uniform float metal = 0.0;
uniform float emit = 0.0;
varying float burn;
void vertex() { opos = VERTEX; onrm = NORMAL; burn = COLOR.r; if (COLOR.r > 0.999 && COLOR.g > 0.999) { burn = 0.0; } }
void fragment() {
	vec3 n = normalize(onrm), w = tri_w(n);
	float n1 = tri_noise(opos * 0.11, w), n2 = tri_noise(opos * 0.045 + 0.4, w), n3 = tri_noise(opos * 0.5 + 0.2, w);
	vec3 col = tint, nn = n;
	if (is_photo) {
		vec3 d = tri_tex(diff, opos * size, w).rgb;
		col = mix(d, tint * dot(d, vec3(0.2126, 0.7152, 0.0722)) * bright * 2.6, mixk);
		nn = tri_nrm(nor, opos * size, w, n, bump);
	}
	if (bricks) {
		vec2 q = abs(n.y) > 0.7 ? opos.xz : vec2(opos.x + opos.z, opos.y);
		vec2 b = vec2(0.30, 0.10);
		q.x += mod(floor(q.y / b.y), 2.0) * 0.15;
		vec2 e = mod(q, b), id = floor(q / b);
		vec2 m2 = min(e, b - e);
		float line = 1.0 - smoothstep(0.004, 0.012 + fwidth(q.y), min(m2.x, m2.y));
		float h = fract(sin(dot(id, vec2(127.1, 311.7))) * 43758.5);
		vec3 br = mix(mix(vec3(0.15, 0.06, 0.035), vec3(0.25, 0.09, 0.048), h), vec3(0.16, 0.14, 0.12), line);
		float bare = smoothstep(0.585, 0.60, n2 * 0.75 + n3 * 0.25);
		col = mix(col * mix(0.55, 1.05, smoothstep(0.3, 0.6, n1)), br, bare);
		float lip = smoothstep(0.57, 0.585, n2 * 0.75 + n3 * 0.25) * (1.0 - bare);
		col *= 1.0 - lip * 0.5;
	} else {
		col *= mix(0.5, 1.1, smoothstep(0.3, 0.62, n1)) * mix(0.85, 1.12, n3);
	}
	if (torn && tri_noise(opos * 0.075 + 0.7, w) > 0.635) { discard; }
	float soot = smoothstep(0.50, 1.10, burn + n1 * 0.9 - 0.1) * step(0.01, burn);
	col = mix(col, vec3(0.012, 0.011, 0.010), soot);
	ALBEDO = clamp(col, 0.0, 1.0);
	METALLIC = metal * (1.0 - soot);
	ROUGHNESS = mix(rough, 0.95, soot);
	SPECULAR = 0.3;
	EMISSION = tint * emit;
	NORMAL = normalize((VIEW_MATRIX * MODEL_MATRIX * vec4(nn, 0.0)).xyz) * (FRONT_FACING ? 1.0 : -1.0);
}
