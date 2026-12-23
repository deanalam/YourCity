shader_type spatial;
uniform vec3 deep = vec3(0.03, 0.055, 0.06); uniform float alpha = 1.0;
varying vec3 wp;
float h1(vec2 p){ p = fract(p * vec2(123.34, 456.21)); p += dot(p, p + 45.32); return fract(p.x * p.y); }
float ns(vec2 p){ vec2 i = floor(p), f = fract(p); f = f*f*(3.0-2.0*f); return mix(mix(h1(i), h1(i+vec2(1,0)), f.x), mix(h1(i+vec2(0,1)), h1(i+vec2(1,1)), f.x), f.y); }
float hgt(vec2 p){ return ns(p * 0.16 + TIME * 0.18) + 0.5 * ns(p * 0.5 - TIME * vec2(0.3, 0.12)) + 0.25 * ns(p * 1.7 + TIME * 0.6); }
void vertex(){ wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; }
void fragment(){ vec2 p = wp.xz; float h = hgt(p); float d = length(wp - CAMERA_POSITION_WORLD); float k = 0.5 / (1.0 + d * 0.012); vec3 n = normalize(vec3((h - hgt(p + vec2(0.3, 0.0))) * k, 1.0, (h - hgt(p + vec2(0.0, 0.3))) * k)); NORMAL = (VIEW_MATRIX * vec4(n, 0.0)).xyz; ALBEDO = deep * (0.7 + 0.4 * h); ROUGHNESS = 0.08; SPECULAR = 0.6; ALPHA = alpha; }
