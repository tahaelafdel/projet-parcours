extends Control
## Courbe S/E/I/R de la partie : une ligne par état, population en ordonnée,
## heures simulées en abscisse. `frame` reçoit curve, tick et agents.

const STATES := {"S": Color("68bdca"), "E": Color("e9b761"), "I": Color("f58273"), "R": Color("93c69e")}
var frame := {}


func _draw() -> void:
	var style := StyleBoxFlat.new()
	style.bg_color = Color("162a32")
	style.set_corner_radius_all(10)
	draw_style_box(style, Rect2(Vector2.ZERO, size))
	if frame.is_empty():
		return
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
