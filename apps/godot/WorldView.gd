extends Control

signal picked(agent_id: String)

const STATES := {"S": Color("68bdca"), "E": Color("e9b761"), "I": Color("f58273"), "R": Color("93c69e")}
const ACTION_VISUALS := {"maintenir": "routine", "reduire": "reduced", "isoler": "home", "dispensaire": "care"}
const PLACES := {"marche": "Marché", "ecole": "École", "atelier": "Atelier", "dispensaire": "Dispensaire", "puits": "Puits", "conseil_municipal": "Conseil"}
var frame := {}
var district := ""
var selected := ""
var chart := false
var points := {}

func _ready() -> void:
	mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND if not chart else Control.CURSOR_ARROW

func screen(point: Array) -> Vector2:
	return Vector2(size.x * (0.51 + float(point[0]) * 0.10), size.y * (0.53 - float(point[1]) * 0.068))

func _draw() -> void:
	draw_style_box(panel(Color("162a32")), Rect2(Vector2.ZERO, size))
	if frame.is_empty():
		return
	if chart:
		draw_chart()
		return
	points.clear()
	var font := ThemeDB.fallback_font
	var locations: Dictionary = frame.map.locations
	draw_line(Vector2(22, size.y * 0.53), Vector2(size.x - 22, size.y * 0.53), Color("29444d"))
	draw_string(font, Vector2(22, 27), "QUARTIER HAUT", HORIZONTAL_ALIGNMENT_LEFT, -1, 13, Color("9bb8be"))
	draw_string(font, Vector2(22, size.y * 0.53 + 24), "QUARTIER BAS", HORIZONTAL_ALIGNMENT_LEFT, -1, 13, Color("9bb8be"))
	for link in frame.map.links:
		draw_line(screen(locations[link[0]]), screen(locations[link[1]]), Color("36535d"), 1.5, true)
	for id in locations:
		var pos := screen(locations[id])
		draw_circle(pos, 8 if PLACES.has(id) else 2.5, Color("516c70"))
		if PLACES.has(id):
			var title: String = PLACES[id] + (" · fermé" if id == "marche" and frame.market_closed else "")
			draw_string(font, pos + Vector2(-24, -15), title, HORIZONTAL_ALIGNMENT_LEFT, -1, 14, Color("ecede0"))
	var occupancy := {}
	var pulse_by_agent := {}
	for pulse in frame.pulses:
		if pulse.kind not in ["contact", "relay"]:
			pulse_by_agent[pulse.agent] = pulse.kind
	for id in frame.agents:
		var agent: Dictionary = frame.agents[id]
		var index: int = occupancy.get(agent.location, 0)
		occupancy[agent.location] = index + 1
		if district != "" and agent.district != district:
			continue
		var offset := Vector2.from_angle(index * 2.39996) * sqrt(index + 1.0) * 6.0
		var pos := screen(locations[agent.location]) + offset
		points[id] = pos
		var pulse: String = pulse_by_agent.get(id, "")
		if pulse != "":
			var tint := Color("f58273") if pulse == "exposure" else (Color("cbb3e1") if pulse == "belief" else Color("81d4db"))
			draw_arc(pos, 9, 0, TAU, 18, tint, 1.5, true)
		draw_circle(pos, 4.5, STATES[agent.state])
		match ACTION_VISUALS.get(agent.action, ""):
			"reduced":
				draw_line(pos + Vector2(-5, 7), pos + Vector2(5, 7), Color("e9b761"), 2)
			"home":
				draw_rect(Rect2(pos - Vector2(7, 7), Vector2(14, 14)), Color("93c69e"), false)
			"care":
				draw_line(pos + Vector2(-6, -7), pos + Vector2(6, -7), Color("e9eee9"), 2)
	for pulse in frame.pulses:
		if pulse.kind == "contact" and points.has(pulse.agent) and points.has(pulse.other):
			draw_dashed_line(points[pulse.agent], points[pulse.other], Color("ffc089"), 1.4, 3.0)
		if pulse.kind == "relay" and points.has(pulse.agent) and points.has(pulse.other):
			draw_line(points[pulse.agent], points[pulse.other], Color("81d4db"), 2, true)
	if points.has(selected):
		draw_arc(points[selected], 10, 0, TAU, 24, Color("fff4c6"), 2, true)

func panel(color: Color) -> StyleBoxFlat:
	var style := StyleBoxFlat.new()
	style.bg_color = color
	style.set_corner_radius_all(10)
	return style

func draw_chart() -> void:
	var font := ThemeDB.fallback_font
	var area := Rect2(39, 19, size.x - 60, size.y - 48)
	var ticks: float = maxf(24, frame.tick)
	var population: float = maxf(1, frame.agents.size())
	for level in [0.0, 0.5, 1.0]:
		var y: float = area.end.y - area.size.y * level
		draw_line(Vector2(area.position.x, y), Vector2(area.end.x, y), Color("39525c"))
		draw_string(font, Vector2(8, y + 4), str(roundi(population * level)), HORIZONTAL_ALIGNMENT_LEFT, -1, 12, Color("9bb8be"))
	for state in STATES:
		var series := PackedVector2Array()
		for row in frame.curve:
			series.append(Vector2(area.position.x + area.size.x * float(row.tick) / ticks, area.end.y - area.size.y * float(row[state]) / population))
		if series.size() > 1:
			draw_polyline(series, STATES[state], 2, true)
		elif series.size() == 1:
			draw_circle(series[0], 3, STATES[state])
	draw_string(font, Vector2(area.position.x, size.y - 7), "Début", HORIZONTAL_ALIGNMENT_LEFT, -1, 12, Color("9bb8be"))
	draw_string(font, Vector2(area.end.x - 58, size.y - 7), "%d h sim." % int(ticks), HORIZONTAL_ALIGNMENT_LEFT, -1, 12, Color("9bb8be"))

func _gui_input(event: InputEvent) -> void:
	if chart or not event is InputEventMouseButton or event.button_index != MOUSE_BUTTON_LEFT or not event.pressed:
		return
	var nearest := ""
	var distance := 14.0
	for id in points:
		var gap: float = points[id].distance_to(event.position)
		if gap < distance:
			distance = gap
			nearest = id
	if nearest != "":
		picked.emit(nearest)
