shader_type spatial;
render_mode cull_disabled;
// rmg: red roughness, green metal, blue where the staff may glow
uniform sampler2D albedo : source_color, filter_linear_mipmap_anisotropic;
uniform sampler2D normal : hint_normal, filter_linear_mipmap_anisotropic;
uniform sampler2D rmg : filter_linear_mipmap_anisotropic;
uniform bool plain = false;
uniform bool cut = false;
uniform float cloth = 0.0;
uniform float bump = 1.0;
uniform float rim = 0.2;
uniform float glow = 0.0;
void fragment() {
	if (plain) {
		ALBEDO = vec3(0.45, 0.28, 0.2);
		ROUGHNESS = 0.7;
	} else {
		vec4 a = texture(albedo, UV);
		vec3 q = texture(rmg, UV).rgb;
		ALBEDO = a.rgb;
		ROUGHNESS = q.r;
		METALLIC = q.g;
		NORMAL_MAP = texture(normal, UV).xyz;
		NORMAL_MAP_DEPTH = bump;
		if (cut) {
			ALPHA = a.a;
			ALPHA_SCISSOR_THRESHOLD = 0.45;
			BACKLIGHT = a.rgb * 0.25 * cloth;
		}
		EMISSION = vec3(1.0, 0.62, 0.16) * q.b * glow;
	}
	RIM = rim;
	RIM_TINT = 0.6;
}
