shader_type spatial;
render_mode cull_disabled;
// rmg: red roughness, green metal, blue where the staff may glow
uniform sampler2D albedo : source_color, filter_linear_mipmap_anisotropic;
uniform sampler2D normal : hint_normal, filter_linear_mipmap_anisotropic;
uniform sampler2D rmg : filter_linear_mipmap_anisotropic;
uniform bool plain = false;
uniform vec3 metal_tint = vec3(1.0);      // what his metal is made of
uniform float gilt = 1.0;                 // 1 = as it was made, 0 = the metal loses its gold for the tint
uniform float bump = 1.0;
uniform float rim = 0.2;
uniform float lift = 0.0;
uniform float glow = 0.0;
void fragment() {
	if (plain) {
		ALBEDO = vec3(0.45, 0.28, 0.2);
		ROUGHNESS = 0.7;
	} else {
		vec3 a = texture(albedo, UV).rgb;
		vec3 q = texture(rmg, UV).rgb;
		float grey = dot(a, vec3(0.3, 0.6, 0.1));
		ALBEDO = mix(a, grey * metal_tint, smoothstep(0.15, 0.6, q.g) * (1.0 - gilt));
		ROUGHNESS = q.r;
		METALLIC = q.g;
		NORMAL_MAP = texture(normal, UV).xyz;
		NORMAL_MAP_DEPTH = bump;
		EMISSION = vec3(1.0, 0.62, 0.16) * q.b * glow + ALBEDO * lift * (1.0 - q.g);
	}
	RIM = rim;
	RIM_TINT = 0.6;
}
