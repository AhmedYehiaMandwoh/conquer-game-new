shader_type spatial;
#include "tri.gdshaderinc"
uniform sampler2D diff : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D rough_tex : repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D nor : repeat_enable, filter_linear_mipmap_anisotropic;
uniform vec3 tint : source_color;
uniform float size = 0.5;
uniform float mixk = 0.5;
uniform float bright = 1.0;
uniform float bump = 0.8;
uniform float vary = 0.3;
uniform float rough = -1.0;
uniform vec2 brick = vec2(0.0);   // width and height of a flagstone, 0 for none
uniform float mortar = 0.03;
void vertex() { opos = VERTEX; onrm = NORMAL; }
float h21(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
void fragment() {
	vec3 n = normalize(onrm), w = tri_w(n), p = opos * size;
	vec3 d = tri_tex(diff, p, w).rgb;
	float bw = dot(d, vec3(0.2126, 0.7152, 0.0722));
	float lum = bw * (tri_noise(opos * 0.09, w) * vary * 2.0 + bright * 2.6 - vary);
	vec3 col = mix(d, tint * lum, mixk);
	vec3 nn = tri_nrm(nor, p, w, n, bump * 0.9);
	float ro = rough >= 0.0 ? rough : tri_tex(rough_tex, p, w).r;
	if (brick.x > 0.0) {
		vec2 q = opos.xz + (vec2(texture(noise_tex, opos.xz * 0.22).r, texture(noise_tex, opos.zx * 0.22 + 0.4).r) - 0.5) * 0.045;
		float row = floor(q.y / brick.y);
		q.x += mod(row, 2.0) * 0.5 * brick.x;
		vec2 id = vec2(floor(q.x / brick.x), row);
		vec2 e = vec2(mod(q.x, brick.x), mod(q.y, brick.y));
		vec2 m2 = min(e, brick - e);
		float aa = fwidth(opos.x) + fwidth(opos.z);
		float m = 1.0 - smoothstep(mortar * 0.5, mortar * 1.15 + aa * 0.5, min(m2.x, m2.y));
		vec3 stone = mix(vec3(0.68, 0.67, 0.66), vec3(1.12, 1.1, 1.05), h21(id));
		col *= mix(stone, vec3(0.2, 0.22, 0.14), m * 0.9);
		vec2 g = vec2(e.x < brick.x - e.x ? -1.0 : 1.0, e.y < brick.y - e.y ? -1.0 : 1.0) * step(m2, m2.yx) * m;
		nn = normalize(nn + vec3(g.x, 0.0, g.y) * 0.45);
		ro = mix(ro, 0.95, m);
	}
	ALBEDO = clamp(col, 0.0, 1.0);
	ROUGHNESS = clamp(ro, 0.05, 1.0);
	SPECULAR = 0.4;
	NORMAL = normalize((VIEW_MATRIX * MODEL_MATRIX * vec4(nn, 0.0)).xyz) * (FRONT_FACING ? 1.0 : -1.0);
}
