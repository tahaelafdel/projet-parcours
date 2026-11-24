extends Control
## Cartes d'intervention (rumeur, bulletin, fermeture du marché) : même commandes que
## les boutons de l'interface, présentées comme des cartes à jouer. Touches 1, 2, 3.

const UiTheme := preload("res://game/UiTheme.gd")
const PixelTheme := preload("res://pixel/PixelTheme.gd")
const Assets := preload("res://pixel/PixelAssets.gd")

const CARDS := [
	{"action": "rumeur", "title": "Rumeur du puits", "text": "Un sceptique chuchote que l'eau du puits est la cause.", "art": "carte_rumeur", "tint": Color("7a4f8c")},
	{"action": "bulletin", "title": "Bulletin du dispensaire", "text": "La soignante publie la cause établie : contacts rapprochés.", "art": "carte_bulletin", "tint": Color("3f7fb5")},
	{"action": "fermer_marche", "title": "Fermer le marché", "text": "Plus de rassemblement au marché tant qu'il reste fermé.", "art": "carte_marche", "tint": Color("b0413e")},
]
const SIZE := Vector2(158, 216)

var cards := {}
var row: HBoxContainer


func _ready() -> void:
	theme = PixelTheme.make()
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	row = HBoxContainer.new()
	row.add_theme_constant_override("separation", 16)
	row.mouse_filter = Control.MOUSE_FILTER_IGNORE
	row.size = Vector2(3.0 * SIZE.x + 32.0, SIZE.y)
	add_child(row)
	_layout()
	get_viewport().size_changed.connect(_layout)
	var index := 1
	for data in CARDS:
		var card := _make_card(data, index)
		row.add_child(card)
		cards[data.action] = card
		index += 1


## Les cartes sont posées en bas au centre de l'écran (le parent est une CanvasLayer).
func _layout() -> void:
	var view := get_viewport().get_visible_rect().size
	row.position = Vector2((view.x - row.size.x) / 2.0, view.y - SIZE.y - 86.0)


func _make_card(data: Dictionary, number: int) -> Control:
	var holder := Control.new()
	holder.custom_minimum_size = SIZE
	holder.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var panel := PanelContainer.new()
	panel.name = "Carte"
	panel.position = Vector2.ZERO
	panel.size = SIZE
	panel.add_theme_stylebox_override("panel", PixelTheme.box(Color("e8d8c0"), Color("1b1f24"), 8))
	panel.mouse_filter = Control.MOUSE_FILTER_STOP
	holder.add_child(panel)
	var column := VBoxContainer.new()
	column.add_theme_constant_override("separation", 4)
	column.mouse_filter = Control.MOUSE_FILTER_IGNORE
	panel.add_child(column)
	var top := Label.new()
	top.text = "%d · %s" % [number, data.title]
	top.add_theme_font_size_override("font_size", 14)
	top.add_theme_color_override("font_color", Color("1b1f24"))
	top.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	top.custom_minimum_size = Vector2(SIZE.x - 22.0, 36.0)
	top.mouse_filter = Control.MOUSE_FILTER_IGNORE
	column.add_child(top)
	var art_frame := PanelContainer.new()
	art_frame.add_theme_stylebox_override("panel", PixelTheme.box(data.tint, Color("1b1f24"), 2, false))
	art_frame.mouse_filter = Control.MOUSE_FILTER_IGNORE
	column.add_child(art_frame)
	var art := TextureRect.new()
	art.texture = Assets.building(data.art)
	art.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	art.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	art.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	art.custom_minimum_size = Vector2(SIZE.x - 34.0, 92.0)
	art.mouse_filter = Control.MOUSE_FILTER_IGNORE
	art_frame.add_child(art)
	var body := Label.new()
	body.text = data.text
	body.add_theme_font_size_override("font_size", 12)
	body.add_theme_color_override("font_color", Color("2e3640"))
	body.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	body.custom_minimum_size = Vector2(SIZE.x - 22.0, 54.0)
	body.mouse_filter = Control.MOUSE_FILTER_IGNORE
	column.add_child(body)
	panel.mouse_entered.connect(func(): _lift(holder, panel, true))
	panel.mouse_exited.connect(func(): _lift(holder, panel, false))
	panel.gui_input.connect(func(event: InputEvent):
		if event is InputEventMouseButton and event.pressed and event.button_index == MOUSE_BUTTON_LEFT:
			play(data.action))
	holder.set_meta("panel", panel)
	return holder


func _lift(holder: Control, panel: Control, up: bool) -> void:
	if holder.get_meta("disabled", false):
		return
	var tween := panel.create_tween()
	tween.tween_property(panel, "position:y", -18.0 if up else 0.0, 0.12)


func play(action: String) -> void:
	if not cards.has(action) or cards[action].get_meta("disabled", false):
		return
	Session.command(action)
	var panel: Control = cards[action].get_meta("panel")
	var tween := panel.create_tween()
	tween.tween_property(panel, "position:y", -64.0, 0.12)
	tween.tween_property(panel, "position:y", 0.0, 0.35)


func update_frame(frame: Dictionary) -> void:
	for action in cards:
		var disabled: bool = frame.get("finished", false) or action not in frame.get("allowed", []) or (action == "fermer_marche" and frame.get("market_closed", false))
		var holder: Control = cards[action]
		holder.set_meta("disabled", disabled)
		var panel: Control = holder.get_meta("panel")
		panel.modulate = Color(0.55, 0.55, 0.6, 0.85) if disabled else Color.WHITE
		panel.mouse_filter = Control.MOUSE_FILTER_IGNORE if disabled else Control.MOUSE_FILTER_STOP


func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventKey and event.pressed and not event.echo:
		match event.keycode:
			KEY_1:
				play("rumeur")
			KEY_2:
				play("bulletin")
			KEY_3:
				play("fermer_marche")
