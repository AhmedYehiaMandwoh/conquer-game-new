shader_type spatial;
render_mode unshaded, cull_disabled, depth_draw_never, fog_disabled, shadows_disabled;
// One puff of the drop's red smoke. COLOR.a is its strength, INSTANCE_CUSTOM.y its age; the sun's side is the lighter.
uniform sampler2D noise_tex : repeat_enable, filter_linear_mipmap;
uniform sampler2D depth_tex : hint_depth_texture, filter_nearest;
uniform vec3 deep : source_color = vec3(0.16, 0.010, 0.012);
uniform vec3 lit : source_color = vec3(0.62, 0.075, 0.055);
varying float age;
varying float who;
void vertex() {
	age = INSTANCE_CUSTOM.y;
	who = fract(INSTANCE_CUSTOM.x * 0.159 + float(INSTANCE_ID) * 0.377);
	float big = length(MODEL_MATRIX[0].xyz);
	mat4 m = mat4(INV_VIEW_MATRIX[0], INV_VIEW_MATRIX[1], INV_VIEW_MATRIX[2], MODEL_MATRIX[3]);
	float a = (who - 0.5) * 6.28 + age * (who - 0.5) * 2.0;
	m = m * mat4(vec4(cos(a), -sin(a), 0, 0), vec4(sin(a), cos(a), 0, 0), vec4(0, 0, 1, 0), vec4(0, 0, 0, 1));
	MODELVIEW_MATRIX = VIEW_MATRIX * m * mat4(vec4(big, 0, 0, 0), vec4(0, big, 0, 0), vec4(0, 0, big, 0), vec4(0, 0, 0, 1));
}
void fragment() {
	vec2 p = UV * 2.0 - 1.0;
	float r = length(p);
	vec2 q = UV * 0.55 + vec2(who * 7.3, who * 3.1);
	float n = textureLod(noise_tex, q * 0.5 + vec2(0.0, age * 0.10), 3.5).r * 0.68 + textureLod(noise_tex, q * 1.1 - vec2(age * 0.12, 0.0), 3.0).r * 0.32;
	float body = smoothstep(1.0, 0.1, r + (n - 0.5) * 0.9) * smoothstep(1.0, 0.8, r);
	float a = (who - 0.5) * 6.28 + age * (who - 0.5) * 2.0;
	float up = -(p.x * sin(a) + p.y * cos(a));                 // the sky's side of the puff, however it is turned
	float light = clamp(0.45 + up * 0.5 + (n - 0.5) * 1.1, 0.0, 1.0);
	ALBEDO = mix(deep, lit, light);
	float z = texture(depth_tex, SCREEN_UV).r;
	vec4 v = INV_PROJECTION_MATRIX * vec4(SCREEN_UV * 2.0 - 1.0, z, 1.0);
	ALPHA = body * COLOR.a * clamp((VERTEX.z - v.z / v.w) * 0.8, 0.0, 1.0) * smoothstep(0.5, 3.0, -VERTEX.z);
}
