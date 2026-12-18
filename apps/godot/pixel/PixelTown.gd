extends Node2D
## Ville de Corvale en pixel art (vue de dessus 3/4). Elle affiche seulement l'état
## reçu de la passerelle : le moteur Python reste la seule source de vérité.

const UiTheme := preload("res://game/UiTheme.gd")
const Assets := preload("res://pixel/PixelAssets.gd")
const PixelTheme := preload("res://pixel/PixelTheme.gd")

const SCALE := 118.0
const PLACES := {"marche": "Marché", "ecole": "École", "atelier": "Atelier", "dispensaire": "Dispensaire", "puits": "Puits", "conseil_municipal": "Conseil municipal", "pharmacie": "Pharmacie", "centre_depistage": "Centre de dépistage"}
const BUILDING := {"marche": "marche", "ecole": "ecole", "atelier": "atelier", "dispensaire": "dispensaire", "puits": "puits", "conseil_municipal": "conseil", "pharmacie": "pharmacie", "centre_depistage": "centre_depistage"}
## Calques de la carte : couleur du halo sous chaque habitant.
const BELIEF_COLORS := {"contact_rapproche": Color("93c69e"), "puits": Color("a77bc4"), "maladie_inventee": Color("f58273"), "inconnue": Color("a4adb0")}
const BELIEF_NAMES := {"contact_rapproche": "Contacts rapprochés (vrai)", "puits": "Le puits (rumeur)", "maladie_inventee": "Maladie inventée", "inconnue": "Ne sait pas"}
const MODEL_COLORS := [Color("e0a23a"), Color("3f7fb5"), Color("b0413e"), Color("9bc16c")]
const ACTION_COLORS := {"reduire": Color("e9b761"), "isoler": Color("93c69e"), "dispensaire": Color("f4f1e8")}
const FRAME_RATE := 8.0

var locations := {}
var graph := {}
var agents := {}
var selected := ""
var district_filter := ""
var bounds := Rect2()
var market_closed := false
var hour := 8.0
var built := false

var ground: Node2D
var props: Node2D
var effects: Node2D
var links: Node2D
var tint: CanvasModulate
var market_sprite: Sprite2D
var link_pairs: Array = []
## « sante », « croyances » ou « modeles » ; icônes d'action affichées ou non.
var layer := "sante"
var show_icons := true
var place_rects := {}
var model_order: Array = []


## Dessin d'un habitant : ombre colorée par l'état de santé, anneau d'action, repère.
class Visual extends Node2D:
	var state_color := Color("68bdca")
	var action_color := Color(0, 0, 0, 0)
	var is_selected := false
	var model_marker := false
	var phase := 0.0

	func _process(delta: float) -> void:
		phase += delta * 4.0
		queue_redraw()

	func _draw() -> void:
		_ellipse(Vector2.ZERO, 19.0, 8.0, Color(0, 0, 0, 0.28), true)
		_ellipse(Vector2.ZERO, 17.0, 7.0, Color(state_color, 0.85), false)
		if action_color.a > 0.0:
			_ellipse(Vector2.ZERO, 24.0, 10.0, action_color, false)
		if is_selected:
			_ellipse(Vector2.ZERO, 30.0, 12.0, Color("fff4c6"), false)
			var bob := sin(phase) * 3.0
			draw_colored_polygon(PackedVector2Array([Vector2(-7, -78 + bob), Vector2(7, -78 + bob), Vector2(0, -66 + bob)]), Color("fff4c6"))
		if model_marker:
			draw_colored_polygon(PackedVector2Array([Vector2(0, -74), Vector2(5, -69), Vector2(0, -64), Vector2(-5, -69)]), Color("81d4db"))

	func _ellipse(center: Vector2, rx: float, ry: float, color: Color, filled: bool) -> void:
		var points := PackedVector2Array()
		for i in 28:
			var angle := TAU * i / 28.0
			points.append(center + Vector2(cos(angle) * rx, sin(angle) * ry))
		if filled:
			draw_colored_polygon(points, color)
		else:
			points.append(points[0])
			draw_polyline(points, color, 2.0)


## Effet ponctuel (exposition, croyance, message) : un cercle qui s'élargit et s'efface.
class Pulse extends Node2D:
	var color := Color.WHITE
	var radius := 10.0

	func _draw() -> void:
		draw_arc(Vector2.ZERO, radius, 0.0, TAU, 28, color, 3.0)


class Ground extends Node2D:
	var rect := Rect2()
	var roads: Array = []

	func _draw() -> void:
		var info: Dictionary = Assets.ground()
		if info.is_empty():
			draw_rect(rect, Color("476b4a"))
			for road in roads:
				draw_line(road[0], road[1], Color("a07f58"), road[2])
			return
		var texture: Texture2D = info.image
		var grass: Rect2 = info.herbe
		var dirt: Rect2 = info.terre
		var size := 32.0
		var x := floorf(rect.position.x / size) * size
		while x < rect.end.x:
			var y := floorf(rect.position.y / size) * size
			while y < rect.end.y:
				draw_texture_rect_region(texture, Rect2(x, y, size, size), grass)
				y += size
			x += size
		for road in roads:
			var a: Vector2 = road[0]
			var b: Vector2 = road[1]
			var width: float = road[2]
			var length := a.distance_to(b)
			var steps := int(length / 14.0) + 1
			for i in steps + 1:
				var p := a.lerp(b, float(i) / steps)
				var half := width / 2.0
				var dx := -half
				while dx < half:
					var dy := -half
					while dy < half:
						draw_texture_rect_region(texture, Rect2(roundf((p.x + dx) / 16.0) * 16.0, roundf((p.y + dy) / 16.0) * 16.0, 16, 16), Rect2(dirt.position + Vector2(8, 8), Vector2(16, 16)))
						dy += 16.0
					dx += 16.0


func _ready() -> void:
	texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	y_sort_enabled = true
	tint = CanvasModulate.new()
	add_child(tint)
	ground = Ground.new()
	ground.z_index = -100
	add_child(ground)
	links = Node2D.new()
	links.z_index = 90
	links.draw.connect(_on_links_draw)
	add_child(links)
	props = Node2D.new()
	props.y_sort_enabled = true
	add_child(props)
	effects = Node2D.new()
	effects.z_index = 100
	add_child(effects)


func world(point: Array) -> Vector2:
	return Vector2(float(point[0]) * SCALE, -float(point[1]) * SCALE)


func build(map: Dictionary) -> void:
	for child in props.get_children():
		child.queue_free()
	for id in agents:
		agents[id].node.queue_free()
	agents.clear()
	locations = {}
	graph = {}
	market_sprite = null
	place_rects = {}
	for id in map.locations:
		locations[id] = world(map.locations[id])
		graph[id] = []
	for link in map.links:
		graph[link[0]].append(link[1])
		graph[link[1]].append(link[0])
	# Les domiciles sont rangés en grille de part et d'autre de la route centrale
	# (les coordonnées du moteur les superposent).
	var counters := {"haut": 0, "bas": 0}
	var ids: Array = locations.keys()
	ids.sort()
	for id in ids:
		if not str(id).begins_with("domicile"):
			continue
		var side := "haut" if str(id).contains("haut") else "bas"
		var index: int = counters[side]
		counters[side] += 1
		var columns := [-205.0, -135.0, 135.0, 205.0]
		var hub: Vector2 = locations["carrefour_" + side]
		var row := index / 4
		# Quartier haut : rangées sous son carrefour ; quartier bas : au-dessus du sien.
		var offset := 100.0 + row * 86.0
		locations[id] = Vector2(columns[index % 4], hub.y + (offset if side == "haut" else -offset))
	bounds = Rect2()
	var first := true
	for id in locations:
		var p: Vector2 = locations[id]
		bounds = Rect2(p, Vector2.ZERO) if first else bounds.expand(p)
		first = false
	bounds = bounds.grow(260.0)
	var roads := []
	for link in map.links:
		var small: bool = str(link[0]).begins_with("domicile") or str(link[1]).begins_with("domicile")
		roads.append([locations[link[0]], locations[link[1]], 22.0 if small else 40.0])
	(ground as Ground).rect = bounds.grow(1300.0)
	(ground as Ground).roads = roads
	ground.queue_redraw()
	for id in ids:
		var p: Vector2 = locations[id]
		if BUILDING.has(id):
			var sprite := _prop(Assets.building(BUILDING[id]), p + Vector2(0, 26 if id != "puits" else 10), 1.0)
			if id == "marche":
				market_sprite = sprite
			if sprite.texture:
				var size := sprite.texture.get_size()
				place_rects[id] = Rect2(sprite.position + sprite.offset, size)
			_label(PLACES[id], p + Vector2(0, 38))
		elif str(id).begins_with("domicile"):
			_prop(Assets.building("maison"), p + Vector2(0, 28), 0.72)
	_trees()
	set_hour(hour)
	built = true


func _prop(texture: Texture2D, base: Vector2, scale_factor: float) -> Sprite2D:
	var sprite := Sprite2D.new()
	if texture == null:
		return sprite
	sprite.texture = texture
	sprite.centered = false
	sprite.offset = Vector2(-texture.get_width() / 2.0, -texture.get_height() * 0.93)
	sprite.scale = Vector2.ONE * scale_factor
	sprite.position = base
	props.add_child(sprite)
	return sprite


func _label(text: String, at: Vector2) -> void:
	var label := Label.new()
	label.text = text
	label.add_theme_font_size_override("font_size", 24)
	var font := PixelTheme.font()
	if font != null:
		label.add_theme_font_override("font", font)
	label.add_theme_color_override("font_color", Color("f4f1e8"))
	label.add_theme_color_override("font_outline_color", Color("1b1f24"))
	label.add_theme_constant_override("outline_size", 5)
	label.position = at + Vector2(-110, 0)
	label.size = Vector2(220, 30)
	label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	label.z_index = 60
	label.visible = bool(Reglages.get_value("interface/etiquettes"))
	label.add_to_group("pixel_labels")
	add_child(label)


func _trees() -> void:
	var tree := Assets.building("arbre")
	if tree == null:
		return
	var rng := RandomNumberGenerator.new()
	rng.seed = 4207
	var placed := 0
	var attempts := 0
	while placed < 46 and attempts < 600:
		attempts += 1
		var p := Vector2(rng.randf_range(bounds.position.x, bounds.end.x), rng.randf_range(bounds.position.y, bounds.end.y))
		var free := true
		for id in locations:
			if p.distance_to(locations[id]) < (150.0 if not str(id).begins_with("domicile") else 80.0):
				free = false
				break
		if free:
			for link in graph:
				for other in graph[link]:
					if _near_segment(p, locations[link], locations[other], 60.0):
						free = false
						break
				if not free:
					break
		if free:
			_prop(tree, p, rng.randf_range(0.85, 1.15))
			placed += 1


func _near_segment(p: Vector2, a: Vector2, b: Vector2, margin: float) -> bool:
	var closest := Geometry2D.get_closest_point_to_segment(p, a, b)
	return p.distance_to(closest) < margin


func set_market(closed: bool) -> void:
	market_closed = closed
	if market_sprite:
		market_sprite.modulate = Color(0.55, 0.55, 0.62) if closed else Color.WHITE


## Heure simulée (0–24) : teinte de la scène.
func set_hour(value: float) -> void:
	hour = fposmod(value, 24.0)
	var night := Color(0.38, 0.44, 0.68)
	var dawn := Color(0.95, 0.80, 0.70)
	var day := Color(1, 1, 1)
	var dusk := Color(0.95, 0.72, 0.58)
	var color := day
	if hour < 5.0 or hour >= 21.0:
		color = night
	elif hour < 8.0:
		color = night.lerp(dawn, (hour - 5.0) / 3.0) if hour < 6.5 else dawn.lerp(day, (hour - 6.5) / 1.5)
	elif hour < 17.0:
		color = day
	elif hour < 19.0:
		color = day.lerp(dusk, (hour - 17.0) / 2.0)
	else:
		color = dusk.lerp(night, (hour - 19.0) / 2.0)
	if tint:
		tint.color = color


func _make_agent(id: String, data: Dictionary) -> Dictionary:
	var profile := str(data.get("profile", "voisin"))
	var node := Node2D.new()
	node.name = "Habitant_" + id
	var visual := Visual.new()
	node.add_child(visual)
	var sprite := Sprite2D.new()
	sprite.centered = false
	sprite.offset = Vector2(-32, -60)
	sprite.scale = Vector2.ONE * 0.9
	node.add_child(sprite)
	var badge := Sprite2D.new()
	badge.position = Vector2(0, -92)
	badge.visible = false
	node.add_child(badge)
	var start: Vector2 = locations.get(str(data.get("location", "")), Vector2.ZERO)
	node.position = start
	props.add_child(node)
	var agent := {"node": node, "sprite": sprite, "badge": badge, "masked": false, "action": "maintenir", "info": data, "visual": visual, "profile": profile, "direction": "south", "path": [], "wander": Vector2.ZERO, "wander_time": randf() * 3.0, "target": start, "location": str(data.get("location", "")), "state": "S", "clock": randf() * 2.0}
	_show(agent, false)
	return agent


func _show(agent: Dictionary, moving: bool) -> void:
	var direction: String = agent.direction
	var state := "Masque" if agent.masked else "Idle"
	var frames := Assets.walk(agent.profile, direction, state) if moving else []
	var texture: Texture2D = null
	if not frames.is_empty():
		texture = frames[int(agent.clock * FRAME_RATE) % frames.size()]
	else:
		texture = Assets.rotation(agent.profile, direction, state)
	if texture != null:
		agent.sprite.texture = texture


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
		var slot := Vector2.ZERO
		if location.begins_with("domicile"):
			slot = Vector2(18.0 * ((index % 3) - 1), 22.0)
		else:
			var radius := 30.0 + 17.0 * sqrt(float(index))
			slot = Vector2(cos(index * 2.39996) * radius * 1.2, 52.0 + sin(index * 2.39996) * radius * 0.55)
		if location != agent.location:
			agent.path = _route(agent.location, location)
			agent.location = location
		agent.target = locations.get(location, Vector2.ZERO) + slot
		var state := str(info.get("state", "S"))
		if state != agent.state:
			agent.state = state
			if state == "I":
				pulse(id, "exposure")
		agent.info = info
		agent.visual.state_color = _halo_color(info)
		agent.masked = bool(info.get("etendu", {}).get("masque", false))
		var engine_action := str(info.get("action", "maintenir"))
		agent.action = engine_action
		var badge_texture := Assets.icon(engine_action)
		agent.badge.texture = badge_texture
		agent.badge.visible = show_icons and badge_texture != null and engine_action != "maintenir"
		agent.visual.model_marker = str(info.get("provider", "rules")) != "rules"
		var action := str(info.get("action", "maintenir"))
		agent.visual.action_color = ACTION_COLORS.get(action, Color(0, 0, 0, 0))
		agent.node.visible = district_filter == "" or str(info.get("district", "")) == district_filter
	for pulse_data in pulses:
		var kind := str(pulse_data.get("kind", ""))
		if kind in ["message", "belief", "exposure"]:
			pulse(str(pulse_data.get("agent", "")), kind)
	_draw_links(pulses)
	select(selected)


func _halo_color(info: Dictionary) -> Color:
	match layer:
		"croyances":
			return BELIEF_COLORS.get(str(info.get("beliefs", {}).get("cause_presumee", "inconnue")), Color("a4adb0"))
		"modeles":
			var provider := str(info.get("provider", "rules"))
			if provider == "rules":
				return Color("6e7a82")
			if not model_order.has(provider):
				model_order.append(provider)
			return MODEL_COLORS[model_order.find(provider) % MODEL_COLORS.size()]
	return UiTheme.STATES.get(str(info.get("state", "S")), Color.WHITE)


## Légende du calque courant : [[couleur, libellé], …].
func legend() -> Array:
	match layer:
		"croyances":
			var rows := []
			for key in BELIEF_COLORS:
				rows.append([BELIEF_COLORS[key], BELIEF_NAMES[key]])
			return rows
		"modeles":
			var rows := [[Color("6e7a82"), "Règles du moteur"]]
			for provider in model_order:
				rows.append([MODEL_COLORS[model_order.find(provider) % MODEL_COLORS.size()], provider])
			return rows
	return [[UiTheme.STATES.S, "Susceptible"], [UiTheme.STATES.E, "Exposé"], [UiTheme.STATES.I, "Infectieux"], [UiTheme.STATES.R, "Rétabli"]]


func set_layer(name: String) -> void:
	layer = name
	for id in agents:
		agents[id].visual.state_color = _halo_color(agents[id].info)


func set_icons(visible_icons: bool) -> void:
	show_icons = visible_icons
	for id in agents:
		var agent: Dictionary = agents[id]
		agent.badge.visible = show_icons and agent.badge.texture != null and agent.action != "maintenir"


## Lieu public sous un point de l'écran (bâtiment cliqué), ou "".
func pick_place(screen_point: Vector2) -> String:
	var world_point := get_viewport().get_canvas_transform().affine_inverse() * screen_point
	for id in place_rects:
		if (place_rects[id] as Rect2).has_point(world_point):
			return id
	return ""


func _route(from: String, to: String) -> Array:
	if not graph.has(from) or not graph.has(to):
		return [locations.get(to, Vector2.ZERO)]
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
		path.push_front(locations[step] + Vector2(0, 48))
		step = previous[step]
	return path


func select(id: String) -> void:
	if agents.has(selected):
		agents[selected].visual.is_selected = false
	selected = id
	if agents.has(id):
		agents[id].visual.is_selected = true


func agent_position(id: String) -> Vector2:
	return agents[id].node.global_position if agents.has(id) else Vector2.ZERO


## Habitant le plus proche d'un point de l'écran (rayon de 34 px dans le monde).
func pick(screen_point: Vector2) -> String:
	var world_point := get_viewport().get_canvas_transform().affine_inverse() * screen_point
	var best := ""
	var best_distance := 34.0
	for id in agents:
		var node: Node2D = agents[id].node
		if not node.visible:
			continue
		var distance := (node.global_position + Vector2(0, -26)).distance_to(world_point)
		if distance < best_distance:
			best_distance = distance
			best = id
	return best


func pulse(id: String, kind: String) -> void:
	if not agents.has(id) or effects.get_child_count() > 80:
		return
	var color: Color = {"exposure": Color("f58273"), "belief": Color("cbb3e1"), "message": Color("81d4db")}.get(kind, Color.WHITE)
	var fx := Pulse.new()
	fx.color = color
	fx.position = agents[id].node.position + Vector2(0, -34 if kind != "exposure" else -4)
	effects.add_child(fx)
	var tween := fx.create_tween().set_parallel(true)
	tween.tween_property(fx, "scale", Vector2(3.2, 3.2) if kind == "exposure" else Vector2(1.8, 1.8), 1.2)
	tween.tween_property(fx, "modulate:a", 0.0, 1.2)
	if kind != "exposure":
		tween.tween_property(fx, "position:y", fx.position.y - 26.0, 1.2)
	tween.chain().tween_callback(fx.queue_free)


func _draw_links(pulses: Array) -> void:
	link_pairs = []
	if bool(Reglages.get_value("interface/liens")):
		for pulse_data in pulses:
			var kind := str(pulse_data.get("kind", ""))
			if kind not in ["contact", "relay"]:
				continue
			var a := str(pulse_data.get("agent", ""))
			var b := str(pulse_data.get("other", ""))
			if agents.has(a) and agents.has(b):
				link_pairs.append([a, b, Color("ffc089") if kind == "contact" else Color("81d4db")])
	links.queue_redraw()


func _process(delta: float) -> void:
	for id in agents:
		var agent: Dictionary = agents[id]
		var node: Node2D = agent.node
		agent.clock += delta
		var idle: bool = agent.path.is_empty()
		if idle:
			agent.wander_time -= delta
			if agent.wander_time <= 0.0:
				agent.wander = Vector2(randf_range(-26.0, 26.0), randf_range(-8.0, 8.0))
				agent.wander_time = randf_range(1.5, 4.5)
		var goal: Vector2 = agent.path[0] if not idle else agent.target + agent.wander
		var to_goal: Vector2 = goal - node.position
		var speed := 190.0 if not idle else 26.0
		var moving := to_goal.length() > 1.5
		if moving:
			node.position += to_goal.normalized() * minf(to_goal.length(), speed * delta)
			if absf(to_goal.x) > absf(to_goal.y) * 1.2:
				agent.direction = "east" if to_goal.x > 0 else "west"
			else:
				agent.direction = "south" if to_goal.y > 0 else "north"
		elif not agent.path.is_empty():
			agent.path.pop_front()
		_show(agent, moving)
	links.queue_redraw()


func _on_links_draw() -> void:
	for pair in link_pairs:
		if agents.has(pair[0]) and agents.has(pair[1]):
			links.draw_line(agents[pair[0]].node.position + Vector2(0, -30), agents[pair[1]].node.position + Vector2(0, -30), pair[2], 2.0)
