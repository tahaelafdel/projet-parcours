extends PanelContainer
const UiTheme := preload("res://game/UiTheme.gd")
## Écran des paramètres, partagé par le menu principal et le menu pause.

signal closed

var controls := {}
var status: Label


func _ready() -> void:
	custom_minimum_size = Vector2(720, 560)
	var column := VBoxContainer.new()
	column.add_theme_constant_override("separation", 14)
	add_child(column)
	column.add_child(UiTheme.label("Paramètres", 30))
	var tabs := TabContainer.new()
	tabs.size_flags_vertical = Control.SIZE_EXPAND_FILL
	column.add_child(tabs)
	var graphics := _tab(tabs, "Graphismes")
	_check(graphics, "graphismes/plein_ecran", "Plein écran")
	_check(graphics, "graphismes/vsync", "Synchronisation verticale")
	_options(graphics, "graphismes/anticrenelage", "Anticrénelage", [["Désactivé", 0], ["2×", 2], ["4×", 4], ["8×", 8]])
	_check(graphics, "graphismes/ombres", "Ombres du soleil")
	_slider(graphics, "graphismes/echelle_rendu", "Échelle de rendu 3D", 0.5, 1.0, 0.05, "%d %%", 100.0)
	_options(graphics, "graphismes/fps_max", "Images par seconde", [["Illimité", 0], ["30", 30], ["60", 60], ["120", 120]])
	var interface := _tab(tabs, "Interface")
	_slider(interface, "interface/echelle", "Échelle de l’interface", 0.75, 1.5, 0.05, "%d %%", 100.0)
	_check(interface, "interface/etiquettes", "Étiquettes des lieux")
	_check(interface, "interface/liens", "Liens de contact et de relais")
	_check(interface, "interface/aide", "Aide des touches en partie")
	var camera := _tab(tabs, "Caméra")
	_slider(camera, "camera/sensibilite", "Sensibilité", 0.3, 2.5, 0.1, "%.1f×", 1.0)
	_check(camera, "camera/zoom_inverse", "Inverser le sens du zoom")
	_check(camera, "camera/cinematique", "Caméra cinématique au lancement")
	var simulation := _tab(tabs, "Simulation")
	_text(simulation, "simulation/python", "Interpréteur Python", Reglages.python_path())
	_text(simulation, "simulation/projet", "Dossier du projet", Reglages.project_root())
	_spin(simulation, "simulation/port", "Port de la passerelle", 1024, 65000)
	_text(simulation, "simulation/archive", "Archive de secours", Reglages.default_archive())
	_text(simulation, "openjev/dossier", "Dossier OpenJEV (openjev-src, openjev-venv, openjev-checkpoint-local)", Reglages.openjev_folder())
	_text(simulation, "modeles/llamacpp", "Serveur llama.cpp CUDA (llama-server)", Reglages.llamacpp_runner())
	_text(simulation, "modeles/dossier", "Dossier des modèles GGUF", Reglages.models_folder())
	_text(simulation, "modeles/embeddings", "Modèle d’embeddings (BGE-M3)", Reglages.embeddings_model())
	simulation.add_child(UiTheme.label("Champs vides : valeurs détectées automatiquement.", 15, UiTheme.MUTED))
	status = UiTheme.label("", 15, UiTheme.WARM)
	column.add_child(status)
	var actions := HBoxContainer.new()
	actions.alignment = BoxContainer.ALIGNMENT_END
	actions.add_theme_constant_override("separation", 10)
	column.add_child(actions)
	UiTheme.button(actions, "Valeurs par défaut", _defaults)
	UiTheme.button(actions, "Appliquer", _apply)
	UiTheme.button(actions, "Retour", func(): closed.emit())
	refresh()


func _tab(tabs: TabContainer, title: String) -> VBoxContainer:
	var scroll := ScrollContainer.new()
	scroll.name = title
	scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	tabs.add_child(scroll)
	var box := VBoxContainer.new()
	box.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	box.add_theme_constant_override("separation", 12)
	scroll.add_child(box)
	return box


func _row(parent: Control, caption: String) -> HBoxContainer:
	var row := HBoxContainer.new()
	row.add_theme_constant_override("separation", 12)
	var label := UiTheme.label(caption)
	label.custom_minimum_size.x = 260
	row.add_child(label)
	parent.add_child(row)
	return row


func _check(parent: Control, key: String, caption: String) -> void:
	var node := CheckButton.new()
	node.text = caption
	parent.add_child(node)
	controls[key] = node


func _options(parent: Control, key: String, caption: String, items: Array) -> void:
	var node := OptionButton.new()
	node.custom_minimum_size.x = 220
	for item in items:
		node.add_item(item[0], item[1])
	_row(parent, caption).add_child(node)
	controls[key] = node


func _slider(parent: Control, key: String, caption: String, low: float, high: float, step: float, fmt: String, factor: float) -> void:
	var row := _row(parent, caption)
	var node := HSlider.new()
	node.min_value = low
	node.max_value = high
	node.step = step
	node.custom_minimum_size.x = 240
	node.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	var value_label := UiTheme.label("", 16, UiTheme.MUTED)
	node.value_changed.connect(func(v: float): value_label.text = fmt % (v * factor))
	row.add_child(node)
	row.add_child(value_label)
	controls[key] = node


func _text(parent: Control, key: String, caption: String, placeholder: String) -> void:
	parent.add_child(UiTheme.label(caption, 16, UiTheme.MUTED))
	var node := LineEdit.new()
	node.placeholder_text = placeholder
	parent.add_child(node)
	controls[key] = node


func _spin(parent: Control, key: String, caption: String, low: int, high: int) -> void:
	var node := SpinBox.new()
	node.min_value = low
	node.max_value = high
	_row(parent, caption).add_child(node)
	controls[key] = node


func refresh() -> void:
	for key in controls:
		var node: Control = controls[key]
		var value: Variant = Reglages.get_value(key)
		if node is CheckButton:
			node.button_pressed = bool(value)
		elif node is OptionButton:
			var index: int = node.get_item_index(int(value))
			node.select(maxi(index, 0))
		elif node is HSlider:
			node.value = float(value)
			node.value_changed.emit(node.value)
		elif node is LineEdit:
			node.text = str(value)
		elif node is SpinBox:
			node.value = float(value)


func collect() -> void:
	for key in controls:
		var node: Control = controls[key]
		if node is CheckButton:
			Reglages.set_value(key, node.button_pressed)
		elif node is OptionButton:
			Reglages.set_value(key, node.get_selected_id())
		elif node is HSlider:
			Reglages.set_value(key, node.value)
		elif node is LineEdit:
			Reglages.set_value(key, node.text.strip_edges())
		elif node is SpinBox:
			Reglages.set_value(key, int(node.value))


func _apply() -> void:
	collect()
	var result := Reglages.save()
	Reglages.apply()
	status.text = "Paramètres enregistrés." if result == OK else "Échec de l’enregistrement (erreur %d)." % result


func _defaults() -> void:
	Reglages.values = Reglages.DEFAULTS.duplicate()
	refresh()
	status.text = "Valeurs par défaut chargées. Appliquer pour les enregistrer."
