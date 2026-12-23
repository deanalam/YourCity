shader_type spatial;
render_mode cull_disabled;
uniform vec3 t_shirt = vec3(1.0); uniform vec3 t_coat = vec3(1.0); uniform vec3 t_pants = vec3(1.0); uniform vec3 t_hair = vec3(1.0);
varying vec3 rp;
float h1(vec2 p){ p = fract(p * vec2(123.34, 456.21)); p += dot(p, p + 45.32); return fract(p.x * p.y); }
float ns(vec2 p){ vec2 i = floor(p), f = fract(p); f = f*f*(3.0-2.0*f); return mix(mix(h1(i), h1(i+vec2(1,0)), f.x), mix(h1(i+vec2(0,1)), h1(i+vec2(1,1)), f.x), f.y); }
float fold(vec2 u){ return ns(u * vec2(9.0, 5.0) + ns(u * 6.0) * 2.0) * 0.6 + ns(u * vec2(24.0, 15.0)) * 0.3 + ns(u * vec2(60.0, 40.0)) * 0.1; }
void fragment(){
	float sl = floor(COLOR.a * 8.0); vec3 c = COLOR.rgb; vec2 u = vec2(UV.x, 1.0 - UV.y); float near = 1.0 - smoothstep(3.0, 14.0, length(VERTEX)); float rough = 0.8, spec = 0.3; float bump = 0.0; vec2 e = vec2(0.004, 0.0);
	if (sl < 0.5) { float p = ns(u * 420.0) * 0.5 + ns(u * 170.0) * 0.5; c *= 0.93 + 0.14 * p * near; rough = 0.52 + 0.12 * p; spec = 0.42; bump = 0.05; }
	else if (sl < 1.5) { c *= t_hair * (0.7 + 0.6 * ns(vec2(u.x * 260.0, u.y * 14.0))); rough = 0.55; }
	else if (sl < 2.5) { rough = 0.06; spec = 0.8; }
	else if (sl < 5.5) {
		c *= sl < 3.5 ? t_shirt : sl < 4.5 ? t_coat : t_pants; bump = sl > 4.5 ? 0.62 : 0.5; float weave = sl > 4.5 ? 0.5 + 0.5 * sin((u.x + u.y) * 1500.0) : 0.5 + 0.25 * sin(u.x * 1400.0) + 0.25 * sin(u.y * 1400.0); float close = 1.0 - smoothstep(0.8, 3.5, length(VERTEX));
		float fd = fold(u); c *= (0.87 + 0.25 * fd) * mix(1.0, 0.86 + 0.28 * weave, close); rough = 0.88; spec = 0.2;
	} else if (sl < 6.5) { c *= 0.75 + 0.5 * ns(u * 60.0); rough = 0.42 + 0.3 * ns(u * 35.0); spec = 0.45; bump = 0.2; }
	else { rough = 0.32; spec = 0.6; }
	if (bump > 0.0) { float a = fold(u), dx = fold(u + e.xy) - a, dy = fold(u + e.yx) - a; vec3 T = normalize(dFdx(VERTEX)), B = normalize(dFdy(VERTEX)); NORMAL = normalize(NORMAL - (T * dx + B * dy) * bump * 3.2 * (0.35 + 0.65 * near)); }
	if (!FRONT_FACING) c *= 0.45;
	ALBEDO = c; ROUGHNESS = rough; SPECULAR = spec; RIM = sl < 0.5 ? 0.0 : 0.18; RIM_TINT = 0.6;
}
