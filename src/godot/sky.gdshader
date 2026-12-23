shader_type sky;
float h1(vec2 p){ p = fract(p * vec2(123.34, 456.21)); p += dot(p, p + 45.32); return fract(p.x * p.y); }
float ns(vec2 p){ vec2 i = floor(p), f = fract(p); f = f*f*(3.0-2.0*f); return mix(mix(h1(i), h1(i+vec2(1,0)), f.x), mix(h1(i+vec2(0,1)), h1(i+vec2(1,1)), f.x), f.y); }
void sky(){
	float y = max(EYEDIR.y, 0.0); vec3 c = mix(vec3(1.0, 0.86, 0.68), vec3(0.72, 0.78, 0.84), smoothstep(0.0, 0.3, y)); c = mix(c, vec3(0.3, 0.46, 0.68), smoothstep(0.2, 0.95, y));
	vec2 q = EYEDIR.xz / (y + 0.16) * 1.4; float n = ns(q) * 0.5 + ns(q * 2.3) * 0.27 + ns(q * 5.1) * 0.15 + ns(q * 11.0) * 0.08; c = mix(c, vec3(1.0, 0.92, 0.82), smoothstep(0.48, 0.75, n) * smoothstep(0.02, 0.3, y) * 0.65);
	if (LIGHT0_ENABLED) { float s = max(dot(EYEDIR, LIGHT0_DIRECTION), 0.0); c += vec3(1.0, 0.72, 0.42) * (pow(s, 8.0) * 0.35 + pow(s, 90.0) * 0.8); }
	if (EYEDIR.y < 0.0) c = mix(c, vec3(0.2, 0.19, 0.18), smoothstep(0.0, -0.15, EYEDIR.y)); COLOR = c;
}
