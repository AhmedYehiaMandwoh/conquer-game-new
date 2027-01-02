shader_type spatial;
// a cape won in a match: his own cape's folds and wear, dyed, with gold thread laid over it from behind (UV2, made by prize.gd)
uniform sampler2D albedo : source_color, filter_linear_mipmap_anisotropic;
uniform sampler2D normal : hint_normal, filter_linear_mipmap_anisotropic;
uniform sampler2D rmg : filter_linear_mipmap_anisotropic;
uniform sampler2D thread : filter_linear_mipmap_anisotropic, repeat_disable;
uniform vec3 dye = vec3(0.016, 0.022, 0.085);
uniform float fresh = 0.0;                // just given: the gold glows

void fragment() {
	vec3 a = texture(albedo, UV).rgb;
	vec3 q = texture(rmg, UV).rgb;
	vec3 t = texture(thread, UV2).rgb;
	float l = dot(a, vec3(0.45, 0.45, 0.1));
	float gold = smoothstep(0.25, 0.6, t.r);
	vec3 cloth = dye * (0.45 + 3.2 * l) * (1.0 + 0.45 * t.g);
	ALBEDO = mix(cloth, vec3(0.95, 0.55, 0.13) * (0.75 + 0.25 * t.r), gold);
	ROUGHNESS = mix(max(q.r, 0.72), 0.36, gold);
	METALLIC = gold * 0.45;
	vec3 n = texture(normal, UV).xyz;
	n.xy += vec2(-dFdx(t.b), dFdy(t.b)) * 1.5;
	NORMAL_MAP = n;
	EMISSION = vec3(1.0, 0.6, 0.18) * gold * fresh;
}
