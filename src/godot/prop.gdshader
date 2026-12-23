shader_type spatial;
render_mode cull_disabled;
varying vec3 tint;
void vertex(){ tint = INSTANCE_CUSTOM.rgb; }
void fragment(){
	vec3 c = COLOR.rgb; float k = COLOR.a; ROUGHNESS = 0.7; SPECULAR = 0.35;
	if (k > 0.9) { c *= tint; ROUGHNESS = 0.18; METALLIC = 0.25; SPECULAR = 0.6; CLEARCOAT = 0.8; CLEARCOAT_ROUGHNESS = 0.05; }
	else if (k > 0.7) { ROUGHNESS = 0.05; SPECULAR = 0.85; }
	else if (k < 0.5) { EMISSION = c * 2.2; }
	ALBEDO = c; AO = 0.75; AO_LIGHT_AFFECT = 0.0;
}
