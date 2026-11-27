extends Node3D
const UiTheme := preload("res://game/UiTheme.gd")
const Town := preload("res://game/Town.gd")
const CameraRig := preload("res://game/CameraRig.gd")
const SettingsPanel := preload("res://game/SettingsPanel.gd")
const PixelTown := preload("res://pixel/PixelTown.gd")
const PixelCamera := preload("res://pixel/PixelCamera.gd")
const PixelTheme := preload("res://pixel/PixelTheme.gd")
const PixelAssets := preload("res://pixel/PixelAssets.gd")
## Menu principal : Corvale en fond, nouvelle partie, rejeu, connexion,
## paramètres, à propos et sortie.

const GAME_SCENE := "res://game/Game.tscn"
const PIXEL_SCENE := "res://pixel/PixelGame.tscn"

var town
var rig
var pixel := false
var drift := 0.0
var ui: Control
var pages := {}
var fields := {}
var file_dialog: FileDialog


func _ready() -> void:
	if "--smoke" in OS.get_cmdline_user_args():
		print("FIEVRE_GRISE_GODOT_OK")
		get_tree().quit()
		return
	pixel = bool(Reglages.get_value("graphismes/pixel"))
	var preview := _load_preview()
	if pixel:
		town = PixelTown.new()
		add_child(town)
		if not preview.is_empty():
			town.build(preview.map)
			town.update_agents(preview.agents, [])
		rig = PixelCamera.new()
		rig.input_enabled = false
		add_child(rig)
		rig.frame_bounds(town.bounds)
		# Plan serré sur le village, décalé à droite du menu.
		rig.home.zoom = rig.home.zoom * 1.35
		rig.home.position = town.bounds.get_center() + Vector2(-210.0, 40.0)
		rig.reset_view(true)
		town.set_hour(17.8)
	else:
		town = Town.new()
		add_child(town)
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
	ui.theme = PixelTheme.make() if pixel else UiTheme.make()
	layer.add_child(ui)
	var shade := ColorRect.new()
	shade.color = Color(0.04, 0.08, 0.1, 0.84) if not pixel else Color("2e3640", 0.94)
	shade.set_anchors_and_offsets_preset(Control.PRESET_LEFT_WIDE)
	shade.custom_minimum_size.x = 590
	shade.offset_right = 590
	shade.mouse_filter = Control.MOUSE_FILTER_IGNORE
	ui.add_child(shade)
	if pixel:
		var edge := ColorRect.new()
		edge.color = Color("1b1f24")
		edge.set_anchors_and_offsets_preset(Control.PRESET_LEFT_WIDE)
		edge.offset_left = 586
		edge.offset_right = 598
		edge.mouse_filter = Control.MOUSE_FILTER_IGNORE
		ui.add_child(edge)
		var stripe := ColorRect.new()
		stripe.color = Color("e0a23a")
		stripe.set_anchors_and_offsets_preset(Control.PRESET_LEFT_WIDE)
		stripe.offset_left = 578
		stripe.offset_right = 586
		stripe.mouse_filter = Control.MOUSE_FILTER_IGNORE
		ui.add_child(stripe)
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


func _page(name: String, left := true, scroll := false) -> VBoxContainer:
	var holder := MarginContainer.new()
	holder.set_anchors_and_offsets_preset(Control.PRESET_LEFT_WIDE if left else Control.PRESET_CENTER)
	if left:
		holder.offset_right = 590
	for side in ["left", "right", "top", "bottom"]:
		holder.add_theme_constant_override("margin_" + side, 56 if not scroll else 40)
	ui.add_child(holder)
	var column := VBoxContainer.new()
	column.add_theme_constant_override("separation", 14)
	column.alignment = BoxContainer.ALIGNMENT_CENTER
	if scroll:
		# Page longue (nouvelle simulation) : défilement vertical, largeur fixe.
		var scroller := ScrollContainer.new()
		scroller.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
		holder.add_child(scroller)
		column.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		column.alignment = BoxContainer.ALIGNMENT_BEGIN
		scroller.add_child(column)
	else:
		holder.add_child(column)
	pages[name] = holder
	return column


func show_page(name: String) -> void:
	for key in pages:
		pages[key].visible = key == name
	if pixel and pages.has(name):
		var page: Control = pages[name]
		page.modulate.a = 0.0
		var tween := page.create_tween().set_parallel(true)
		tween.tween_property(page, "modulate:a", 1.0, 0.25)
		# Les boutons de la page arrivent l'un après l'autre.
		var holder: Node = page.get_child(0) if page.get_child_count() > 0 else null
		if holder is VBoxContainer:
			var delay := 0.0
			for item in holder.get_children():
				if item is Button:
					item.modulate.a = 0.0
					tween.tween_property(item, "modulate:a", 1.0, 0.2).set_delay(delay)
					delay += 0.06


func _process(delta: float) -> void:
	if not pixel or rig == null:
		return
	# Lente dérive de la caméra sur le village.
	drift += delta * 0.12
	rig.goal_position = rig.home.position + Vector2(cos(drift) * 70.0, sin(drift * 1.3) * 36.0)


func _build_main() -> void:
	var column := _page("main")
	var title := UiTheme.label("FIÈVRE GRISE", 52, UiTheme.TEXT)
	if pixel:
		title.add_theme_font_size_override("font_size", 64)
		title.add_theme_color_override("font_color", Color("f2efe6"))
		title.add_theme_color_override("font_outline_color", Color("1b1f24"))
		title.add_theme_constant_override("outline_size", 12)
		title.add_theme_color_override("font_shadow_color", Color("b0413e"))
		title.add_theme_constant_override("shadow_offset_x", 4)
		title.add_theme_constant_override("shadow_offset_y", 5)
	column.add_child(title)
	column.add_child(UiTheme.label("Corvale · une ville, une épidémie, des récits", 19, Color("e0a23a") if pixel else UiTheme.ACCENT))
	if pixel:
		var cast := HBoxContainer.new()
		cast.add_theme_constant_override("separation", -8)
		for profile in ["soignante", "commercant", "parent", "sceptique", "vulnerable", "ouvrier", "voisin"]:
			var face := TextureRect.new()
			face.texture = PixelAssets.rotation(profile, "south")
			face.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
			face.custom_minimum_size = Vector2(64, 64)
			face.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
			face.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
			cast.add_child(face)
		column.add_child(cast)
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
	var column := _page("new", true, true)
	column.add_theme_constant_override("separation", 8)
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
	column.add_child(UiTheme.label("Scénario", 17, UiTheme.MUTED))
	var scenario := OptionButton.new()
	scenario.add_item("Corvale classique (4 actions)")
	scenario.add_item("Corvale étendu : tests, masques, distance, aide…")
	scenario.select(1)
	column.add_child(scenario)
	fields.scenario = scenario
	column.add_child(UiTheme.label("Qui décide pour les habitants", 17, UiTheme.MUTED))
	var decider_row := HBoxContainer.new()
	decider_row.add_theme_constant_override("separation", 8)
	column.add_child(decider_row)
	var decider := OptionButton.new()
	decider.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	var ids := ["rules", "panel", "openjev"]
	decider.add_item("Règles du moteur")
	decider.add_item("Panel : plusieurs modèles à la fois")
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
	# Panel : jusqu'à trois modèles, chacun avec sa part de la population.
	var panel_box := VBoxContainer.new()
	panel_box.add_theme_constant_override("separation", 4)
	column.add_child(panel_box)
	fields.panel_rows = []
	var model_ids: Array = [""]
	for name in Session.MODELS:
		model_ids.append(name)
	fields.panel_model_ids = model_ids
	var defaults := [["gemma3-1b", 30], ["llama3.2-3b", 20], ["", 10]]
	var vram_label := UiTheme.label("", 14, UiTheme.MUTED)
	vram_label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	var openjev_final := CheckButton.new()
	openjev_final.text = "OpenJEV décide l’action finale"
	openjev_final.tooltip_text = "OpenJEV lit le texte rédigé par le modèle et la mémoire de l’habitant, puis choisit l’action."
	openjev_final.button_pressed = true
	fields.openjev_final = openjev_final
	var refresh_panel := func(_value = 0):
		var total := 0
		var chosen_panel := _panel_entries()
		for entry in chosen_panel:
			total += int(entry.share)
		var vram: int = Session.panel_vram(chosen_panel, openjev_final.button_pressed)
		var text := "Mémoire vidéo estimée : %.1f Go sur 8 Go." % (vram / 1024.0 + 1.9)
		if vram / 1024.0 + 1.9 > 7.8:
			text += " Ce qui dépasse tourne sur le processeur (plus lent) : préférez le mode asynchrone."
		if total > 100:
			text = "Parts totales : %d %% (100 %% au plus)." % total
		elif chosen_panel.is_empty():
			text = "Choisissez au moins un modèle."
		vram_label.text = text
		if fields.has("launch"):
			fields.launch.disabled = ids[decider.selected] == "panel" and (total > 100 or chosen_panel.is_empty())
	for row_index in 3:
		var row := HBoxContainer.new()
		row.add_theme_constant_override("separation", 8)
		var pick := OptionButton.new()
		pick.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		pick.add_item("Aucun")
		for name in Session.MODELS:
			pick.add_item(str(Session.MODELS[name].nom))
		pick.select(model_ids.find(defaults[row_index][0]))
		var part := HSlider.new()
		part.min_value = 5
		part.max_value = 60
		part.step = 5
		part.value = defaults[row_index][1]
		part.custom_minimum_size.x = 120
		part.size_flags_vertical = Control.SIZE_SHRINK_CENTER
		var part_label := UiTheme.label("%d %%" % int(part.value), 15)
		part_label.custom_minimum_size.x = 52
		part.value_changed.connect(func(v: float):
			part_label.text = "%d %%" % int(v)
			refresh_panel.call())
		pick.item_selected.connect(refresh_panel)
		row.add_child(pick)
		row.add_child(part)
		row.add_child(part_label)
		panel_box.add_child(row)
		fields.panel_rows.append({"pick": pick, "part": part})
	openjev_final.toggled.connect(refresh_panel)
	panel_box.add_child(openjev_final)
	panel_box.add_child(vram_label)
	var decisions_hint := UiTheme.label("", 14, UiTheme.MUTED)
	decisions_hint.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	column.add_child(decisions_hint)
	var refresh_hint := func(_index := 0):
		var chosen: String = ids[decider.selected]
		share.disabled = chosen in ["rules", "gemma_pilot", "panel"]
		share.visible = chosen != "panel"
		writer_row.visible = chosen == "openjev"
		panel_box.visible = chosen == "panel"
		refresh_panel.call()
		if chosen == "panel":
			decisions_hint.text = "Chaque modèle rédige le raisonnement, la croyance et le message de ses habitants ; OpenJEV lit ce texte et la mémoire de l’habitant, puis choisit l’action. Les autres suivent les règles."
			return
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
	_fit_width(column)


## Les listes et textes longs ne doivent pas élargir la colonne du menu.
func _fit_width(node: Node) -> void:
	for child in node.get_children():
		if child is OptionButton:
			child.clip_text = true
			child.fit_to_longest_item = false
		elif child is CheckButton:
			child.clip_text = true
		elif child is Label:
			child.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		_fit_width(child)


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
		"scenario": "etendu" if fields.scenario.selected == 1 else "classique",
		"panel": _panel_entries(),
		"openjev": fields.openjev_final.button_pressed,
		"share": "all" if fields.share.selected == 1 else "part",
		"writer": fields.writer_ids[fields.writer.selected],
		"kafka": fields.kafka.button_pressed,
		"journal": fields.journal.button_pressed,
	})


## Lignes du panel où un modèle est choisi (un même modèle n'est compté qu'une fois).
func _panel_entries() -> Array:
	var entries := []
	var seen := {}
	for row in fields.get("panel_rows", []):
		var name: String = fields.panel_model_ids[row.pick.selected]
		if name == "" or seen.has(name):
			continue
		seen[name] = true
		entries.append({"model": name, "share": int(row.part.value)})
	return entries


func _start_replay(path: String) -> void:
	start_game({"mode": "replay", "replay": path})


func start_game(options: Dictionary) -> void:
	Session.start(options)
	get_tree().change_scene_to_file(PIXEL_SCENE if bool(Reglages.get_value("graphismes/pixel")) else GAME_SCENE)
