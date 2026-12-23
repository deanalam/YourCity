extends Node3D
## The live city. The page around it (index.html) owns the rules and the words; this owns everything you see and walk through.
## The page calls window.cityInput(...) and window.cityCmd(json). The city answers through window.cityEvent(name, json).

const CAST := ["mayor", "planner", "banker", "builder", "driver", "parent", "retiree", "economist", "tenant", "activist"]
const SITES := [Vector3(270, 0, -12), Vector3(12, 0, 120), Vector3(-225, 0, 121), Vector3(0, 0, -58), Vector3(75, 0, 354)]
const FACE := [PI, -PI / 2, PI, PI, PI / 2]           # which way the podium faces
const PEDS := 34
const WIDE := [[Vector3(225, 46, 82), Vector3(225, 4, -45)], [Vector3(57, 10, 182), Vector3(42, 5, 70)], [Vector3(-196, 92, 236), Vector3(-225, 4, 84)], [Vector3(12, 8, -28), Vector3(0, 17, -160)], [Vector3(-40, 24, 432), Vector3(30, 7, 330)], [Vector3(170, 24, 432), Vector3(-80, 4, 350)]]

var mat := {}
var parts := {}                                     # policy pieces by name
var shown := {}
var solids := {}
var grid := {}
var player := {}
var folk: Array[Dictionary] = []                    # passers-by
var advocates: Array[Dictionary] = []
var podium: MeshInstance3D
var beam: MeshInstance3D
var cam := Camera3D.new()
var sun := DirectionalLight3D.new()
var yaw := 0.0
var pitch := -0.06
var dist := 3.4
var focus: Dictionary = {}
var move_in := Vector2.ZERO
var run := false
var locked := true
var title_view := true
var site := -1
var near_key := ""
var lanes: Array[Dictionary] = []
var fleet := {}
var clock := 0.0
var tick := 0
var commute := 38.0
var env: Environment
var flood_y := -8.0
var flood_to := -8.0
var flood_mesh: MeshInstance3D
var cbs := []
var win: Object
var slow := 0.0
var level := 0
var density := 1.0
var still := false
var rng := RandomNumberGenerator.new()

func _ready() -> void:
	rng.seed = 5
	_look(); _city(); _people(); _traffic(); _street_things()
	if OS.has_feature("web"):
		win = JavaScriptBridge.get_interface("window")
		cbs = [JavaScriptBridge.create_callback(_on_input), JavaScriptBridge.create_callback(_on_cmd)]
		win.cityInput = cbs[0]; win.cityCmd = cbs[1]
		send("ready", {})
	elif OS.get_cmdline_user_args().size() > 0: _shots()

func send(kind: String, d: Dictionary) -> void:
	if win: win.cityEvent(kind, JSON.stringify(d))

func _on_input(a: Array) -> void:
	move_in = Vector2(a[0], a[1]); run = bool(a[2]); yaw -= float(a[3]); pitch = clampf(pitch - float(a[4]), -1.1, 0.55)

func _on_cmd(a: Array) -> void:
	var c: Variant = JSON.parse_string(str(a[0]))
	if c is Dictionary: command(c)

func command(c: Dictionary) -> void:
	match c.t:
		"state":
			commute = c.commute; density = c.get("scale", density); _quality(level)
			for k: String in parts: shown[k] = (c.on as Array).has(k)
			_solids()
			if c.site != site: site = int(c.site); _site()
			_who(c.get("people", []))
			flood_to = 3.4 if c.flood else -8.0
			if c.get("snap", false): flood_y = flood_to
			_fill_lanes()
			if c.get("snap", false):
				for k: String in parts: _grow(k, 1.0)
		"lock": locked = c.v; title_view = c.get("title", false); if not locked: focus = {}
		"look":
			focus = {}
			for p in advocates: if p.id == c.id: focus = p; player.yaw = atan2(p.pos.x - player.pos.x, p.pos.z - player.pos.z); p.yaw = player.yaw + PI
		"wide": focus = {"wide": true, "i": int(c.site), "t": 0.0} if c.site >= 0 else {}
		"go":
			var s: Vector3 = SITES[int(c.site)]; var back := Vector3(sin(FACE[int(c.site)]), 0, cos(FACE[int(c.site)]))
			player.pos = s + back * -11.0 if c.get("near", true) else Vector3(c.x, 0, c.z); yaw = FACE[int(c.site)] + PI; player.yaw = FACE[int(c.site)]; pitch = -0.06
			_free_spot()
		"act": _act()
		"quality": _quality(int(c.v))

# ------------------------------------------------------------------ light and air
func _look() -> void:
	env = Environment.new(); var sky := Sky.new(); var sm := ShaderMaterial.new(); sm.shader = load("res://sky.gdshader"); sky.sky_material = sm; sky.radiance_size = Sky.RADIANCE_SIZE_256; sky.process_mode = Sky.PROCESS_MODE_QUALITY
	env.background_mode = Environment.BG_SKY; env.sky = sky; env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR; env.ambient_light_color = Color(0.7, 0.76, 0.86); env.ambient_light_energy = 1.9; env.reflected_light_source = Environment.REFLECTION_SOURCE_SKY
	env.tonemap_mode = Environment.TONE_MAPPER_FILMIC; env.tonemap_exposure = 1.05; env.tonemap_white = 4.0
	env.fog_enabled = true; env.fog_light_color = Color(0.93, 0.86, 0.77); env.fog_light_energy = 0.95; env.fog_density = 0.0016; env.fog_sky_affect = 0.0; env.fog_sun_scatter = 0.18
	env.glow_enabled = true; env.glow_intensity = 0.45; env.glow_bloom = 0.04; env.glow_hdr_threshold = 1.05
	env.adjustment_enabled = true; env.adjustment_contrast = 1.03; env.adjustment_saturation = 0.92
	var we := WorldEnvironment.new(); we.environment = env; add_child(we)
	sun.light_color = Color(1.0, 0.82, 0.6); sun.light_energy = 2.3; sun.shadow_enabled = true; sun.directional_shadow_mode = DirectionalLight3D.SHADOW_PARALLEL_4_SPLITS; sun.directional_shadow_max_distance = 320.0; sun.shadow_blur = 1.4; sun.shadow_normal_bias = 1.6; sun.light_angular_distance = 0.6
	add_child(sun); sun.look_at_from_position(Vector3(-0.62, 0.5, 0.52) * 100.0, Vector3.ZERO)
	cam.fov = 60; cam.near = 0.12; cam.far = 2600; add_child(cam); cam.current = true

func _shader(n: String) -> ShaderMaterial:
	if not mat.has(n): var m := ShaderMaterial.new(); m.shader = load("res://%s.gdshader" % n); mat[n] = m
	return mat[n]

func _plane(size: Vector2, at: Vector3, m: Material) -> MeshInstance3D:
	var p := PlaneMesh.new(); p.size = size; var i := MeshInstance3D.new(); i.mesh = p; i.position = at; i.material_override = m; i.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; add_child(i); return i

func _city() -> void:
	var root: Node = (load("res://assets/city.glb") as PackedScene).instantiate(); add_child(root)
	var pm := StandardMaterial3D.new(); var tex: Texture2D = load("res://assets/posters.jpg"); pm.albedo_texture = tex; pm.roughness = 0.45; pm.emission_enabled = true; pm.emission_texture = tex; pm.emission_energy_multiplier = 0.42; pm.emission_operator = BaseMaterial3D.EMISSION_OP_ADD
	for m: MeshInstance3D in root.find_children("*", "MeshInstance3D", true, false):
		m.material_override = pm if m.name == "posters" else _shader("city")
		var n := str(m.name)
		if n.begins_with("on_") or n.begins_with("off_"): parts[n] = m; shown[n] = n.begins_with("off_"); m.visible = shown[n]; m.set_meta("s", 1.0 if shown[n] else 0.0)
		if n.begins_with("city_"):
			var b := m.get_aabb().get_center()
			if absf(b.x) > 700 or absf(b.z) > 700: m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_plane(Vector2(3200, 2200), Vector3(0, 0, -728), _shader("ground"))
	_plane(Vector2(3200, 1200), Vector3(0, -0.4, 1250), _shader("ground"))
	_plane(Vector2(3200, 300), Vector3(0, -3.0, 516), _shader("water"))
	var fm := (_shader("water") as ShaderMaterial).duplicate() as ShaderMaterial; fm.set_shader_parameter("deep", Vector3(0.1, 0.085, 0.055)); fm.set_shader_parameter("alpha", 0.93)
	flood_mesh = _plane(Vector2(1500, 230), Vector3(0, -8, 275), fm); flood_mesh.rotation.x = 0.016
	var j: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://assets/solid.json")); solids = j; _solids()
	var cy := CylinderMesh.new(); cy.top_radius = 0.7; cy.bottom_radius = 0.7; cy.height = 60; cy.cap_top = false; cy.cap_bottom = false
	var bm := StandardMaterial3D.new(); bm.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED; bm.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA; bm.blend_mode = BaseMaterial3D.BLEND_MODE_ADD; bm.albedo_color = Color(1.0, 0.75, 0.25, 0.13); bm.cull_mode = BaseMaterial3D.CULL_DISABLED; bm.disable_fog = true
	beam = MeshInstance3D.new(); beam.mesh = cy; beam.material_override = bm; beam.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; beam.visible = false; add_child(beam)

func _solids() -> void:
	grid.clear()
	for k: String in solids:
		if k != "city" and not shown.get(k, false): continue
		for b: Array in solids[k]:
			for gx in range(floori((b[0] - 0.5) / 12.0), floori((b[2] + 0.5) / 12.0) + 1):
				for gz in range(floori((b[1] - 0.5) / 12.0), floori((b[3] + 0.5) / 12.0) + 1):
					var g := Vector2i(gx, gz)
					if not grid.has(g): grid[g] = []
					grid[g].append(b)

func _push(p: Vector3, r: float) -> Vector3:
	for _i in 2:
		for b: Array in grid.get(Vector2i(floori(p.x / 12.0), floori(p.z / 12.0)), []):
			var cx := clampf(p.x, b[0], b[2]); var cz := clampf(p.z, b[1], b[3]); var dx := p.x - cx; var dz := p.z - cz; var d2 := dx * dx + dz * dz
			if d2 >= r * r: continue
			if d2 > 1e-8: var d := sqrt(d2); p.x = cx + dx / d * r; p.z = cz + dz / d * r
			else:
				var l: float = p.x - b[0]; var q: float = b[2] - p.x; var t: float = p.z - b[1]; var s: float = b[3] - p.z; var m := minf(minf(l, q), minf(t, s))
				if m == l: p.x = b[0] - r
				elif m == q: p.x = b[2] + r
				elif m == t: p.z = b[1] - r
				else: p.z = b[3] + r
	return p

func _blocked(p: Vector3) -> bool:
	for b: Array in grid.get(Vector2i(floori(p.x / 12.0), floori(p.z / 12.0)), []):
		if p.x > b[0] - 0.25 and p.x < b[2] + 0.25 and p.z > b[1] - 0.25 and p.z < b[3] + 0.25: return true
	return false

func _height(p: Vector3) -> float:
	if p.z > 352 or p.z < -592: return 0.1
	return 0.16 if absf(fposmod(p.x + 45.0, 90.0) - 45.0) < 32.0 and absf(fposmod(p.z + 40.0, 80.0) - 40.0) < 31.0 else 0.0

func _free_spot() -> void: player.pos = _push(player.pos, 0.4); player.pos.y = _height(player.pos)

# ------------------------------------------------------------------ people
func _person(model: String, far: bool, tints: Array = []) -> Dictionary:
	var n: Node3D = (load("res://assets/%s%s.glb" % [model, "_far" if far else ""]) as PackedScene).instantiate(); add_child(n)
	var sk: Skeleton3D = n.find_children("*", "Skeleton3D", true, false)[0]; var mi: MeshInstance3D = n.find_children("*", "MeshInstance3D", true, false)[0]
	var m := (_shader("person") as ShaderMaterial).duplicate() as ShaderMaterial; mi.material_override = m
	if tints.size() == 4: m.set_shader_parameter("t_shirt", tints[0]); m.set_shader_parameter("t_coat", tints[1]); m.set_shader_parameter("t_pants", tints[2]); m.set_shader_parameter("t_hair", tints[3])
	var b := {}
	for k: String in ["pelvis", "spine_02", "neck_01", "head", "thigh_l", "thigh_r", "calf_l", "calf_r", "foot_l", "foot_r", "upperarm_l", "upperarm_r", "lowerarm_l", "lowerarm_r"]:
		var i := sk.find_bone(k); if i < 0: continue
		var par := sk.get_bone_parent(i); b[k] = [i, sk.get_bone_global_rest(par).basis.get_rotation_quaternion() if par >= 0 else Quaternion.IDENTITY, sk.get_bone_rest(i).basis.get_rotation_quaternion()]
	return {"node": n, "sk": sk, "mesh": mi, "b": b, "pos": Vector3.ZERO, "yaw": 0.0, "speed": 0.0, "ph": rng.randf() * 6.0, "talk": 0.0, "model": model, "id": "", "off": rng.randf() * 10.0}

func _turn(p: Dictionary, bone: String, q: Quaternion) -> void:
	var b: Array = p.b[bone]; var g: Quaternion = b[1]; (p.sk as Skeleton3D).set_bone_pose_rotation(b[0], g.inverse() * q * g * (b[2] as Quaternion))

func _pose(p: Dictionary, dt: float) -> void:
	var v: float = p.speed; var w := clampf(v / 1.6, 0.0, 1.0); var r := clampf((v - 2.6) / 2.6, 0.0, 1.0); var amp := lerpf(0.44, 0.86, r) * w; var stride := 4.0 * 0.86 * sin(maxf(lerpf(0.44, 0.86, r), 0.1)) * lerpf(1.0, 1.15, r)
	p.ph = fmod(p.ph + v / stride * TAU * dt, TAU); var ph: float = p.ph; var t: float = clock + p.off; var X := Vector3.RIGHT; var Y := Vector3.UP; var Z := Vector3.BACK
	for s: float in [1.0, -1.0]:
		var e := "_l" if s > 0 else "_r"; var a := ph if s > 0 else ph + PI; var th := amp * sin(a) + 0.1 * r; var kn := 0.06 + lerpf(1.0, 1.75, r) * w * pow(maxf(0.0, cos(a + 0.35)), 1.6) + 0.16 * w * maxf(0.0, sin(a)) + 0.22 * r
		_turn(p, "thigh" + e, Quaternion(X, -th) * Quaternion(Z, -0.035 * s)); _turn(p, "calf" + e, Quaternion(X, kn)); _turn(p, "foot" + e, Quaternion(X, clampf(th * 0.55 - kn * 0.25, -0.35, 0.5) * w))
		var sw := -amp * 0.85 * sin(a); var gest: float = p.talk * (0.5 + 0.5 * sin(t * 2.1 + s * 1.3)); var ax := Vector3(-0.65, -0.75 * s, 0).normalized()
		_turn(p, "upperarm" + e, Quaternion(X, -sw - 0.05 - gest * 0.28) * Quaternion(Z, -(0.66 - 0.06 * r) * s + 0.02 * sin(t * 1.3)))
		_turn(p, "lowerarm" + e, Quaternion(ax, 0.16 + 0.22 * w + 1.15 * r + gest * 1.1 + 0.12 * maxf(0.0, sw)))
	_turn(p, "spine_02", Quaternion(Y, -0.12 * sin(ph) * w) * Quaternion(X, 0.02 + 0.16 * r + 0.012 * sin(t * 1.6)))
	var nod: float = p.talk * 0.05 * sin(t * 3.7); _turn(p, "neck_01", Quaternion(Y, 0.08 * sin(ph) * w + (0.12 * sin(t * 0.5) if v < 0.1 else 0.0)) * Quaternion(X, -0.08 * r + nod))
	var n: Node3D = p.node; var pp: Vector3 = p.pos; n.position = pp + Vector3(0, -(1.0 - cos(amp)) * 0.42 + absf(cos(ph)) * 0.03 * w + 0.05 * r * absf(sin(ph)), 0); n.rotation.y = p.yaw

func _people() -> void:
	player = _person("mayor", false); player.pos = Vector3(61, 0, 62); player.yaw = PI
	for i in PEDS:
		var tn := func() -> Vector3: var h := Color.from_hsv(rng.randf(), rng.randf() * 0.5, rng.randf_range(0.45, 1.25)); return Vector3(h.r, h.g, h.b)
		var hr := rng.randf_range(0.6, 1.5); var p := _person(CAST[1 + i % 9], true, [tn.call(), tn.call(), Vector3.ONE * rng.randf_range(0.5, 1.4), Vector3(hr, hr, hr)])
		var s := rng.randf_range(0.95, 1.05); (p.node as Node3D).scale = Vector3(s, s, s); p.v = rng.randf_range(1.05, 1.6); p.dir = 1.0 if rng.randf() < 0.5 else -1.0; p.id = "folk%d" % i; p.inset = rng.randf_range(0.9, 3.4); folk.append(p); _drop(p, true)

func _drop(p: Dictionary, anywhere := false) -> void:
	## Put a passer-by on a pavement near the player, out of sight if they were already placed.
	var pp: Vector3 = player.pos
	for _t in 14:
		var c := roundi(pp.x / 90.0) + rng.randi_range(-1, 1); var r := roundi(pp.z / 80.0) + rng.randi_range(-1, 1); if r > 4 or r < -7: continue
		p.c = Vector2(c * 90.0, r * 80.0); p.s = rng.randf() * 240.0; var q := _loop(p, p.s); var d := Vector2(q.x - pp.x, q.z - pp.z).length(); p.pos = q
		if d < 95.0 and (anywhere or d > 30.0 and not cam.is_position_in_frustum(q)): return

func _loop(p: Dictionary, s: float) -> Vector3:
	var hx: float = 32.0 - p.inset; var hz: float = 31.0 - p.inset; var L := 4.0 * (hx + hz); s = fposmod(s, L); var c: Vector2 = p.c
	if s < 2 * hx: return Vector3(c.x - hx + s, 0.16, c.y + hz)
	s -= 2 * hx
	if s < 2 * hz: return Vector3(c.x + hx, 0.16, c.y + hz - s)
	s -= 2 * hz
	if s < 2 * hx: return Vector3(c.x + hx - s, 0.16, c.y - hz)
	return Vector3(c.x - hx, 0.16, c.y - hz + s - 2 * hx)

func _walkers(dt: float) -> void:
	var pp: Vector3 = player.pos
	for i in folk.size():
		var p := folk[i]; var here: Vector3 = p.pos; var d := here.distance_to(pp); var stop: bool = d < 1.7 or focus == p; var goal: float = 0.0 if stop else p.v
		p.speed = move_toward(p.speed, goal, dt * 5.0); p.s += p.speed * p.dir * dt; var q := _loop(p, p.s)
		if p.speed > 0.05: var a := _loop(p, p.s + p.dir * 0.8) - q; p.yaw = lerp_angle(p.yaw, atan2(a.x, a.z), minf(1.0, dt * 7.0))
		elif d < 3.0: p.yaw = lerp_angle(p.yaw, atan2(pp.x - q.x, pp.z - q.z), minf(1.0, dt * 5.0))
		p.pos = q; p.talk = move_toward(p.talk, 1.0 if focus == p else 0.0, dt * 3.0)
		if d > 125.0: _drop(p)
		var skip := 1 if d < 25.0 else 2 if d < 60.0 else 4
		if (tick + i) % skip == 0: _pose(p, dt * skip)

func _site() -> void:
	if podium == null:
		podium = MeshInstance3D.new(); podium.mesh = _prop("podium"); podium.material_override = _shader("prop"); add_child(podium)
	podium.visible = site >= 0; beam.visible = site >= 0
	if site >= 0: podium.position = SITES[site] + Vector3(0, _height(SITES[site]), 0); podium.rotation.y = FACE[site] + PI; beam.position = SITES[site] + Vector3(0, 30, 0)

func _who(list: Array) -> void:
	var ids := []; for q: Dictionary in list: ids.append(q.id)
	var have := []; for p in advocates: have.append(p.id)
	if ids == have: return
	for p in advocates: (p.node as Node3D).queue_free()
	advocates.clear()
	for i in list.size():
		var q: Dictionary = list[i]; var p := _person(q.model, false); p.id = q.id; p.label = q.name; var f: float = FACE[site] + PI; var a := (i - (list.size() - 1) / 2.0) * 0.62
		var o := Vector3(sin(f + a), 0, cos(f + a)) * 4.4; p.pos = SITES[site] + o; p.pos.y = _height(p.pos); p.yaw = f + a * 0.4; p.home = p.yaw; advocates.append(p); _pose(p, 0.0)

# ------------------------------------------------------------------ traffic
var _props := {}
func _prop(n: String) -> Mesh:
	if _props.is_empty():
		var r: Node = (load("res://assets/props.glb") as PackedScene).instantiate()
		for m: MeshInstance3D in r.find_children("*", "MeshInstance3D", true, false): _props[str(m.name)] = m.mesh
		r.queue_free()
	return _props[n]

func _multi(mesh: String, n: int, custom := true, shadow := true) -> MultiMesh:
	var mm := MultiMesh.new(); mm.transform_format = MultiMesh.TRANSFORM_3D; mm.use_colors = true; mm.use_custom_data = custom; mm.mesh = _prop(mesh); mm.instance_count = n; mm.visible_instance_count = 0
	for i in n: mm.set_instance_color(i, Color.WHITE)
	mm.custom_aabb = AABB(Vector3(-700, -5, -700), Vector3(1400, 30, 1400)); var i := MultiMeshInstance3D.new(); i.multimesh = mm; i.material_override = _shader("prop"); add_child(i)
	if not shadow: i.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	return mm

const PAINTS := [Color(0.015, 0.016, 0.02), Color(0.5, 0.51, 0.53), Color(0.72, 0.72, 0.7), Color(0.22, 0.02, 0.02), Color(0.03, 0.06, 0.16), Color(0.11, 0.12, 0.13), Color(0.03, 0.08, 0.06), Color(0.3, 0.27, 0.21)]
const LEN := {"sedan": 4.7, "taxi": 4.7, "suv": 4.8, "truck": 7.3, "bus": 12.0}

func _traffic() -> void:
	for k: String in LEN: fleet[k] = _multi(k, 150)
	var cross_z := [280, 200, 40, -40, -200, -360]; var cross_x := [45, 225, -135, -315]
	for ax: float in [45.0, 225.0, -135.0]:
		for l: float in ([3.0, 7.0] if ax == 45.0 else [3.0]):
			lanes.append({"v": true, "at": ax + l, "dir": -1.0, "a": -590.0, "b": 340.0 if ax != 45.0 else 630.0, "cross": cross_z, "cars": [], "main": ax == 45.0, "in": l < 5})
			lanes.append({"v": true, "at": ax - l, "dir": 1.0, "a": -590.0, "b": 340.0 if ax != 45.0 else 630.0, "cross": cross_z, "cars": [], "main": ax == 45.0, "in": l < 5})
	for az: float in [40.0, -40.0, -200.0]:
		lanes.append({"v": false, "at": az + 3.2, "dir": 1.0, "a": -500.0, "b": 500.0, "cross": cross_x, "cars": [], "main": false, "in": false}); lanes.append({"v": false, "at": az - 3.2, "dir": -1.0, "a": -500.0, "b": 500.0, "cross": cross_x, "cars": [], "main": false, "in": false})
	_fill_lanes()

func _fill_lanes() -> void:
	var gap := clampf(lerpf(46.0, 15.0, (commute - 30.0) / 13.0), 13.0, 60.0); var bus: bool = shown.get("on_bus", false)
	for l in lanes:
		var span: float = l.b - l.a; var cars: Array = l.cars; var n := int(span / (gap if l.main else gap * 1.9))
		while cars.size() > n: cars.remove_at(rng.randi() % cars.size())
		while cars.size() < n:
			var r := rng.randf(); var k := "taxi" if r < 0.27 else "sedan" if r < 0.63 else "suv" if r < 0.89 else "truck" if r < 0.97 else "bus"; cars.append({"k": k, "s": rng.randf() * span, "v": 6.0, "c": Color(0.86, 0.5, 0.02) if k == "taxi" else PAINTS[rng.randi() % PAINTS.size()]})
		if l.main and l.dir < 0 and not l.in: for i in cars.size(): if bus and i % 3 != 0: cars[i].gone = true
		if bus and l.main and l.dir < 0 and not l.in: cars.assign(cars.filter(func(q: Dictionary) -> bool: return not q.get("gone", false))); for q: Dictionary in cars: q.k = "bus"
		cars.sort_custom(func(x: Dictionary, y: Dictionary) -> bool: return x.s > y.s)
		var minimum := 9.0
		for i in range(1, cars.size()): if cars[i - 1].s - cars[i].s < minimum: cars[i].s = cars[i - 1].s - minimum

func _drive(dt: float) -> void:
	var count := {}; for k: String in fleet: count[k] = 0
	var cyc := fmod(clock, 30.0); var go_v := cyc < 15.0; var go_h := cyc > 18.0 and cyc < 27.0; var pp: Vector3 = player.pos
	for l in lanes:
		var cars: Array = l.cars; var span: float = l.b - l.a; var n := cars.size(); var pl := -1e9
		if absf((pp.x if l.v else pp.z) - l.at) < 1.9: pl = ((pp.z if l.v else pp.x) - l.a) if l.dir > 0 else (l.b - (pp.z if l.v else pp.x))
		for i in n:
			var c: Dictionary = cars[i]; var L: float = LEN[c.k]; var free := 200.0
			var ld: Dictionary = cars[i - 1] if i > 0 else cars[n - 1]; if n > 1: free = (ld.s - c.s) + (span if i == 0 else 0.0) - (L + LEN[ld.k]) * 0.5 - 1.9
			if pl > c.s: free = minf(free, pl - c.s - L * 0.5 - 2.2)
			if not (go_v if l.v else go_h):
				var w: float = l.a + c.s if l.dir > 0 else l.b - c.s
				for x: float in l.cross:
					var stop: float = (x - w) * l.dir - (15.2 if l.v else 18.4) - L * 0.5
					if stop > -0.6 and stop < 60.0: free = minf(free, stop)
			var want := clampf(free * 0.75, 0.0, 11.5 if l.main else 9.5); c.v = move_toward(c.v, want, dt * (3.2 if want > c.v else 9.0)); c.s += c.v * dt
		while n > 1 and cars[0].s > span: var f: Dictionary = cars.pop_front(); f.s -= span; cars.append(f)
		var rot := Basis(Vector3.UP, (0.0 if l.dir > 0 else PI) if l.v else (PI / 2 if l.dir > 0 else -PI / 2))
		for c: Dictionary in cars:
			var w2: float = l.a + c.s if l.dir > 0 else l.b - c.s; var at := Vector3(l.at, 0, w2) if l.v else Vector3(w2, 0, l.at); if at.z > 372: at.y = 0.1
			if at.distance_squared_to(pp) > 160000.0: continue
			var mm: MultiMesh = fleet[c.k]; var ix: int = count[c.k]; if ix >= mm.instance_count: continue
			mm.set_instance_transform(ix, Transform3D(rot, at)); mm.set_instance_custom_data(ix, c.c); count[c.k] = ix + 1
	for k: String in fleet: (fleet[k] as MultiMesh).visible_instance_count = count[k]

func _street_things() -> void:
	var put := {"lamp": [], "globe": [], "signal": [], "hydrant": [], "mailbox": [], "bench": [], "tree": [], "tree2": [], "sedan": [], "suv": [], "taxi": []}
	for c in range(-4, 5):
		for r in range(-6, 5):
			var x := c * 90.0; var z := r * 80.0
			for s: float in [-1.0, 1.0]:
				for i in 3: put.lamp.append(Transform3D(Basis(Vector3.UP, 0.0 if s > 0 else PI), Vector3(x + s * 31.2, 0.16, z - 21 + i * 21)))
				for i in 4:
					if rng.randf() < 0.62: put["tree" if rng.randf() < 0.6 else "tree2"].append(Transform3D(Basis(Vector3.UP, rng.randf() * TAU).scaled(Vector3.ONE * rng.randf_range(0.75, 1.1)), Vector3(x + s * 30.6, 0.16, z - 25 + i * 14.5 + rng.randf() * 3)))
				put.signal.append(Transform3D(Basis(Vector3.UP, 0.0 if s < 0 else PI), Vector3(x + s * 31.4 * -1.0, 0.16, z + s * 30.4)))
				if rng.randf() < 0.6: put.hydrant.append(Transform3D(Basis.IDENTITY, Vector3(x + s * 31.0, 0.16, z + 8 * s)))
				if rng.randf() < 0.4: put.mailbox.append(Transform3D(Basis(Vector3.UP, s * PI / 2), Vector3(x + s * 30.8, 0.16, z - 15 * s)))
				if rng.randf() < 0.5: put.bench.append(Transform3D(Basis(Vector3.UP, s * PI / 2), Vector3(x + s * 29.9, 0.16, z + 17 * s)))
				if c in [0, 1] or rng.randf() < 0.5: # parked cars
					for i in 7:
						if rng.randf() < 0.72: put[["sedan", "suv", "taxi"][rng.randi_range(0, 1)]].append(Transform3D(Basis(Vector3.UP, PI if s < 0 else 0.0), Vector3(x + s * 34.0, 0, z - 19.5 + i * 6.4)))
	for a: Vector2 in [Vector2(33, 168), Vector2(57, 168), Vector2(33, 88), Vector2(57, 72)]: put.globe.append(Transform3D(Basis.IDENTITY, Vector3(a.x + 2 * signf(45 - a.x) * -1, 0.16, a.y)))
	for i in 26: put.tree.append(Transform3D(Basis(Vector3.UP, rng.randf() * TAU).scaled(Vector3.ONE * rng.randf_range(0.9, 1.35)), Vector3(-90 + rng.randf_range(-27, 27), 0.4, rng.randf_range(-27, 2))))
	for q: Vector2 in [Vector2(-17, -95), Vector2(17, -95), Vector2(-17, -65), Vector2(17, -65), Vector2(-22, -90), Vector2(22, -70)]: put.tree.append(Transform3D(Basis(Vector3.UP, q.x), Vector3(q.x, 0.7, q.y)))
	for k: String in put:
		var mm := _multi(k, (put[k] as Array).size(), true, k != "globe"); mm.visible_instance_count = -1
		for i in (put[k] as Array).size(): mm.set_instance_transform(i, put[k][i]); mm.set_instance_custom_data(i, PAINTS[rng.randi() % PAINTS.size()] if k != "taxi" else Color(0.86, 0.5, 0.02))

# ------------------------------------------------------------------ every frame
func _grow(k: String, dt: float) -> void:
	var m: MeshInstance3D = parts[k]; var s: float = m.get_meta("s"); var to := 1.0 if shown[k] else 0.0
	if s == to: return
	s = move_toward(s, to, dt * (0.42 if to > 0 else 0.8)); m.set_meta("s", s); m.visible = s > 0.002; m.scale.y = maxf(0.002, 1.0 - pow(1.0 - s, 3.0))

func _process(dt: float) -> void:
	dt = minf(dt, 0.066); clock += dt; tick += 1
	for k: String in parts: _grow(k, dt)
	env.fog_density = move_toward(env.fog_density, 0.0006 if focus.has("wide") else 0.0016, 0.0002)
	flood_y = move_toward(flood_y, flood_to, dt * 1.6); flood_mesh.position.y = flood_y; flood_mesh.visible = flood_y > -5
	var mv := Vector2.ZERO if locked else move_in; var want := minf(mv.length(), 1.0) * (6.2 if run else 2.1); player.speed = move_toward(player.speed, want, dt * (9.0 if want > player.speed else 14.0))
	if mv.length() > 0.08:
		var dir := Vector3(mv.x, 0, mv.y).rotated(Vector3.UP, yaw); player.yaw = lerp_angle(player.yaw, atan2(dir.x, dir.z), minf(1.0, dt * 10.0))
	if player.speed > 0.02:
		var p: Vector3 = player.pos + Vector3(sin(player.yaw), 0, cos(player.yaw)) * player.speed * dt; p = _push(p, 0.38)
		for q in advocates: var d: Vector3 = p - q.pos; d.y = 0; if d.length() < 0.7: p = q.pos + d.normalized() * 0.7
		if site >= 0: var d2: Vector3 = p - SITES[site]; d2.y = 0; if d2.length() < 0.95: p = SITES[site] + d2.normalized() * 0.95
		if p.z > 369.5 and absf(p.x - 45.0) > 10.5:
			if player.pos.z <= 369.5: p.z = 369.5
			else: p.x = clampf(p.x, 34.5, 55.5)
		p.x = clampf(p.x, -560, 560); p.z = clampf(p.z, -540, 625); p.y = lerpf(player.pos.y, _height(p), minf(1.0, dt * 12.0)); player.pos = p
	_pose(player, dt); _walkers(dt); _drive(dt)
	for p in advocates:
		var d: float = (p.pos as Vector3).distance_to(player.pos); p.talk = move_toward(p.talk, 1.0 if focus == p else 0.0, dt * 3.0)
		if focus != p: p.yaw = lerp_angle(p.yaw, atan2(player.pos.x - p.pos.x, player.pos.z - p.pos.z) if d < 9.0 else p.home, minf(1.0, dt * 3.0))
		if d < 40.0 or tick % 4 == 0: _pose(p, dt)
	_camera(dt)
	beam.visible = site >= 0 and (SITES[site] as Vector3).distance_to(player.pos) > 9.0 and not title_view and focus.is_empty()
	if tick % 6 == 0: _notice()
	slow = lerpf(slow, 1.0 if dt > 0.03 else 0.0, dt * 0.4)
	if slow > 0.7 and level < 3 and clock > 8.0: _quality(level + 1); slow = 0.0

func _quality(v: int) -> void:
	level = v; var vp := get_viewport(); vp.scaling_3d_scale = [1.0, 0.8, 0.65, 0.5][v] * density; vp.msaa_3d = Viewport.MSAA_2X if v == 0 else Viewport.MSAA_DISABLED; sun.directional_shadow_max_distance = [320.0, 200.0, 120.0, 90.0][v]; sun.directional_shadow_mode = DirectionalLight3D.SHADOW_PARALLEL_2_SPLITS if v > 1 else DirectionalLight3D.SHADOW_PARALLEL_4_SPLITS

func _camera(dt: float) -> void:
	var to: Vector3; var at: Vector3; var k := 1.0 - exp(-dt * 14.0)
	if title_view: at = Vector3(52.5, 7.5, 236) + Vector3(sin(clock * 0.12) * 1.5, sin(clock * 0.17) * 0.4, 0); to = at + Vector3(-0.09 + sin(clock * 0.1) * 0.03, 0.06, -1); k = 1.0
	elif focus.has("wide"):
		focus.t += dt; at = WIDE[focus.i][0]; to = WIDE[focus.i][1]; at = to + (at - to).rotated(Vector3.UP, sin(focus.t * 0.07) * 0.12); var vs := get_viewport().get_visible_rect().size; var span := at.distance_to(to)
		if vs.x > vs.y * 1.2 and vs.x > 760: to += (to - at).cross(Vector3.UP).normalized() * span * 0.24
		else: to.y -= span * 0.3
		k = 1.0 - exp(-dt * 1.7)
	elif focus.has("sk"):
		var sk: Skeleton3D = focus.sk; var f: Vector3 = focus.pos + Vector3(0, sk.get_bone_global_rest(sk.find_bone("head")).origin.y - 0.02, 0); var d := (player.pos - focus.pos as Vector3); d.y = 0; d = d.normalized(); at = f + d * 1.55 + d.cross(Vector3.UP) * 0.62 + Vector3(0, 0.08, 0); to = f + d.cross(Vector3.UP) * -0.08; k = 1.0 - exp(-dt * 6.0)
	else:
		var b := Basis(Vector3.UP, yaw) * Basis(Vector3.RIGHT, pitch); var h: Vector3 = player.pos + Vector3(0, 1.58, 0) + b.x * 0.42; var dd := dist + (0.7 if run and player.speed > 3 else 0.0); var n := 0.35
		while n < dd and not _blocked(h + b.z * n): n += 0.18
		at = h + b.z * maxf(0.5, n - 0.2); at.y = maxf(at.y, 0.35); to = at - b.z; k = 1.0 - exp(-dt * 22.0)
	if cam.position.distance_to(at) > 120.0 or still: k = 1.0
	cam.position = cam.position.lerp(at, k); var now := cam.quaternion; cam.look_at(to if k == 1.0 or not focus.has("wide") else to); cam.quaternion = now.slerp(cam.quaternion, k)
	(player.node as Node3D).visible = not title_view and not focus.has("sk")

func _notice() -> void:
	var best := 2.7; var key := ""; var info := {}
	if not locked:
		for p in advocates: var d: float = (p.pos as Vector3).distance_to(player.pos); if d < best: best = d; key = p.id; info = {"kind": "advocate", "id": p.id}
		if site >= 0 and (SITES[site] as Vector3).distance_to(player.pos) < 2.0: key = "podium"; info = {"kind": "podium"}; best = 0.0
		if key == "": for p in folk: var d: float = (p.pos as Vector3).distance_to(player.pos); if d < best: best = d; key = p.id; info = {"kind": "folk", "id": p.id, "model": p.model}
	if key != near_key: near_key = key; send("near", info)
	send("pos", {"x": snappedf(player.pos.x, 0.1), "z": snappedf(player.pos.z, 0.1), "yaw": snappedf(yaw, 0.01), "d": roundf((SITES[site] as Vector3).distance_to(player.pos)) if site >= 0 else -1, "a": snappedf(atan2(SITES[site].x - player.pos.x, SITES[site].z - player.pos.z), 0.01) if site >= 0 else 0, "fps": Engine.get_frames_per_second(), "q": level})

func _act() -> void:
	if near_key.begins_with("folk"): for p in folk: if p.id == near_key: focus = p; player.yaw = atan2(p.pos.x - player.pos.x, p.pos.z - player.pos.z)

func _shots() -> void: # developer stills: godot -- title walk ...
	still = true
	await get_tree().create_timer(0.5).timeout
	var views := [["title", -1, {}], ["walk", 1, {"t": "go", "site": 1, "near": false, "x": 60, "z": 214}], ["site", 1, {"t": "go", "site": 1}], ["talk", 1, {"t": "look", "id": "a"}], ["station", 0, {"t": "wide", "site": 0}], ["stad", 2, {"t": "wide", "site": 2}], ["hall", 3, {"t": "go", "site": 3}], ["flood", 4, {"t": "wide", "site": 4}], ["ring", 1, {"t": "wide", "site": 5}], ["river", 4, {"t": "go", "site": 4}]]
	for v: Array in views:
		if not OS.get_cmdline_user_args().has(v[0]): continue
		command({"t": "state", "commute": 40, "on": ["off_zone", "off_build", "off_stad", "off_move", "off_road"] if v[0] != "stad" else ["on_zone", "on_stad", "on_build", "off_move", "off_road"], "site": v[1], "flood": v[0] == "flood", "snap": true, "people": [{"id": "a", "model": "planner", "name": "A"}, {"id": "b", "model": "builder", "name": "B"}, {"id": "c", "model": "driver", "name": "C"}, {"id": "d", "model": "retiree", "name": "D"}] if v[1] >= 0 else []})
		command({"t": "lock", "v": v[0] == "title", "title": v[0] == "title"})
		if not v[2].is_empty(): command(v[2])
		if v[0] == "walk": yaw = 0.0; move_in = Vector2(0, -1)
		else: move_in = Vector2.ZERO
		for i in 9: await get_tree().process_frame
		await RenderingServer.frame_post_draw
		get_viewport().get_texture().get_image().save_jpg("/tmp/shot_%s.jpg" % v[0], 0.9); print("shot ", v[0])
	get_tree().quit()
