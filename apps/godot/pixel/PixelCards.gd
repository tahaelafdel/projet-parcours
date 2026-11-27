extends Control
## Main de cartes d'intervention. Un bouton « Interventions » (touche I) déploie les cartes
## en éventail ; jouer une carte envoie la même commande que les anciens boutons
## (rumeur, bulletin, fermeture du marché) puis replie la main. Touches 1, 2, 3.

const UiTheme := preload("res://game/UiTheme.gd")
const PixelTheme := preload("res://pixel/PixelTheme.gd")
const Assets := preload("res://pixel/PixelAssets.gd")

const CARDS := [
	{"action": "rumeur", "title": "Rumeur du puits", "text": "Un sceptique chuchote que l'eau du puits est la cause.", "art": "carte_rumeur", "tint": Color("7a4f8c")},
	{"action": "bulletin", "title": "Bulletin du dispensaire", "text": "La soignante publie la cause établie : contacts rapprochés.", "art": "carte_bulletin", "tint": Color("3f7fb5")},
	{"action": "fermer_marche", "title": "Fermer le marché", "text": "Plus de rassemblement au marché tant qu'il reste fermé.", "art": "carte_marche", "tint": Color("b0413e")},
	{"action": "distribuer_masques", "title": "Distribuer des masques", "text": "Masques gratuits au marché pendant 24 h.", "art": "carte_masques", "tint": Color("6f9a5a")},
	{"action": "campagne_depistage", "title": "Campagne de dépistage", "text": "Centre de dépistage ouvert jour et nuit pendant 24 h.", "art": "carte_depistage", "tint": Color("e0a23a")},
]
const KEYS := {KEY_1: 0, KEY_2: 1, KEY_3: 2, KEY_4: 3, KEY_5: 4}
const SIZE := Vector2(158, 216)
const HIDDEN_Y := 330.0

var cards := {}
var row: HBoxContainer
var deck: Button
var is_open := false
var busy_tween: Tween


func _ready() -> void:
	theme = PixelTheme.make()
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	row = HBoxContainer.new()
	row.add_theme_constant_override("separation", 16)
	row.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(row)
	var index := 1
	for data in CARDS:
		var card := _make_card(data, index)
		row.add_child(card)
		cards[data.action] = card
		index += 1
	deck = Button.new()
	deck.custom_minimum_size = Vector2(260, 46)
	deck.size = Vector2(260, 46)
	deck.pressed.connect(toggle)
	add_child(deck)
	_layout()
	get_viewport().size_changed.connect(_layout)
	_set_pose(false, false)


## Positions dans l'écran (le parent est une CanvasLayer, pas un conteneur).
func _layout() -> void:
	var view := get_viewport().get_visible_rect().size
	var count := _visible().size()
	row.size = Vector2(count * SIZE.x + (count - 1) * 16.0, SIZE.y)
	row.position = Vector2((view.x - row.size.x) / 2.0, view.y - SIZE.y - 86.0)
	deck.position = Vector2((view.x - deck.size.x) / 2.0, view.y - 74.0)


func _make_card(data: Dictionary, number: int) -> Control:
	var holder := Control.new()
	holder.custom_minimum_size = SIZE
	holder.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var panel := PanelContainer.new()
	panel.name = "Carte"
	panel.size = SIZE
	panel.pivot_offset = Vector2(SIZE.x / 2.0, SIZE.y)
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
	if holder.get_meta("disabled", false) or not is_open:
		return
	var tween := panel.create_tween().set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	tween.tween_property(panel, "position:y", -22.0 if up else 0.0, 0.14)


## Place les cartes ouvertes ou fermées, avec ou sans animation.
func _set_pose(open: bool, animate := true) -> void:
	is_open = open
	deck.text = "▼  Replier les cartes (I)" if open else "▲  Interventions (I)"
	if busy_tween and busy_tween.is_valid():
		busy_tween.kill()
	if animate:
		busy_tween = create_tween().set_parallel(true)
	var shown := _visible()
	var index := 0
	for action in shown:
		var panel: Control = cards[action].get_meta("panel")
		var target_y := 0.0 if open else HIDDEN_Y
		var spread := 0.0 if shown.size() < 2 else (float(index) / (shown.size() - 1) - 0.5) * 2.0
		var target_rot: float = spread * (7.0 if shown.size() <= 3 else 10.0) if open else 0.0
		var usable: bool = open and not cards[action].get_meta("disabled", false)
		panel.mouse_filter = Control.MOUSE_FILTER_STOP if usable else Control.MOUSE_FILTER_IGNORE
		if animate:
			var delay: float = index * 0.09 if open else (shown.size() - 1 - index) * 0.05
			var move := busy_tween.tween_property(panel, "position:y", target_y, 0.38 if open else 0.22)
			move.set_trans(Tween.TRANS_BACK if open else Tween.TRANS_CUBIC)
			move.set_ease(Tween.EASE_OUT if open else Tween.EASE_IN)
			move.set_delay(delay)
			var turn := busy_tween.tween_property(panel, "rotation_degrees", target_rot, 0.38)
			turn.set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT).set_delay(delay)
		else:
			panel.position.y = target_y
			panel.rotation_degrees = target_rot
		index += 1


## Cartes jouables dans ce scénario (rumeur, bulletin, marché, et en scénario
## étendu masques et dépistage), dans l'ordre d'affichage.
func _visible() -> Array:
	var shown := []
	for data in CARDS:
		if cards.has(data.action) and cards[data.action].visible:
			shown.append(data.action)
	return shown


func toggle() -> void:
	_set_pose(not is_open)


func open_hand() -> void:
	if not is_open:
		_set_pose(true)


func close_hand() -> void:
	if is_open:
		_set_pose(false)


func play(action: String) -> void:
	if not cards.has(action) or cards[action].get_meta("disabled", false):
		return
	Session.command(action)
	var panel: Control = cards[action].get_meta("panel")
	var tween := panel.create_tween()
	tween.tween_property(panel, "position:y", -90.0, 0.12)
	tween.tween_property(panel, "modulate:a", 0.0, 0.12)
	tween.tween_interval(0.25)
	tween.tween_callback(func():
		panel.modulate.a = 1.0
		close_hand())


func update_frame(frame: Dictionary) -> void:
	var allowed: Array = frame.get("allowed", [])
	var changed := false
	for action in cards:
		var wanted: bool = action in allowed or action in ["rumeur", "bulletin", "fermer_marche"]
		if cards[action].visible != wanted:
			cards[action].visible = wanted
			changed = true
	if changed:
		_layout()
		_set_pose(is_open, false)
	for action in cards:
		var disabled: bool = frame.get("finished", false) or action not in frame.get("allowed", []) or (action == "fermer_marche" and frame.get("market_closed", false))
		var holder: Control = cards[action]
		holder.set_meta("disabled", disabled)
		var panel: Control = holder.get_meta("panel")
		panel.self_modulate = Color(0.55, 0.55, 0.6, 0.9) if disabled else Color.WHITE
		panel.mouse_filter = Control.MOUSE_FILTER_STOP if (is_open and not disabled) else Control.MOUSE_FILTER_IGNORE


func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventKey and event.pressed and not event.echo:
		match event.keycode:
			KEY_I:
				toggle()
			_:
				if KEYS.has(event.keycode):
					var shown := _visible()
					if KEYS[event.keycode] < shown.size():
						play(shown[KEYS[event.keycode]])
