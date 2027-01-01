shader_type spatial;
render_mode depth_draw_always, cull_disabled;
// River and lake: it runs along UV.y (metres downstream), clear at the edge and deep in the middle.
uniform sampler2D noise_tex : repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D noise_nor : repeat_enable, hint_normal, filter_linear_mipmap_anisotropic;
uniform sampler2D depth_tex : hint_depth_texture, filter_nearest;
uniform vec3 shallow : source_color = vec3(0.33, 0.55, 0.47);
uniform vec3 deep : source_color = vec3(0.045, 0.20, 0.22);
uniform float flow = 0.0;
varying vec3 wp;
void vertex() { wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; }
void fragment() {
	vec2 p = flow > 0.0 ? UV : wp.xz;
	vec2 run = vec2(0.0, -TIME * flow);
	vec3 a = texture(noise_nor, p * 0.09 + run * 0.09 + vec2(TIME * 0.010, 0.0)).xyz * 2.0 - 1.0;
	vec3 b = texture(noise_nor, p * 0.21 + run * 0.24 - vec2(TIME * 0.013, TIME * 0.009)).xyz * 2.0 - 1.0;
	float z = texture(depth_tex, SCREEN_UV).r;
	vec4 w = INV_PROJECTION_MATRIX * vec4(SCREEN_UV * 2.0 - 1.0, z, 1.0);
	float under = clamp((-w.z / w.w) + VERTEX.z, 0.0, 60.0);     // how much water the eye looks through
	float fade = 1.0 - exp(-under * 0.75);
	float n = texture(noise_tex, p * vec2(0.5, 0.16) + run * 0.16).r, m = texture(noise_tex, p * 0.35 + run * 0.35 + 0.4).r;
	float foam = smoothstep(0.42, 0.0, under) * smoothstep(0.38, 0.62, m) * 0.7;
	foam += flow > 0.0 ? smoothstep(0.66, 0.80, n) * 0.35 : 0.0;
	ALBEDO = mix(mix(shallow, deep, fade), vec3(0.86, 0.93, 0.92), clamp(foam, 0.0, 1.0));
	ALPHA = clamp(0.35 + fade * 0.62 + foam, 0.0, 0.97) * smoothstep(0.0, 0.06, under);
	ROUGHNESS = mix(0.07, 0.6, clamp(foam, 0.0, 1.0));
	SPECULAR = 0.55;
	NORMAL = normalize((VIEW_MATRIX * vec4(normalize(vec3((a.x + b.x) * 0.30, 1.0, (a.y + b.y) * 0.30)), 0.0)).xyz);
}
