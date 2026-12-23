shader_type spatial;
// Every wall in the city. UV counts windows and floors, UV2 holds the wall style and a random seed, COLOR is tint + baked shade.
varying vec3 wp; varying vec3 wn;
float h1(vec2 p){ p = fract(p * vec2(123.34, 456.21)); p += dot(p, p + 45.32); return fract(p.x * p.y); }
float ns(vec2 p){ vec2 i = floor(p), f = fract(p); f = f*f*(3.0-2.0*f); return mix(mix(h1(i), h1(i+vec2(1,0)), f.x), mix(h1(i+vec2(0,1)), h1(i+vec2(1,1)), f.x), f.y); }
float band(float x, float a, float b, float w){ return smoothstep(a-w, a+w, x) * (1.0 - smoothstep(b-w, b+w, x)); }
void vertex(){ wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; wn = normalize((MODEL_MATRIX * vec4(NORMAL, 0.0)).xyz); }
void fragment(){
	float st = floor(UV2.x * 8.0); float seed = floor((1.0 - UV2.y) * 512.0 + 0.5) / 512.0; vec3 tint = COLOR.rgb; float ao = COLOR.a; vec2 uv = vec2(UV.x, 1.0 - UV.y);
	vec3 N = normalize(wn); vec3 T = normalize(cross(vec3(0,1,0), N) + vec3(1e-5)); float side = dot(wp, T);
	vec3 col = tint; float rough = 0.85, metal = 0.0, spec = 0.4; vec3 em = vec3(0.0); float dist = length(CAMERA_POSITION_WORLD - wp);
	float grime = 0.82 + 0.3 * ns(vec2(side * 0.35 + seed * 50.0, wp.y * 0.08)) * (0.6 + 0.4 * ns(vec2(side, wp.y) * 1.7));
	if (st < 0.5) {
		if (N.y > 0.9 && wp.y < 0.6 && wp.y > 0.1) { // paving
			vec2 g = abs(fract(wp.xz / 1.5) - 0.5); float w = fwidth(wp.x + wp.z) * 0.7 + 0.004; float j = smoothstep(0.5 - 0.012 - w, 0.5, max(g.x, g.y)); float near = 1.0 - smoothstep(20.0, 60.0, dist);
			col = tint * (0.62 + 0.18 * h1(floor(wp.xz / 1.5)) * near + 0.3 * ns(wp.xz * 0.6)) * (1.0 - 0.45 * j * near); float spots = smoothstep(0.72, 0.8, ns(wp.xz * 5.0)) * near; col *= 1.0 - 0.07 * spots; rough = 0.62 + 0.25 * ns(wp.xz * 0.4);
		} else col *= 0.9 + 0.18 * ns(vec2(side, wp.y + wp.x) * 1.3);
	} else if (st > 5.5) { col *= 0.7 + 0.6 * ns(wp.xz * 0.7); rough = 0.95; }
	else {
		vec2 c = floor(uv), f = fract(uv); vec2 fw = fwidth(uv); float w = max(fw.x, fw.y); float fine = 1.0 - smoothstep(0.16, 0.6, w); vec2 aw = fw * 0.6 + 0.004;
		vec4 r = vec4(0.24, 0.76, 0.2, 0.8); if (st > 2.5 && st < 3.5) r = vec4(0.035, 0.965, 0.16, 0.98); else if (st > 3.5 && st < 4.5) r = vec4(0.06, 0.94, 0.14, 0.74); else if (st > 4.5) r = vec4(0.05, 0.95, 0.34, 0.86); else if (st > 1.5) r = vec4(0.28, 0.72, 0.16, 0.8);
		float win = band(f.x, r.x, r.y, aw.x) * band(f.y, r.z, r.w, aw.y); float outer = band(f.x, r.x - 0.05, r.y + 0.05, aw.x) * band(f.y, r.z - 0.06, r.w + 0.07, aw.y);
		vec3 wall = tint * grime; vec2 m = vec2(uv.x * 3.2, uv.y * 3.6); float close = 1.0 - smoothstep(12.0, 45.0, dist);
		if (st > 0.5 && st < 1.5) { vec2 b = m / vec2(0.22, 0.075); b.x += 0.5 * mod(floor(b.y), 2.0); vec2 bf = abs(fract(b) - 0.5); float mortar = max(smoothstep(0.42, 0.5, bf.x), smoothstep(0.36, 0.5, bf.y)); wall *= mix(1.0, (0.78 + 0.44 * h1(floor(b))) * (1.0 + 0.5 * mortar), close); }
		else if (st < 2.5) { vec2 b = m / vec2(1.6, 0.6); b.x += 0.5 * mod(floor(b.y), 2.0); vec2 bf = abs(fract(b) - 0.5); wall *= mix(1.0, (0.92 + 0.14 * h1(floor(b))) * (1.0 - 0.3 * smoothstep(0.47, 0.5, max(bf.x, bf.y * 1.02))), close); }
		wall *= 1.0 - 0.28 * smoothstep(0.2, 0.0, f.y) * step(f.x, r.y) * step(r.x, f.x) * fine; // streaks below sills
		// a fake room behind each pane
		vec3 V = normalize(wp - CAMERA_POSITION_WORLD); vec3 d = vec3(dot(V, T) / 3.2, V.y / 3.6, max(-dot(V, N), 0.02) / 5.0); vec2 p = (f - r.xz) / (r.yw - r.xz);
		vec3 inv = 1.0 / (d + vec3(1e-5)); vec3 far = vec3(d.x > 0.0 ? 1.0 - f.x : -f.x, d.y > 0.0 ? 1.0 - f.y : -f.y, 1.0) * inv; float t = min(far.x, min(far.y, far.z)); vec3 q = vec3(f, 0.0) + d * t;
		float id = h1(c + seed * 91.7), id2 = h1(c * 1.7 + 3.1 + seed * 13.0); vec3 room = mix(vec3(0.42, 0.36, 0.28), vec3(0.3, 0.34, 0.36), id2); room *= 0.45 + 0.55 * step(far.z, min(far.x, far.y)); if (far.z > t + 0.001 && far.y <= far.x) room *= d.y > 0.0 ? 1.35 : 0.4;
		if (far.z <= t + 0.001) { float sh = step(q.y, 0.3 + 0.35 * id) * step(abs(fract(q.x * 2.0 + id) - 0.5), 0.34); room = mix(room, vec3(0.08, 0.06, 0.05), sh * 0.8); }
		float lit = step(st > 3.5 && st < 4.5 ? 0.18 : 0.8, id); float blind = step(id2, 0.42) * step(1.0 - 0.75 * fract(id * 7.3), p.y); 
		vec3 inside = room * (0.1 + lit * vec3(1.35, 1.05, 0.7)); inside = mix(inside, vec3(0.55, 0.52, 0.45) * (0.22 + 0.5 * lit), blind);
		float mull = 1.0; if (st < 2.5) mull = 1.0 - band(p.y, 0.47, 0.53, aw.y * 1.4) * fine - band(p.x, 0.48, 0.52, aw.x * 1.4) * 0.8 * fine; else if (st > 3.5) mull = 1.0 - band(p.x, 0.49, 0.51, aw.x) * fine;
		mull = clamp(mull, 0.0, 1.0); vec3 frame = st > 2.5 && st < 3.5 ? tint * 0.55 : st > 3.5 && st < 4.5 ? vec3(0.03) : vec3(0.32, 0.29, 0.25) * (0.35 + 0.65 * step(0.5, fract(seed * 5.0)));
		if (st > 3.5 && st < 4.5) { float sg = band(uv.y - c.y, 0.8, 0.95, aw.y); float k = floor(c.x / 3.0); wall = mix(wall, 0.65 * mix(vec3(0.5, 0.07, 0.05), vec3(0.05, 0.16, 0.2), h1(vec2(k, seed))) , sg * 0.85); em += sg * step(0.6, h1(vec2(k, seed * 3.0))) * vec3(0.5, 0.3, 0.12) * 0.8; }
		float wm = mix(win * mull, (r.y - r.x) * (r.w - r.z) * 0.9, 1.0 - fine); vec3 avg = vec3(0.05, 0.055, 0.06) + 0.05 * lit; inside = mix(avg, inside, fine);
		col = mix(mix(wall, frame, outer * fine * (st > 2.5 && st < 3.5 ? 0.0 : 0.85)), vec3(0.02, 0.024, 0.028) + (st > 2.5 && st < 3.5 ? tint * 0.12 : vec3(0.0)), wm);
		em += inside * wm * (st > 3.5 && st < 4.5 ? 0.85 : 0.5); rough = mix(0.86, 0.05 + 0.05 * id2, wm); spec = mix(0.35, st > 2.5 && st < 3.5 ? 0.95 : 0.7, wm); metal = wm * (st > 2.5 && st < 3.5 ? 0.35 : 0.0);
		if (st > 2.5 && st < 3.5) { col = mix(col, tint * 0.6, (1.0 - wm) * 0.8); rough = mix(0.4, rough, wm); }
		vec3 wob = T * (id - 0.5) * 0.03 + vec3(0.0, (id2 - 0.5) * 0.03, 0.0); NORMAL = normalize(NORMAL + (VIEW_MATRIX * vec4(wob * wm * fine, 0.0)).xyz);
	}
	ALBEDO = col; ROUGHNESS = rough; METALLIC = metal; SPECULAR = spec; EMISSION = em; AO = pow(ao, 1.15); AO_LIGHT_AFFECT = 0.15;
}
