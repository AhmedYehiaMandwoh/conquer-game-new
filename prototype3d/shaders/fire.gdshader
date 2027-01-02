shader_type spatial;
render_mode unshaded, blend_mix, cull_disabled, depth_draw_never, shadows_disabled, ambient_light_disabled;
// what: 0 the ribbon behind a blow, 1 the flame round an end of the staff, 2 the heat along the staff, 3 one tongue or ember
uniform int what = 0;
uniform sampler2D noise : repeat_enable, filter_linear_mipmap;
uniform float burn = 1.0;
uniform float thin = 0.0;             // 1 on a blade: the flame licks along it and the steel stays to be seen
uniform vec3 drag = vec3(0.0);        // where the flame is blown, in the world
uniform vec3 fist = vec3(0.0);
uniform vec3 blade = vec3(0.0, 1.0, 0.0);      // from the fist to the far end, in the world
uniform vec3 butt = vec3(0.0, -1.0, 0.0);      // and to the near one
varying vec3 at;
varying float tall;

vec3 fire(float h) {
	vec3 c = mix(vec3(0.42, 0.02, 0.0), vec3(1.35, 0.17, 0.008), smoothstep(0.0, 0.4, h));
	c = mix(c, vec3(2.1, 0.62, 0.05), smoothstep(0.35, 0.8, h));
	return mix(c, vec3(3.0, 1.75, 0.5), smoothstep(0.8, 1.15, h));
}

void vertex() {
	at = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	tall = 0.0;
	if (what == 1) {
		vec3 out_ = normalize(mat3(MODEL_MATRIX) * NORMAL);
		float n = textureLod(noise, at.xz * 0.9 + vec2(at.y * 1.3 - TIME * 1.7, TIME * 0.6), 0.0).r;
		float up = clamp(out_.y * 0.5 + 0.5, 0.0, 1.0);
		tall = n * up;
		at += out_ * (n - 0.35) * mix(0.05, 0.03, thin) + (vec3(0.0, mix(0.26, 0.17, thin), 0.0) + drag) * n * up * up;
		VERTEX = (inverse(MODEL_MATRIX) * vec4(at, 1.0)).xyz;
	} else if (what == 3) {
		mat4 m = mat4(INV_VIEW_MATRIX[0], INV_VIEW_MATRIX[1], INV_VIEW_MATRIX[2], MODEL_MATRIX[3]);
		float big = length(MODEL_MATRIX[0].xyz);
		MODELVIEW_MATRIX = VIEW_MATRIX * m * mat4(vec4(big, 0, 0, 0), vec4(0, big, 0, 0), vec4(0, 0, big, 0), vec4(0, 0, 0, 1));
	}
}

void fragment() {
	float h;
	float a;
	if (what == 0) {
		float n = texture(noise, vec2(UV2.x * 0.42, UV.y * 0.55 + TIME * 0.5)).r * 0.65 + texture(noise, vec2(UV2.x * 0.7 - TIME * 0.4, UV.y * 0.8)).g * 0.35;
		float edge = smoothstep(0.0, 0.75, UV.y) * (1.0 - smoothstep(0.93, 1.0, UV.y) * 0.8);
		h = pow(1.0 - UV.x, 1.15) * edge * UV2.y;
		a = smoothstep(0.30, 0.72, h * 1.05 + n * 0.55 - 0.08 - UV.x * 0.2) * smoothstep(0.0, 0.12, h);
		h = h * 0.75 + n * 0.42 - 0.08;
	} else if (what == 1) {
		float n = texture(noise, vec2(at.x + at.z, at.y * 0.8 - TIME * 1.5) * 1.5).g;
		float face_ = abs(dot(NORMAL, VIEW));
		a = smoothstep(0.1, 0.65, face_) * smoothstep(0.1, 0.45, n + 0.5 - tall * 1.35);
		a *= 1.0 - thin * 0.8 * smoothstep(0.45, 0.15, tall);
		h = 0.4 + face_ * 0.45 + n * 0.35 - tall * 0.9;
	} else if (what == 2) {
		float k = dot(at - fist, blade) > 0.0 ? dot(at - fist, blade) / dot(blade, blade) : dot(at - fist, butt) / max(dot(butt, butt), 0.0001);
		float n = texture(noise, vec2(k * 0.9 - TIME * 0.7, at.x + at.z + at.y * 0.4)).r;
		float near = smoothstep(0.1, 0.95, k);
		a = clamp(near * 1.1 + n * 0.7 - 0.45, 0.0, 1.0) * mix(0.85, 0.38, thin);
		h = 0.25 + near * 0.55 + n * 0.25;
	} else {
		vec2 p = UV * 2.0 - 1.0;
		float n = texture(noise, UV * 0.45 + vec2(COLOR.g * 7.0, COLOR.g * 3.0 + TIME * 0.6)).r;
		float age = COLOR.r;
		float round_ = 1.0 - length(p);
		a = smoothstep(0.02 + age * 0.55, 0.3 + age * 0.55, round_ * 0.75 + (n - 0.5) * 0.8) * (1.0 - age) * smoothstep(0.0, 0.15, round_);
		h = 0.95 - age * 0.75 + round_ * 0.25;
	}
	ALBEDO = fire(h);
	ALPHA = clamp(a, 0.0, 1.0) * burn;
}
