extends Control
## Carte interactive : calques (santé, croyances, modèles), icônes d'action,
## légende, bulle au survol d'un habitant et fiche d'un lieu cliqué.

const PixelTheme := preload("res://pixel/PixelTheme.gd")

signal layer_changed(name: String)
signal icons_toggled(visible_icons: bool)

const LAYERS := [["sante", "Santé"], ["croyances", "Croyances"], ["modeles", "Modèles"]]
const PLACE_NAMES := {"marche": "Marché", "ecole": "École", "atelier": "Atelier", "dispensaire": "Dispensaire", "puits": "Puits", "conseil_municipal": "Conseil municipal", "pharmacie": "Pharmacie", "centre_depistage": "Centre de dépistage"}

var legend_box: VBoxContainer
var tooltip: PanelContainer
var tooltip_label: Label
var place_panel: PanelContainer
var place_label: RichTextLabel
var place_id := ""
var buttons := {}


func _ready() -> void:
	theme = PixelTheme.make()
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	var panel := PanelContainer.new()
	panel.position = Vector2(16, 150)
	panel.custom_minimum_size = Vector2(210, 0)
	add_child(panel)
	var column := VBoxContainer.new()
	column.add_theme_constant_override("separation", 6)
	panel.add_child(column)
	var title := Label.new()
	title.text = "Calques"
	title.add_theme_font_size_override("font_size", 16)
	column.add_child(title)
	var group := ButtonGroup.new()
	for entry in LAYERS:
		var button := Button.new()
		button.text = entry[1]
		button.toggle_mode = true
		button.button_group = group
		button.button_pressed = entry[0] == "sante"
		button.pressed.connect(func(): layer_changed.emit(entry[0]))
		column.add_child(button)
		buttons[entry[0]] = button
	var icons := CheckButton.new()
	icons.text = "Icônes d'action"
	icons.button_pressed = true
	icons.toggled.connect(func(on: bool): icons_toggled.emit(on))
	column.add_child(icons)
	legend_box = VBoxContainer.new()
	legend_box.add_theme_constant_override("separation", 2)
	column.add_child(legend_box)
	tooltip = PanelContainer.new()
	tooltip.visible = false
	tooltip.mouse_filter = Control.MOUSE_FILTER_IGNORE
	tooltip.z_index = 10
	add_child(tooltip)
	tooltip_label = Label.new()
	tooltip_label.add_theme_font_size_override("font_size", 14)
	tooltip.add_child(tooltip_label)
	place_panel = PanelContainer.new()
	place_panel.position = Vector2(16, 560)
	place_panel.custom_minimum_size = Vector2(300, 0)
	place_panel.visible = false
	add_child(place_panel)
	var place_column := VBoxContainer.new()
	place_panel.add_child(place_column)
	place_label = RichTextLabel.new()
	place_label.bbcode_enabled = true
	place_label.fit_content = true
	place_label.custom_minimum_size = Vector2(280, 0)
	place_label.add_theme_font_size_override("normal_font_size", 14)
	place_label.add_theme_font_size_override("bold_font_size", 16)
	place_column.add_child(place_label)
	var close := Button.new()
	close.text = "Fermer"
	close.pressed.connect(func():
		place_panel.visible = false
		place_id = "")
	place_column.add_child(close)


func set_legend(rows: Array) -> void:
	for child in legend_box.get_children():
		child.queue_free()
	for row in rows:
		var line := HBoxContainer.new()
		line.add_theme_constant_override("separation", 6)
		var swatch := ColorRect.new()
		swatch.color = row[0]
		swatch.custom_minimum_size = Vector2(14, 14)
		swatch.size_flags_vertical = Control.SIZE_SHRINK_CENTER
		line.add_child(swatch)
		var label := Label.new()
		label.text = str(row[1])
		label.add_theme_font_size_override("font_size", 13)
		line.add_child(label)
		legend_box.add_child(line)


func show_tooltip(text: String, at: Vector2) -> void:
	tooltip.visible = text != ""
	if text == "":
		return
	tooltip_label.text = text
	tooltip.reset_size()
	tooltip.position = at + Vector2(18, 12)


func show_place(id: String, frame: Dictionary) -> void:
	place_id = id
	place_panel.visible = true
	refresh_place(frame)


func refresh_place(frame: Dictionary) -> void:
	if place_id == "" or frame.is_empty():
		return
	var people := []
	for agent_id in frame.agents:
		if str(frame.agents[agent_id].location) == place_id:
			people.append(str(agent_id).replace("_", " "))
	people.sort()
	var text := "[b]%s[/b]\n" % PLACE_NAMES.get(place_id, place_id)
	var extended: Dictionary = frame.get("etendu", {})
	if not extended.is_empty():
		var open: bool = place_id in extended.get("ouverts", [])
		text += ("[color=#93c69e]Ouvert[/color]" if open else "[color=#f2d098]Fermé[/color]") + "\n"
		if place_id == "pharmacie":
			text += "Masques en stock aujourd'hui : %d\n" % int(extended.get("stock_masques", 0))
		if place_id == "centre_depistage" and extended.get("campagne", false):
			text += "Campagne de dépistage en cours\n"
		if place_id == "marche" and extended.get("distribution", false):
			text += "Distribution de masques en cours\n"
	if place_id == "marche" and frame.get("market_closed", false):
		text += "[color=#f58273]Marché fermé par le conseil[/color]\n"
	text += "Présents : %d\n" % people.size()
	for name in people.slice(0, 10):
		text += "· %s\n" % name
	if people.size() > 10:
		text += "… et %d autres\n" % (people.size() - 10)
	place_label.text = text
