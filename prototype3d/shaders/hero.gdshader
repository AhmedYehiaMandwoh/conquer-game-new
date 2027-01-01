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
	float fur = (cut && UV.x > 0.626 && UV.x < 0.749) ? 1.0 : 0.0;      // hair and tail: the sun must not bleach them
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
			BACKLIGHT = a.rgb * 0.25 * cloth * (1.0 - fur);
			ALBEDO *= mix(vec3(1.0), vec3(0.84, 0.78, 0.71), fur);
			SPECULAR = mix(0.5, 0.15, fur);
		}
		EMISSION = vec3(1.0, 0.62, 0.16) * q.b * glow + ALBEDO * 0.14 * fur;      // a shadow on the fur stays brown, never black
	}
	RIM = rim * (1.0 - 0.8 * fur);
	RIM_TINT = 0.6;
}
