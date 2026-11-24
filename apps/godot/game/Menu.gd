extends Node3D
const UiTheme := preload("res://game/UiTheme.gd")
const Town := preload("res://game/Town.gd")
const CameraRig := preload("res://game/CameraRig.gd")
const SettingsPanel := preload("res://game/SettingsPanel.gd")
## Menu principal : Corvale en fond, nouvelle partie, rejeu, connexion,
## paramètres, à propos et sortie.

const GAME_SCENE := "res://game/Game.tscn"
const PIXEL_SCENE := "res://pixel/PixelGame.tscn"

var town: Town
var rig: CameraRig
var ui: Control
var pages := {}
var fields := {}
var file_dialog: FileDialog


func _ready() -> void:
	if "--smoke" in OS.get_cmdline_user_args():
		print("FIEVRE_GRISE_GODOT_OK")
		get_tree().quit()
		return
	town = Town.new()
	add_child(town)
	var preview := _load_preview()
	if not preview.is_empty():
		town.build(preview.map)
		town.update_agents(preview.agents, [])
	rig = CameraRig.new()
	rig.input_enabled = false
	add_child(rig)
	rig.frame_bounds(town.bounds)
	rig.cinematic = true
	town.set_hour(17.5)
	var layer := CanvasLayer.new()
	add_child(layer)
	ui = Control.new()
	ui.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	ui.theme = UiTheme.make()
	layer.add_child(ui)
	var shade := ColorRect.new()
	shade.color = Color(0.04, 0.08, 0.1, 0.84)
	shade.set_anchors_and_offsets_preset(Control.PRESET_LEFT_WIDE)
	shade.custom_minimum_size.x = 590
	shade.offset_right = 590
	shade.mouse_filter = Control.MOUSE_FILTER_IGNORE
	ui.add_child(shade)
	_build_main()
	_build_new_game()
	_build_connect()
	_build_about()
	_build_settings()
	file_dialog = FileDialog.new()
	file_dialog.file_mode = FileDialog.FILE_MODE_OPEN_FILE
	file_dialog.access = FileDialog.ACCESS_FILESYSTEM
	file_dialog.filters = PackedStringArray(["*.jsonl ; Journaux de session Corvale"])
	file_dialog.title = "Choisir une archive à rejouer"
	file_dialog.size = Vector2i(900, 600)
	file_dialog.file_selected.connect(_start_replay)
	ui.add_child(file_dialog)
	show_page("main")


func _load_preview() -> Dictionary:
	var file := FileAccess.open("res://data/corvale_map.json", FileAccess.READ)
	if file == null:
		return {}
	var data: Variant = JSON.parse_string(file.get_as_text())
	return data if data is Dictionary else {}


func _page(name: String, left := true) -> VBoxContainer:
	var holder := MarginContainer.new()
	holder.set_anchors_and_offsets_preset(Control.PRESET_LEFT_WIDE if left else Control.PRESET_CENTER)
	if left:
		holder.offset_right = 590
	for side in ["left", "right", "top", "bottom"]:
		holder.add_theme_constant_override("margin_" + side, 56)
	ui.add_child(holder)
	var column := VBoxContainer.new()
	column.add_theme_constant_override("separation", 14)
	column.alignment = BoxContainer.ALIGNMENT_CENTER
	holder.add_child(column)
	pages[name] = holder
	return column


func show_page(name: String) -> void:
	for key in pages:
		pages[key].visible = key == name


func _build_main() -> void:
	var column := _page("main")
	column.add_child(UiTheme.label("FIÈVRE GRISE", 52, UiTheme.TEXT))
	column.add_child(UiTheme.label("Corvale · une ville, une épidémie, des récits", 19, UiTheme.ACCENT))
	var spacer := Control.new()
	spacer.custom_minimum_size.y = 26
	column.add_child(spacer)
	fields.start_button = UiTheme.button(column, "Nouvelle simulation", func(): show_page("new"), 50)
	UiTheme.button(column, "Rejouer une archive", _open_replay, 50)
	UiTheme.button(column, "Se connecter à une passerelle", func(): show_page("connect"), 50)
	UiTheme.button(column, "Paramètres", _open_settings, 50)
	UiTheme.button(column, "À propos", func(): show_page("about"), 50)
	UiTheme.button(column, "Quitter", _quit, 50)
	var foot := UiTheme.label("Simulation sans joueur : réglez une partie, puis observez.", 15, UiTheme.MUTED)
	column.add_child(foot)


func _build_new_game() -> void:
	var column := _page("new")
	column.add_child(UiTheme.label("Nouvelle simulation", 34))
	column.add_child(UiTheme.label("Population", 17, UiTheme.MUTED))
	var population_row := HBoxContainer.new()
	var population := HSlider.new()
	population.min_value = 20
	population.max_value = 120
	population.step = 10
	population.value = 60
	population.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	population.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	var population_label := UiTheme.label("60 habitants", 17)
	population_label.custom_minimum_size.x = 130
	population.value_changed.connect(func(v: float): population_label.text = "%d habitants" % int(v))
	population_row.add_child(population)
	population_row.add_child(population_label)
	column.add_child(population_row)
	fields.population = population
	column.add_child(UiTheme.label("Graine aléatoire", 17, UiTheme.MUTED))
	var seed_row := HBoxContainer.new()
	var seed := SpinBox.new()
	seed.min_value = 0
	seed.max_value = 999999
	seed.value = 4207
	seed.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	seed_row.add_child(seed)
	UiTheme.button(seed_row, "Tirer", func(): seed.value = randi() % 100000)
	column.add_child(seed_row)
	fields.seed = seed
	column.add_child(UiTheme.label("Mode temporel", 17, UiTheme.MUTED))
	var temporal := OptionButton.new()
	temporal.add_item("Synchrone : le monde attend les décisions")
	temporal.add_item("Asynchrone : le monde avance sans attendre")
	column.add_child(temporal)
	fields.temporal = temporal
	column.add_child(UiTheme.label("Qui décide pour les habitants", 17, UiTheme.MUTED))
	var decider_row := HBoxContainer.new()
	decider_row.add_theme_constant_override("separation", 8)
	column.add_child(decider_row)
	var decider := OptionButton.new()
	decider.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	var ids := ["rules", "openjev"]
	decider.add_item("Règles du moteur")
	decider.add_item("OpenJEV 2B (GPU)")
	for name in Session.MODELS:
		decider.add_item("%s (GPU)" % Session.MODELS[name].nom)
		ids.append(name)
	decider.add_item("Gemma 1B et 4B, pilote CPU")
	ids.append("gemma_pilot")
	# Règles par défaut : un modèle fait attendre le monde (en synchrone, une heure simulée
	# attend toutes les décisions). OpenJEV et les modèles se choisissent dans la liste.
	decider.select(0)
	decider_row.add_child(decider)
	var share := OptionButton.new()
	share.add_item("30 % des habitants")
	share.add_item("Tous les habitants")
	decider_row.add_child(share)
	fields.decider = decider
	fields.decider_ids = ids
	fields.share = share
	# Avec OpenJEV : un modèle local rédige raison, croyance, message et lieu.
	var writer_row := HBoxContainer.new()
	writer_row.add_theme_constant_override("separation", 8)
	writer_row.add_child(UiTheme.label("Rédaction par", 16, UiTheme.MUTED))
	var writer := OptionButton.new()
	writer.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	var writer_ids := [""]
	writer.add_item("Aucune (OpenJEV seul)")
	for name in Session.MODELS:
		writer.add_item(str(Session.MODELS[name].nom))
		writer_ids.append(name)
	writer.select(writer_ids.find("gemma3-1b"))
	writer_row.add_child(writer)
	column.add_child(writer_row)
	fields.writer = writer
	fields.writer_ids = writer_ids
	var decisions_hint := UiTheme.label("", 14, UiTheme.MUTED)
	decisions_hint.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	column.add_child(decisions_hint)
	var refresh_hint := func(_index := 0):
		var chosen: String = ids[decider.selected]
		share.disabled = chosen in ["rules", "gemma_pilot"]
		writer_row.visible = chosen == "openjev"
		if chosen == "openjev" and writer.selected > 0:
			decisions_hint.text = "OpenJEV choisit l’action ; le modèle local écrit la raison, la croyance, le message et le lieu. Environ 2 s par habitant."
			return
		if chosen == "rules":
			decisions_hint.text = "Les règles du moteur décident pour tout le monde."
		elif chosen == "gemma_pilot":
			decisions_hint.text = "Exige les serveurs Gemma déjà actifs (ports 18891 et 18892)."
		elif chosen == "openjev":
			decisions_hint.text = "Modèle de décision lancé par le jeu. Environ 0,5 à 1,4 s par habitant."
		else:
			decisions_hint.text = "Modèle génératif lancé sur le GPU par le jeu. Environ 0,2 à 0,35 s par habitant."
	decider.item_selected.connect(refresh_hint)
	writer.item_selected.connect(refresh_hint)
	refresh_hint.call()
	var kafka := CheckButton.new()
	kafka.text = "Flux Kafka : indicateurs lus depuis Kafka"
	kafka.tooltip_text = "Chaque événement de la partie est publié dans Kafka, puis les indicateurs affichés sont ceux du consommateur. Démarre Kafka avec Docker si besoin."
	# Activé par défaut dès que Docker est installé : le jeu démarre Kafka lui-même.
	kafka.button_pressed = OS.execute("docker", PackedStringArray(["--version"])) == 0
	column.add_child(kafka)
	fields.kafka = kafka
	var pixel := CheckButton.new()
	pixel.text = "Affichage pixel art (au lieu de la 3D)"
	pixel.tooltip_text = "Même simulation et même interface, rendue en vue de dessus pixel art."
	pixel.button_pressed = bool(Reglages.get_value("graphismes/pixel"))
	pixel.toggled.connect(func(on: bool):
		Reglages.set_value("graphismes/pixel", on)
		Reglages.save())
	column.add_child(pixel)
	var journal := CheckButton.new()
	journal.text = "Enregistrer un journal rejouable"
	column.add_child(journal)
	fields.journal = journal
	var actions := HBoxContainer.new()
	actions.add_theme_constant_override("separation", 10)
	column.add_child(actions)
	fields.launch = UiTheme.button(actions, "Lancer la simulation", _start_live, 48)
	UiTheme.button(actions, "Retour", func(): show_page("main"), 48)


func _build_connect() -> void:
	var column := _page("connect")
	column.add_child(UiTheme.label("Passerelle existante", 34))
	column.add_child(UiTheme.label("Adresse d’une passerelle déjà lancée (python -B -m backend.api).", 16, UiTheme.MUTED))
	var url := LineEdit.new()
	url.text = OS.get_environment("FIEVRE_API_URL") if OS.has_environment("FIEVRE_API_URL") else "http://127.0.0.1:%d" % int(Reglages.get_value("simulation/port"))
	column.add_child(url)
	fields.url = url
	var actions := HBoxContainer.new()
	actions.add_theme_constant_override("separation", 10)
	column.add_child(actions)
	UiTheme.button(actions, "Se connecter", func(): start_game({"mode": "connect", "url": url.text.strip_edges()}), 48)
	UiTheme.button(actions, "Retour", func(): show_page("main"), 48)


func _build_about() -> void:
	var column := _page("about")
	column.add_child(UiTheme.label("À propos", 34))
	var text := RichTextLabel.new()
	text.fit_content = true
	text.custom_minimum_size = Vector2(400, 0)
	text.text = "Corvale est une ville fictive de deux quartiers. Une épidémie SEIR circule par les contacts, pendant que des récits sur sa cause circulent par les messages.\n\nLes habitants décident de leurs contacts selon des règles ou, si vous les activez, avec des modèles de langage locaux. Le moteur Python valide chaque décision : toute infection vient du moteur, jamais d’un modèle.\n\nRien ici n’est une prévision sanitaire.\n\nCommandes en partie : clic gauche sur un habitant pour l’inspecter, clic droit pour tourner, molette pour zoomer, ZQSD ou flèches pour se déplacer, F pour suivre, C pour la caméra cinématique, H pour masquer l’interface, Échap pour le menu."
	column.add_child(text)
	UiTheme.button(column, "Retour", func(): show_page("main"), 48)


func _build_settings() -> void:
	var holder := CenterContainer.new()
	holder.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	ui.add_child(holder)
	var panel := SettingsPanel.new()
	panel.closed.connect(func(): show_page("main"))
	holder.add_child(panel)
	pages.settings = holder


func _open_settings() -> void:
	pages.settings.get_child(0).refresh()
	show_page("settings")


func _quit() -> void:
	Session.stop()
	get_tree().quit()


func _open_replay() -> void:
	var archive := Reglages.default_archive()
	file_dialog.current_path = archive
	file_dialog.popup_centered()


func _start_live() -> void:
	start_game({
		"mode": "live",
		"population": int(fields.population.value),
		"seed": int(fields.seed.value),
		"temporal": "sync" if fields.temporal.selected == 0 else "async",
		"decider": fields.decider_ids[fields.decider.selected],
		"share": "all" if fields.share.selected == 1 else "part",
		"writer": fields.writer_ids[fields.writer.selected],
		"kafka": fields.kafka.button_pressed,
		"journal": fields.journal.button_pressed,
	})


func _start_replay(path: String) -> void:
	start_game({"mode": "replay", "replay": path})


func start_game(options: Dictionary) -> void:
	Session.start(options)
	get_tree().change_scene_to_file(PIXEL_SCENE if bool(Reglages.get_value("graphismes/pixel")) else GAME_SCENE)
