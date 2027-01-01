shader_type spatial;
render_mode cull_disabled;
uniform sampler2D albedo : source_color, filter_linear_mipmap_anisotropic;
uniform sampler2D rough : filter_linear_mipmap_anisotropic;
uniform sampler2D metal : filter_linear_mipmap_anisotropic;
uniform sampler2D alpha : filter_linear_mipmap_anisotropic;
uniform sampler2D nor : hint_normal, filter_linear_mipmap_anisotropic;
uniform float speed = 0.0;
void vertex() {
	float k = COLOR.r;             // only a cape carries this
	k *= k;
	float t = TIME * (2.2 + speed * 0.9);
	VERTEX.z -= k * (0.05 + speed * 0.055 + sin(t + VERTEX.x * 5.0 + VERTEX.y * 3.0) * (0.03 + speed * 0.012));
	VERTEX.y += k * speed * 0.02;
	VERTEX.x += k * sin(t * 0.7 + VERTEX.y * 4.0) * 0.03;
}
void fragment() {
	ALBEDO = texture(albedo, UV).rgb;
	ROUGHNESS = texture(rough, UV).r;
	METALLIC = texture(metal, UV).r;
	NORMAL_MAP = texture(nor, UV).xyz;
	ALPHA = texture(alpha, UV).r;
	ALPHA_SCISSOR_THRESHOLD = 0.5;
}
