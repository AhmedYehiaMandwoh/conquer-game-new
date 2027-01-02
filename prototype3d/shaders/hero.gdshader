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
uniform vec3 dye = vec3(1.0);             // what his red cloth is dyed with
uniform float dyed = 0.0;                 // 1 = wholly
uniform float worn = 0.0;                 // the metal dull and stained, as on old things
uniform vec3 living = vec3(0.0);          // the light that runs up the best metal
uniform vec3 flash = vec3(0.0);           // for a moment, when something better goes on
uniform float crown = 0.0;                // 1 on a head: the picture does not say that its crown is metal
varying float high;
void vertex() { high = VERTEX.y; }
void fragment() {
	if (plain) {
		ALBEDO = vec3(0.45, 0.28, 0.2);
		ROUGHNESS = 0.7;
	} else {
		vec3 a = texture(albedo, UV).rgb;
		vec3 q = texture(rmg, UV).rgb;
		q.g = max(q.g, crown * (1.0 - gilt) * smoothstep(0.44, 0.56, a.g / max(a.r, 0.02)) * (1.0 - smoothstep(0.56, 0.68, q.r)) * 0.8);
		float grey = dot(a, vec3(0.3, 0.6, 0.1));
		ALBEDO = mix(a, grey * metal_tint, smoothstep(0.15, 0.6, q.g) * (1.0 - gilt));
		float red = smoothstep(0.74, 0.84, (a.r - max(a.g, a.b)) / max(a.r, 0.02)) * (1.0 - smoothstep(0.15, 0.6, q.g));
		ALBEDO = mix(ALBEDO, (grey * 2.1 + 0.015) * dye, red * dyed);
		float spots = smoothstep(0.35, 0.65, fract(sin(dot(floor(UV * 90.0), vec2(12.9, 78.2))) * 43758.5) * 0.35 + texture(rmg, UV * 3.7).r * 0.65);
		ALBEDO *= 1.0 - worn * q.g * 0.45 * spots;
		ROUGHNESS = mix(q.r, max(q.r, 0.62), worn * q.g);
		METALLIC = q.g * (1.0 - worn * 0.55);
		NORMAL_MAP = texture(normal, UV).xyz;
		NORMAL_MAP_DEPTH = bump;
		EMISSION = vec3(1.0, 0.62, 0.16) * q.b * glow + ALBEDO * lift * (1.0 - q.g);
		float band = fract(high * 0.42 - TIME * 0.34);
		EMISSION += living * q.g * (0.10 + pow(1.0 - abs(band * 2.0 - 1.0), 14.0)) + flash * (0.25 + q.g);
	}
	RIM = rim;
	RIM_TINT = 0.6;
}
