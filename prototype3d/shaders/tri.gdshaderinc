varying vec3 opos;
varying vec3 onrm;
uniform sampler2D noise_tex : repeat_enable, filter_linear_mipmap_anisotropic;

vec3 tri_w(vec3 n) { vec3 w = pow(abs(n), vec3(6.0)); return w / (w.x + w.y + w.z); }
vec4 tri_tex(sampler2D t, vec3 p, vec3 w) {
	return texture(t, p.zy) * w.x + texture(t, p.xz) * w.y + texture(t, p.xy) * w.z;
}
// tangent-space normals laid onto the three planes and blended (whiteout)
vec3 tri_nrm(sampler2D t, vec3 p, vec3 w, vec3 n, float k) {
	vec3 a = texture(t, p.zy).xyz * 2.0 - 1.0;
	vec3 b = texture(t, p.xz).xyz * 2.0 - 1.0;
	vec3 c = texture(t, p.xy).xyz * 2.0 - 1.0;
	vec3 r = vec3(0.0, a.y, a.x) * w.x + vec3(b.x, 0.0, -b.y) * w.y + vec3(c.x, c.y, 0.0) * w.z;
	return normalize(n + r * k);
}
float tri_noise(vec3 p, vec3 w) { return tri_tex(noise_tex, p, w).r; }
