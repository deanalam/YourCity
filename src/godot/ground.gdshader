shader_type spatial;
varying vec3 wp;
float h1(vec2 p){ p = fract(p * vec2(123.34, 456.21)); p += dot(p, p + 45.32); return fract(p.x * p.y); }
float ns(vec2 p){ vec2 i = floor(p), f = fract(p); f = f*f*(3.0-2.0*f); return mix(mix(h1(i), h1(i+vec2(1,0)), f.x), mix(h1(i+vec2(0,1)), h1(i+vec2(1,1)), f.x), f.y); }
float line(float x, float at, float half_w, float w){ return 1.0 - smoothstep(half_w, half_w + w, abs(x - at)); }
void vertex(){ wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; }
void fragment(){
	vec2 p = wp.xz; float dx = mod(p.x - 45.0 + 45.0, 90.0) - 45.0, dz = mod(p.y - 40.0 + 40.0, 80.0) - 40.0; float ax = abs(dx), az = abs(dz); float w = fwidth(p.x) + fwidth(p.y); w = clamp(w * 0.5, 0.01, 1.5);
	float n = ns(p * 0.13) * 0.5 + ns(p * 0.7) * 0.3 + ns(p * 9.0) * 0.2; vec3 col = vec3(0.036, 0.037, 0.041) * (0.75 + 0.7 * n); float rough = 0.55 + 0.35 * ns(p * 0.22);
	float patch_ = smoothstep(0.62, 0.64, ns(floor(p / vec2(3.1, 6.3)) * 3.7)); col *= 1.0 - 0.18 * patch_;
	float crack = smoothstep(0.025, 0.0, abs(ns(p * 0.5) - 0.5)) * smoothstep(0.4, 0.7, ns(p * 0.21 + 9.0)); col *= 1.0 - 0.5 * crack;
	bool city = abs(p.x) < 675.0 && p.y > -610.0 && p.y < 352.0; float wear = 0.45 + 0.6 * ns(p * 2.3);
	if (city) {
		float cross_ = step(az, 14.5), ave = step(ax, 13.0) * (1.0 - cross_), str = step(az, 9.0) * step(16.8, ax);
		float white = 0.0, yellow = 0.0; yellow += ave * (line(ax, 0.22, 0.07, w)); white += ave * line(ax, 5.0, 0.07, w) * step(0.5, fract(p.y / 9.0)); white += ave * line(ax, 9.1, 0.06, w) * 0.8;
		yellow += str * line(az, 0.18, 0.06, w) * 0.9;
		white += step(ax, 12.6) * step(9.9, az) * step(az, 13.0) * smoothstep(0.5 - w * 0.6, 0.5 + w * 0.6, abs(fract(dx / 1.25) - 0.5) * 2.0) * 0.95;
		white += step(az, 8.6) * step(13.7, ax) * step(ax, 16.6) * smoothstep(0.5 - w * 0.6, 0.5 + w * 0.6, abs(fract(dz / 1.25) - 0.5) * 2.0) * 0.95;
		white += step(ax, 9.0) * line(az, 14.2, 0.2, w); float k = clamp(wear, 0.0, 1.0);
		col = mix(col, vec3(0.46, 0.45, 0.42), clamp(white, 0.0, 1.0) * k); col = mix(col, vec3(0.5, 0.3, 0.03), clamp(yellow, 0.0, 1.0) * k);
		vec2 mh = vec2(dx - 3.0, mod(p.y, 40.0) - 11.0); float hole = 1.0 - smoothstep(0.42, 0.42 + w, length(mh)); col = mix(col, vec3(0.022) * (1.0 + step(0.5, fract(mh.x * 8.0))), hole);
		float tyre = smoothstep(0.5, 0.0, abs(abs(mod(ax - 1.0, 4.0) - 2.0) - 0.8)) * step(ax, 9.0); col *= 1.0 - 0.14 * tyre;
	}
	float puddle = smoothstep(0.66, 0.76, ns(p * 0.16 + 4.0)) * smoothstep(0.35, 0.7, ns(p * 0.9)); rough = mix(rough, 0.3, puddle * 0.6); col *= 1.0 - 0.35 * puddle;
	ALBEDO = col; ROUGHNESS = rough; SPECULAR = 0.32; float open_ = city ? 0.5 : 0.8; AO = open_; AO_LIGHT_AFFECT = 0.0;
}
