extends Node3D
const UiTheme := preload("res://game/UiTheme.gd")
## Corvale en 3D, construite à partir de la carte envoyée par la passerelle.
## Toutes les formes sont générées : aucune ressource externe.

signal agent_picked(agent_id: String)

const SCALE := 12.0
const PLACES := {"marche": "Marché", "ecole": "École", "atelier": "Atelier", "dispensaire": "Dispensaire", "puits": "Puits", "conseil_municipal": "Conseil municipal"}
const PROFILE_COLORS := {
	"soignante": Color("f4f1e8"), "commercant": Color("e58b3a"), "parent": Color("4f86c6"),
	"ouvrier": Color("8a6a4b"), "vulnerable": Color("9c7bc0"), "sceptique": Color("7d8a8f"),
	"voisin": Color("5fa36f"), "enseignant": Color("d8c35a"), "eleve": Color("e07a9a"),
}
const ACTION_COLORS := {"reduire": Color("e9b761"), "isoler": Color("93c69e"), "dispensaire": Color("f4f1e8")}

var locations := {}
var graph := {}
var agents := {}
var market_parts: Array[MeshInstance3D] = []
var market_closed := false
var labels: Array[Label3D] = []
var lamps: Array[OmniLight3D] = []
var windows: Array[StandardMaterial3D] = []
var effects: Node3D
var links_mesh: MeshInstance3D
var selected := ""
var district_filter := ""
var bounds := AABB()
var sun: DirectionalLight3D
var environment: Environment
var sky: ProceduralSkyMaterial
var hour := 8.0
var materials := {}
var built := false


func _ready() -> void:
	_build_environment()


# --- Matériaux ---------------------------------------------------------------

func mat(color: Color, roughness := 0.85, emission := Color(0, 0, 0)) -> StandardMaterial3D:
	var key := "%s-%s-%s" % [color.to_html(), roughness, emission.to_html()]
	if materials.has(key):
		return materials[key]
	var m := StandardMaterial3D.new()
	m.albedo_color = color
	m.roughness = roughness
	if emission != Color(0, 0, 0):
		m.emission_enabled = true
		m.emission = emission
	materials[key] = m
	return m


func add_mesh(parent: Node3D, mesh: Mesh, material: Material, pos: Vector3, rot := Vector3.ZERO, shadow := true) -> MeshInstance3D:
	var node := MeshInstance3D.new()
	node.mesh = mesh
	node.material_override = material
	node.position = pos
	node.rotation = rot
	node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if shadow else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	parent.add_child(node)
	return node


func box(size: Vector3) -> BoxMesh:
	var m := BoxMesh.new()
	m.size = size
	return m


func cylinder(radius: float, height: float, top := -1.0, segments := 16) -> CylinderMesh:
	var m := CylinderMesh.new()
	m.bottom_radius = radius
	m.top_radius = radius if top < 0 else top
	m.height = height
	m.radial_segments = segments
	return m


func prism(size: Vector3) -> PrismMesh:
	var m := PrismMesh.new()
	m.size = size
	return m


func sphere(radius: float) -> SphereMesh:
	var m := SphereMesh.new()
	m.radius = radius
	m.height = radius * 2
	m.radial_segments = 16
	m.rings = 8
	return m


func world(point: Array) -> Vector3:
	return Vector3(float(point[0]) * SCALE, 0, -float(point[1]) * SCALE)


# --- Environnement -----------------------------------------------------------

func _build_environment() -> void:
	sky = ProceduralSkyMaterial.new()
	sky.sky_top_color = Color("3d6f8e")
	sky.sky_horizon_color = Color("b9d3d6")
	sky.ground_bottom_color = Color("1d2a24")
	sky.ground_horizon_color = Color("8fa9a0")
	var sky_resource := Sky.new()
	sky_resource.sky_material = sky
	environment = Environment.new()
	environment.background_mode = Environment.BG_SKY
	environment.sky = sky_resource
	environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	environment.ambient_light_color = Color("a9bcc0")
	environment.ambient_light_energy = 0.45
	environment.reflected_light_source = Environment.REFLECTION_SOURCE_DISABLED
	environment.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	environment.tonemap_white = 1.6
	environment.fog_enabled = true
	environment.fog_light_color = Color("b9cfd0")
	environment.fog_density = 0.0012
	var world_env := WorldEnvironment.new()
	world_env.environment = environment
	add_child(world_env)
	sun = DirectionalLight3D.new()
	sun.light_energy = 1.1
	sun.shadow_enabled = bool(Reglages.get_value("graphismes/ombres"))
	sun.directional_shadow_max_distance = 220.0
	add_child(sun)
	effects = Node3D.new()
	effects.name = "Effets"
	add_child(effects)
	links_mesh = MeshInstance3D.new()
	links_mesh.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	var line_mat := StandardMaterial3D.new()
	line_mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	line_mat.vertex_color_use_as_albedo = true
	line_mat.no_depth_test = true
	links_mesh.material_override = line_mat
	add_child(links_mesh)
	Reglages.changed.connect(_apply_settings)
	set_hour(8.0)


func _apply_settings() -> void:
	if sun:
		sun.shadow_enabled = bool(Reglages.get_value("graphismes/ombres"))
	for label in labels:
		label.visible = bool(Reglages.get_value("interface/etiquettes"))


## Heure simulée (0–24) : position du soleil, couleur du ciel, lampes et fenêtres.
func set_hour(value: float) -> void:
	hour = fposmod(value, 24.0)
	var day := clampf(sin((hour - 6.0) / 12.0 * PI), -1.0, 1.0)
	var light := clampf(day * 1.4 + 0.15, 0.0, 1.0)
	sun.rotation = Vector3(-deg_to_rad(25 + 50 * absf(day)), deg_to_rad(-30 + (hour - 12.0) * 12.0), 0)
	sun.light_energy = lerpf(0.22, 0.55, light)
	sun.light_color = Color("9fb6d8").lerp(Color("ffd9a8"), clampf(day * 4.0 + 0.4, 0.0, 1.0)).lerp(Color("fff6e8"), clampf(day * 2.0, 0.0, 1.0))
	sky.sky_top_color = Color("0b1622").lerp(Color("3d6f8e"), light)
	sky.sky_horizon_color = Color("1f2c3a").lerp(Color("b9d3d6"), light)
	if day > -0.05 and day < 0.3:
		sky.sky_horizon_color = sky.sky_horizon_color.lerp(Color("e7a774"), 0.45 * (1.0 - absf(day - 0.12) / 0.2))
	environment.ambient_light_energy = lerpf(0.4, 0.32, light)
	environment.ambient_light_color = Color("5a6f8c").lerp(Color("b4c3c4"), light)
	environment.fog_light_color = Color("1a2833").lerp(Color("b9cfd0"), light)
	var night := light < 0.35
	for lamp in lamps:
		lamp.visible = night
	for window in windows:
		window.emission_energy_multiplier = 1.6 if night else 0.0


# --- Construction de la ville --------------------------------------------------

func build(map: Dictionary) -> void:
	for child in get_children():
		if child is Node3D and child.name.begins_with("Ville"):
			child.queue_free()
	for id in agents:
		agents[id].node.queue_free()
	agents.clear()
	labels.clear()
	lamps.clear()
	windows.clear()
	market_parts.clear()
	locations = {}
	graph = {}
	for id in map.locations:
		locations[id] = world(map.locations[id])
		graph[id] = []
	for link in map.links:
		graph[link[0]].append(link[1])
		graph[link[1]].append(link[0])
	bounds = AABB(Vector3.ZERO, Vector3.ZERO)
	for id in locations:
		bounds = bounds.expand(locations[id])
	bounds = bounds.grow(14.0)
	var root := Node3D.new()
	root.name = "Ville"
	add_child(root)
	_build_ground(root)
	for link in map.links:
		_build_road(root, locations[link[0]], locations[link[1]], 2.2 if not (str(link[0]).begins_with("domicile") or str(link[1]).begins_with("domicile")) else 1.2)
	for id in locations:
		var p: Vector3 = locations[id]
		match id:
			"marche": _build_market(root, p)
			"ecole": _build_school(root, p)
			"atelier": _build_workshop(root, p)
			"dispensaire": _build_clinic(root, p)
			"puits": _build_well(root, p)
			"conseil_municipal": _build_council(root, p)
			_:
				if str(id).begins_with("carrefour"):
					_build_plaza(root, p)
				elif str(id).begins_with("domicile"):
					_build_house(root, id, p)
		if PLACES.has(id):
			_add_label(root, PLACES[id], p + Vector3(0, 9.5, 0))
	_build_trees(root)
	_apply_settings()
	set_hour(hour)
	built = true


func _build_ground(root: Node3D) -> void:
	var size := bounds.size
	var center := bounds.get_center()
	var grass := mat(Color("6f8f5a"))
	add_mesh(root, box(Vector3(size.x + 120, 1, size.z + 120)), mat(Color("5d7a4c")), Vector3(center.x, -0.55, center.z), Vector3.ZERO, false)
	var high_depth := -3.0 - bounds.position.z
	var low_depth := bounds.end.z - 3.0
	var high := add_mesh(root, box(Vector3(size.x, 0.2, high_depth)), grass, Vector3(center.x, -0.1, bounds.position.z + high_depth / 2), Vector3.ZERO, false)
	high.name = "QuartierHaut"
	var low := add_mesh(root, box(Vector3(size.x, 0.2, low_depth)), mat(Color("8d8a5b")), Vector3(center.x, -0.1, 3.0 + low_depth / 2), Vector3.ZERO, false)
	low.name = "QuartierBas"
	add_mesh(root, box(Vector3(size.x + 120, 0.3, 7.0)), mat(Color("6b6248")), Vector3(center.x, -0.2, 0), Vector3.ZERO, false)
	var water := StandardMaterial3D.new()
	water.albedo_color = Color("3f7d93")
	water.roughness = 0.15
	water.metallic = 0.2
	add_mesh(root, box(Vector3(size.x + 120, 0.1, 5.0)), water, Vector3(center.x, -0.02, 0), Vector3.ZERO, false)
	var bridge_wood := mat(Color("7a5a3c"))
	add_mesh(root, box(Vector3(4.2, 0.4, 7.5)), bridge_wood, Vector3(0, 0.05, 0))
	for side in [-1, 1]:
		add_mesh(root, box(Vector3(0.25, 0.9, 7.5)), bridge_wood, Vector3(side * 2.0, 0.6, 0))
	_add_label(root, "Quartier haut", Vector3(bounds.position.x + 14, 3, bounds.position.z + 6), 0.00034)
	_add_label(root, "Quartier bas", Vector3(bounds.position.x + 14, 3, bounds.end.z - 6), 0.00034)


func _build_road(root: Node3D, a: Vector3, b: Vector3, width: float) -> void:
	var length := a.distance_to(b)
	if length < 0.1:
		return
	var road := add_mesh(root, box(Vector3(width, 0.08, length)), mat(Color("b9b2a0"), 0.95), (a + b) / 2 + Vector3(0, 0.02, 0), Vector3.ZERO, false)
	road.look_at_from_position(road.position, b + Vector3(0, 0.02, 0), Vector3.UP)


func _build_house(root: Node3D, id: String, p: Vector3) -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = hash(id)
	var high := id.contains("haut")
	var offset := Vector3(0, 0, -2.6 if high else 2.6)
	var base_pos := p + offset
	var wall := mat(Color("e8dcc4") if rng.randf() < 0.5 else Color("d8c9a8"))
	var roof := mat([Color("a8553f"), Color("8c4a3a"), Color("5f6f7a"), Color("b0703c")][rng.randi() % 4])
	var height := rng.randf_range(1.8, 2.4)
	add_mesh(root, box(Vector3(2.3, height, 2.6)), wall, base_pos + Vector3(0, height / 2, 0))
	add_mesh(root, prism(Vector3(2.6, 1.2, 2.8)), roof, base_pos + Vector3(0, height + 0.6, 0))
	var window_mat := StandardMaterial3D.new()
	window_mat.albedo_color = Color("2d3e45")
	window_mat.emission_enabled = true
	window_mat.emission = Color("ffcf7a")
	windows.append(window_mat)
	var facing := 1.0 if high else -1.0
	add_mesh(root, box(Vector3(0.6, 0.6, 0.05)), window_mat, base_pos + Vector3(0.55, height * 0.6, facing * 1.32), Vector3.ZERO, false)
	add_mesh(root, box(Vector3(0.5, 1.0, 0.05)), mat(Color("5a3d2b")), base_pos + Vector3(-0.45, 0.5, facing * 1.32), Vector3.ZERO, false)


func _build_market(root: Node3D, p: Vector3) -> void:
	add_mesh(root, cylinder(7.5, 0.12, -1, 32), mat(Color("cbbf9f"), 0.95), p + Vector3(0, 0.06, 0), Vector3.ZERO, false)
	var awnings := [Color("c8553d"), Color("e9b761"), Color("4f86c6"), Color("5fa36f")]
	for i in range(4):
		var angle := i * TAU / 4 + PI / 4
		var spot := p + Vector3(cos(angle), 0, sin(angle)) * 4.2
		add_mesh(root, box(Vector3(2.4, 0.9, 1.4)), mat(Color("7a5a3c")), spot + Vector3(0, 0.45, 0))
		for dx in [-1.1, 1.1]:
			add_mesh(root, cylinder(0.07, 2.2), mat(Color("5a3d2b")), spot + Vector3(dx, 1.1, -0.6))
		var awning := add_mesh(root, prism(Vector3(2.8, 0.6, 1.8)), mat(awnings[i]), spot + Vector3(0, 2.4, 0))
		market_parts.append(awning)
	set_market(market_closed)


func set_market(closed: bool) -> void:
	market_closed = closed
	var colors := [Color("c8553d"), Color("e9b761"), Color("4f86c6"), Color("5fa36f")]
	for i in range(market_parts.size()):
		market_parts[i].material_override = mat(Color("6b6f70") if closed else colors[i])


func _build_school(root: Node3D, p: Vector3) -> void:
	var c := p + Vector3(0, 0, -5)
	add_mesh(root, box(Vector3(10, 4, 5)), mat(Color("e0cfa8")), c + Vector3(0, 2, 0))
	add_mesh(root, prism(Vector3(10.6, 2, 5.6)), mat(Color("8c4a3a")), c + Vector3(0, 5, 0))
	add_mesh(root, cylinder(0.08, 7), mat(Color("cfd6d6"), 0.4), c + Vector3(6, 3.5, 2.5))
	add_mesh(root, box(Vector3(1.4, 0.9, 0.05)), mat(Color("4f86c6")), c + Vector3(6.75, 6.3, 2.5))
	add_mesh(root, box(Vector3(12, 0.1, 7)), mat(Color("b49a74"), 0.95), c + Vector3(0, 0.05, 6), Vector3.ZERO, false)


func _build_workshop(root: Node3D, p: Vector3) -> void:
	var c := p + Vector3(0, 0, -5)
	add_mesh(root, box(Vector3(9, 3.6, 6)), mat(Color("9a7d62")), c + Vector3(0, 1.8, 0))
	for i in range(3):
		add_mesh(root, prism(Vector3(3, 1.4, 6.2)), mat(Color("5f6f7a")), c + Vector3(-3 + i * 3, 4.3, 0))
	add_mesh(root, cylinder(0.45, 4), mat(Color("6b4e3d")), c + Vector3(3.3, 5, -1.8))
	for i in range(3):
		add_mesh(root, box(Vector3(1.2, 1.2, 1.2)), mat(Color("8a6a4b")), c + Vector3(-5.5, 0.6 + (1.2 if i == 2 else 0), 2 - i * 0.6 if i < 2 else 1.7))


func _build_clinic(root: Node3D, p: Vector3) -> void:
	var c := p + Vector3(-3, 0, -4)
	add_mesh(root, box(Vector3(8, 4.2, 5.5)), mat(Color("f2f0ea"), 0.6), c + Vector3(0, 2.1, 0))
	add_mesh(root, box(Vector3(8.4, 0.3, 5.9)), mat(Color("9aa7aa")), c + Vector3(0, 4.35, 0))
	var red := mat(Color("c8553d"), 0.5, Color("6a1c10"))
	add_mesh(root, box(Vector3(2.2, 0.6, 0.06)), red, c + Vector3(0, 3.1, 2.8), Vector3.ZERO, false)
	add_mesh(root, box(Vector3(0.6, 2.2, 0.06)), red, c + Vector3(0, 3.1, 2.8), Vector3.ZERO, false)
	add_mesh(root, box(Vector3(2.2, 0.06, 0.6)), red, c + Vector3(0, 4.55, 0), Vector3.ZERO, false)
	add_mesh(root, box(Vector3(0.6, 0.06, 2.2)), red, c + Vector3(0, 4.55, 0), Vector3.ZERO, false)


func _build_well(root: Node3D, p: Vector3) -> void:
	add_mesh(root, cylinder(5, 0.1, -1, 24), mat(Color("b8ad93"), 0.95), p + Vector3(0, 0.05, 0), Vector3.ZERO, false)
	add_mesh(root, cylinder(1.3, 1.1, -1, 20), mat(Color("8f8a80")), p + Vector3(0, 0.55, 0))
	add_mesh(root, cylinder(1.0, 0.05, -1, 20), mat(Color("2c4a55"), 0.1), p + Vector3(0, 1.08, 0), Vector3.ZERO, false)
	for dx in [-1.3, 1.3]:
		add_mesh(root, box(Vector3(0.2, 2.6, 0.2)), mat(Color("5a3d2b")), p + Vector3(dx, 1.3, 0))
	add_mesh(root, prism(Vector3(3.2, 1.0, 2.0)), mat(Color("8c4a3a")), p + Vector3(0, 3.0, 0))


func _build_council(root: Node3D, p: Vector3) -> void:
	var c := p + Vector3(2, 0, -4.5)
	add_mesh(root, box(Vector3(9, 0.5, 6.5)), mat(Color("cfc8b8")), c + Vector3(0, 0.25, 0))
	add_mesh(root, box(Vector3(8, 4.2, 4.5)), mat(Color("e6dfcf"), 0.7), c + Vector3(0, 2.6, -0.6))
	for i in range(4):
		add_mesh(root, cylinder(0.3, 4.2), mat(Color("f4f1e8"), 0.6), c + Vector3(-3 + i * 2, 2.6, 2.2))
	add_mesh(root, prism(Vector3(8.6, 1.6, 5.8)), mat(Color("d8d0bd")), c + Vector3(0, 5.5, 0))
	add_mesh(root, cylinder(0.06, 3), mat(Color("cfd6d6"), 0.4), c + Vector3(0, 7.6, 0))
	add_mesh(root, box(Vector3(1.0, 0.7, 0.05)), mat(Color("2f6f68")), c + Vector3(0.55, 8.6, 0))


func _build_plaza(root: Node3D, p: Vector3) -> void:
	add_mesh(root, cylinder(3.2, 0.1, -1, 24), mat(Color("c8c0ac"), 0.95), p + Vector3(0, 0.05, 0), Vector3.ZERO, false)
	add_mesh(root, cylinder(0.12, 4.5), mat(Color("2c3a3f"), 0.5), p + Vector3(2.4, 2.25, 2.4))
	add_mesh(root, sphere(0.35), mat(Color("fff1c9"), 0.3, Color("ffcf7a")), p + Vector3(2.4, 4.6, 2.4), Vector3.ZERO, false)
	var lamp := OmniLight3D.new()
	lamp.light_color = Color("ffcf7a")
	lamp.light_energy = 2.5
	lamp.omni_range = 16.0
	lamp.position = p + Vector3(2.4, 4.4, 2.4)
	root.add_child(lamp)
	lamps.append(lamp)


func _build_trees(root: Node3D) -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = 2026
	var trunk := mat(Color("6b4e3d"))
	var leaves := [mat(Color("4e7a45")), mat(Color("5d8b4a")), mat(Color("3f6b45"))]
	var placed := 0
	var attempts := 0
	while placed < 70 and attempts < 900:
		attempts += 1
		var spot := Vector3(rng.randf_range(bounds.position.x - 20, bounds.end.x + 20), 0, rng.randf_range(bounds.position.z - 20, bounds.end.z + 20))
		if absf(spot.z) < 5.0:
			continue
		var clear := true
		for id in locations:
			if spot.distance_to(locations[id]) < (9.0 if PLACES.has(id) else 5.5):
				clear = false
				break
		if not clear:
			continue
		var scale := rng.randf_range(0.8, 1.5)
		add_mesh(root, cylinder(0.22 * scale, 1.6 * scale), trunk, spot + Vector3(0, 0.8 * scale, 0))
		if rng.randf() < 0.5:
			add_mesh(root, sphere(1.3 * scale), leaves[rng.randi() % 3], spot + Vector3(0, 2.3 * scale, 0))
		else:
			add_mesh(root, cylinder(1.3 * scale, 3.0 * scale, 0.0, 10), leaves[rng.randi() % 3], spot + Vector3(0, 2.8 * scale, 0))
		placed += 1


func _add_label(root: Node3D, text: String, pos: Vector3, pixel := 0.00026) -> void:
	var label := Label3D.new()
	label.text = text
	label.position = pos
	label.pixel_size = pixel
	label.font_size = 64
	label.outline_size = 14
	label.modulate = Color("f4f1e8")
	label.outline_modulate = Color("142228")
	label.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	label.fixed_size = true
	label.no_depth_test = true
	root.add_child(label)
	labels.append(label)


# --- Habitants ---------------------------------------------------------------

func _make_agent(id: String, data: Dictionary) -> Dictionary:
	var node := Node3D.new()
	node.name = "Habitant_" + id
	node.scale = Vector3.ONE * 1.3
	add_child(node)
	var body := add_mesh(node, _capsule(), mat(UiTheme.STATES.S), Vector3(0, 0.75, 0))
	var head := add_mesh(node, sphere(0.26), mat(Color("e2b99a")), Vector3(0, 1.7, 0))
	var band := add_mesh(node, cylinder(0.37, 0.18), mat(PROFILE_COLORS.get(str(data.get("profile", "")), Color("cfd6d6"))), Vector3(0, 1.15, 0), Vector3.ZERO, false)
	var ring := add_mesh(node, _torus(0.7, 0.85), mat(Color.WHITE, 0.5), Vector3(0, 0.05, 0), Vector3.ZERO, false)
	ring.visible = false
	var halo := add_mesh(node, _torus(0.95, 1.12), mat(Color("fff4c6"), 0.3, Color("fff4c6")), Vector3(0, 0.07, 0), Vector3.ZERO, false)
	halo.visible = false
	var beam_mat := StandardMaterial3D.new()
	beam_mat.albedo_color = Color(1.0, 0.96, 0.78, 0.22)
	beam_mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	beam_mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	var beam := add_mesh(node, cylinder(0.5, 14, 0.5, 12), beam_mat, Vector3(0, 7, 0), Vector3.ZERO, false)
	beam.visible = false
	var marker := add_mesh(node, prism(Vector3(0.6, 0.6, 0.6)), mat(Color("81d4db"), 0.3, Color("2f8f98")), Vector3(0, 2.25, 0), Vector3(PI, 0, 0), false)
	marker.visible = false
	var picker := StaticBody3D.new()
	picker.set_meta("agent", id)
	var shape := CollisionShape3D.new()
	var capsule := CapsuleShape3D.new()
	capsule.radius = 0.6
	capsule.height = 2.2
	shape.shape = capsule
	shape.position = Vector3(0, 1.0, 0)
	picker.add_child(shape)
	node.add_child(picker)
	var start: Vector3 = locations.get(str(data.get("location", "")), Vector3.ZERO)
	node.position = start
	return {"node": node, "body": body, "head": head, "ring": ring, "halo": halo, "beam": beam, "marker": marker, "path": [], "wander": Vector3.ZERO, "wander_time": randf() * 3.0, "target": start, "location": str(data.get("location", "")), "slot": Vector3.ZERO, "state": "S", "phase": randf() * TAU}


func _capsule() -> CapsuleMesh:
	var m := CapsuleMesh.new()
	m.radius = 0.34
	m.height = 1.5
	m.radial_segments = 12
	m.rings = 4
	return m


func _torus(inner: float, outer: float) -> TorusMesh:
	var m := TorusMesh.new()
	m.inner_radius = inner
	m.outer_radius = outer
	m.rings = 24
	m.ring_segments = 6
	return m


## Met à jour les habitants à partir d'un état complet de la simulation.
func update_agents(data: Dictionary, pulses: Array) -> void:
	if not built:
		return
	var occupancy := {}
	var ids: Array = data.keys()
	ids.sort()
	for id in ids:
		var info: Dictionary = data[id]
		if not agents.has(id):
			agents[id] = _make_agent(id, info)
		var agent: Dictionary = agents[id]
		var location := str(info.get("location", ""))
		var index: int = occupancy.get(location, 0)
		occupancy[location] = index + 1
		var radius := 1.1 + 0.55 * sqrt(float(index))
		var slot_vec := Vector3(cos(index * 2.39996) * radius, 0, sin(index * 2.39996) * radius) if index > 0 else Vector3(0.6, 0, 0.6)
		if location.begins_with("domicile"):
			slot_vec = Vector3(0.85 * (index % 3) - 0.85, 0, (1.0 if location.contains("haut") else -1.0) * (1.0 + 0.85 * floori(index / 3.0)))
		if location != agent.location:
			agent.path = _route(agent.location, location)
			agent.location = location
		agent.slot = slot_vec
		agent.target = locations.get(location, Vector3.ZERO) + slot_vec
		var state := str(info.get("state", "S"))
		if state != agent.state:
			agent.state = state
			agent.body.material_override = mat(UiTheme.STATES.get(state, Color.WHITE), 0.7, UiTheme.STATES.I * 0.35 if state == "I" else Color(0, 0, 0))
			if state == "I":
				pulse(id, "exposure")
		agent.marker.visible = str(info.get("provider", "rules")) != "rules"
		var action := str(info.get("action", "maintenir"))
		agent.ring.visible = ACTION_COLORS.has(action)
		if agent.ring.visible:
			agent.ring.material_override = mat(ACTION_COLORS[action], 0.5, ACTION_COLORS[action] * 0.3)
		var visible_here := district_filter == "" or str(info.get("district", "")) == district_filter
		agent.node.visible = visible_here
	for pulse_data in pulses:
		var kind := str(pulse_data.get("kind", ""))
		if kind in ["message", "belief", "exposure"]:
			pulse(str(pulse_data.get("agent", "")), kind)
	_draw_links(pulses)
	select(selected)


func _route(from: String, to: String) -> Array:
	if not graph.has(from) or not graph.has(to):
		return [locations.get(to, Vector3.ZERO)]
	var previous := {from: ""}
	var queue := [from]
	while not queue.is_empty():
		var current: String = queue.pop_front()
		if current == to:
			break
		for next in graph[current]:
			if not previous.has(next):
				previous[next] = current
				queue.append(next)
	var path := []
	var step := to
	while step != "" and step != from and previous.has(step):
		path.push_front(locations[step])
		step = previous[step]
	return path


func select(id: String) -> void:
	if agents.has(selected):
		agents[selected].halo.visible = false
		agents[selected].beam.visible = false
	selected = id
	if agents.has(id):
		agents[id].halo.visible = true
		agents[id].beam.visible = true


func agent_position(id: String) -> Vector3:
	return agents[id].node.global_position if agents.has(id) else Vector3.ZERO


func pulse(id: String, kind: String) -> void:
	if not agents.has(id) or effects.get_child_count() > 80:
		return
	var color: Color = {"exposure": Color("f58273"), "belief": Color("cbb3e1"), "message": Color("81d4db")}.get(kind, Color.WHITE)
	var m := StandardMaterial3D.new()
	m.albedo_color = Color(color, 0.6)
	m.emission_enabled = true
	m.emission = color
	m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	var spark := add_mesh(effects, sphere(0.35) if kind != "exposure" else _torus(0.5, 0.75), m, agents[id].node.position + Vector3(0, 2.3 if kind != "exposure" else 0.2, 0), Vector3.ZERO, false)
	var tween := spark.create_tween().set_parallel(true)
	if kind == "exposure":
		tween.tween_property(spark, "scale", Vector3(4, 1, 4), 1.2)
	else:
		tween.tween_property(spark, "position:y", spark.position.y + 2.5, 1.4)
	tween.tween_property(m, "albedo_color:a", 0.0, 1.4)
	tween.chain().tween_callback(spark.queue_free)


func _draw_links(pulses: Array) -> void:
	var mesh := ImmediateMesh.new()
	links_mesh.mesh = mesh
	if not bool(Reglages.get_value("interface/liens")):
		return
	var started := false
	for pulse_data in pulses:
		var kind := str(pulse_data.get("kind", ""))
		if kind not in ["contact", "relay"]:
			continue
		var a := str(pulse_data.get("agent", ""))
		var b := str(pulse_data.get("other", ""))
		if not agents.has(a) or not agents.has(b):
			continue
		if not started:
			mesh.surface_begin(Mesh.PRIMITIVE_LINES)
			started = true
		var color := Color("ffc089") if kind == "contact" else Color("81d4db")
		mesh.surface_set_color(color)
		mesh.surface_add_vertex(agents[a].target + Vector3(0, 1.2, 0))
		mesh.surface_set_color(color)
		mesh.surface_add_vertex(agents[b].target + Vector3(0, 1.2, 0))
	if started:
		mesh.surface_end()


func _process(delta: float) -> void:
	for id in agents:
		var agent: Dictionary = agents[id]
		var node: Node3D = agent.node
		# Entre deux déplacements du moteur, un habitant flâne autour de son lieu
		# (l'état du moteur ne change pas : c'est seulement de l'animation).
		var idle: bool = agent.path.is_empty()
		if idle:
			agent.wander_time -= delta
			if agent.wander_time <= 0.0:
				agent.wander = Vector3(randf_range(-1.6, 1.6), 0, randf_range(-1.6, 1.6))
				agent.wander_time = randf_range(1.5, 4.5)
		var goal: Vector3 = agent.path[0] if not idle else agent.target + agent.wander
		var to_goal := goal - node.position
		to_goal.y = 0
		var speed := 9.0 if not idle else 1.7
		var moving := to_goal.length() > 0.05
		if moving:
			var step := minf(to_goal.length(), speed * delta)
			node.position += to_goal.normalized() * step
			var look := node.position + to_goal.normalized()
			node.look_at(Vector3(look.x, node.position.y, look.z), Vector3.UP)
		elif not agent.path.is_empty():
			agent.path.pop_front()
		agent.phase += delta * (10.0 if moving else 2.0)
		agent.body.position.y = 0.75 + (absf(sin(agent.phase)) * 0.12 if moving else sin(agent.phase) * 0.02)
		agent.head.position.y = agent.body.position.y + 0.95
		agent.marker.position.y = agent.body.position.y + 1.75 + sin(agent.phase * 0.5) * 0.06
		agent.marker.rotation.y += delta * 1.5


func pick(camera: Camera3D, screen_point: Vector2) -> String:
	var origin := camera.project_ray_origin(screen_point)
	var direction := camera.project_ray_normal(screen_point)
	var query := PhysicsRayQueryParameters3D.create(origin, origin + direction * 600.0)
	var hit := get_world_3d().direct_space_state.intersect_ray(query)
	if hit.is_empty() or not hit.collider.has_meta("agent"):
		return ""
	return str(hit.collider.get_meta("agent"))
