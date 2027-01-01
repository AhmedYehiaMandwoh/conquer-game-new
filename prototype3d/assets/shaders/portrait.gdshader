shader_type canvas_item;
// Shows part of a sheet inside a circle.
uniform vec4 region = vec4(0.0, 0.0, 1.0, 1.0);
uniform vec4 cell = vec4(0.0, 0.0, 1.0, 1.0);
void fragment() {
	vec2 uv = region.xy + UV * region.zw;
	vec4 c = texture(TEXTURE, uv);
	if (any(lessThan(uv, cell.xy)) || any(greaterThan(uv, cell.xy + cell.zw))) c.a = 0.0;
	float r = length(UV - 0.5) * 2.0;
	vec3 back = mix(vec3(0.30, 0.22, 0.17), vec3(0.09, 0.06, 0.07), r);
	COLOR = vec4(mix(back, c.rgb, c.a), 1.0 - smoothstep(0.96, 1.0, r));
}
