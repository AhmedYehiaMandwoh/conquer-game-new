shader_type canvas_item;
// Opens a soft round window in anything tall where someone stands behind it. The rest stays
// solid, so trunk, shade and ground keep belonging together. One material serves every piece.
uniform vec4 holes[4]; // x, y: centre in the world; z: strength 0..1; w: ground line of that person
varying vec2 at;
varying flat float line;
void vertex() {
	at = (MODEL_MATRIX * vec4(VERTEX, 0.0, 1.0)).xy;
	line = MODEL_MATRIX[3].y;
}
void fragment() {
	float open = 0.0;
	for (int i = 0; i < 4; i++) {
		vec2 d = (at - holes[i].xy) / 150.0;
		d.y *= 0.72;
		open = max(open, step(holes[i].w, line) * holes[i].z * (1.0 - smoothstep(0.55, 1.0, length(d))));
	}
	COLOR.a *= 1.0 - 0.86 * open;
}
