extends Control
const UiTheme := preload("res://game/UiTheme.gd")
const SettingsPanel := preload("res://game/SettingsPanel.gd")
## Interface en partie : état, commandes, inspecteur, courbe, événements,
## chargement, menu pause et bilan de fin.

signal resident_chosen(agent_id: String)
signal follow_requested
signal pause_menu_toggled(open: bool)
signal leave_requested

const ChartView := preload("res://WorldView.gd")
const CAPTIONS := {"bulletin": "Annoncer le bulletin", "rumeur": "Injecter la rumeur", "fermer_marche": "Fermer le marché", "distribuer_masques": "Distribuer des masques", "campagne_depistage": "Campagne de dépistage"}
## Noms affichés des actions moteur et des actions proposées aux modèles.
const ACTION_NAMES := {
	"maintenir": "suivre sa routine", "reduire": "réduire ses contacts", "isoler": "rester chez soi",
	"dispensaire": "aller au dispensaire", "rentrer": "rentrer chez soi", "distance": "garder ses distances",
	"tester": "se faire tester", "masque": "acheter un masque", "aider": "aider un voisin vulnérable",
	"courses": "faire des courses",
	"FOLLOW_ROUTINE": "suivre sa routine", "REDUCE_CONTACTS": "réduire ses contacts", "STAY_HOME": "rester chez soi",
	"SEEK_CARE": "aller au dispensaire", "OPEN_SHOP": "ouvrir la boutique", "CLOSE_SHOP": "fermer la boutique",
	"NO_OP": "conserver l'état", "GO_HOME": "rentrer chez soi", "KEEP_DISTANCE": "garder ses distances",
	"GET_TESTED": "se faire tester", "BUY_MASK": "acheter un masque", "HELP_NEIGHBOR": "aider un voisin vulnérable",
	"GO_SHOPPING": "faire des courses",
}

var top_clock: Label
var top_stats: Label
var top_status: Label
var play_button: Button
var speed: OptionButton
var district: OptionButton
var commands := {}
var inspector: RichTextLabel
var residents: OptionButton
var events: RichTextLabel
var chart: Control
var toast: Label
var toast_time := 0.0
var help: Label
var loading: PanelContainer
var loading_text: Label
var loading_log: Label
var loading_back: Button
var pause_layer: Control
var settings_layer: Control
var settings_panel: SettingsPanel
var end_layer: Control
var end_text: RichTextLabel
var chrome: Array[Control] = []
var selected := ""
var paused_by_menu := false
var resident_ids: Array = []


func _ready() -> void:
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	theme = UiTheme.make()
	_build_top()
	_build_side()
	_build_bottom()
	_build_help()
	_build_toast()
	_build_loading()
	_build_pause()
	_build_end()
	Reglages.changed.connect(func(): help.visible = bool(Reglages.get_value("interface/aide")) and _chrome_visible())


func _panel(preset: int) -> PanelContainer:
	var panel := PanelContainer.new()
	panel.set_anchors_and_offsets_preset(preset)
	add_child(panel)
	chrome.append(panel)
	return panel


func _build_top() -> void:
	var panel := _panel(Control.PRESET_TOP_WIDE)
	panel.offset_left = 16
	panel.offset_right = -16
	panel.offset_top = 12
	var column := VBoxContainer.new()
	column.add_theme_constant_override("separation", 8)
	panel.add_child(column)
	var line := HBoxContainer.new()
	line.add_theme_constant_override("separation", 18)
	column.add_child(line)
	line.add_child(UiTheme.label("Corvale", 26))
	top_clock = UiTheme.label("Jour 1 · 00 h", 22, UiTheme.WARM)
	line.add_child(top_clock)
	top_stats = UiTheme.label("", 18)
	top_stats.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	line.add_child(top_stats)
	top_status = UiTheme.label("Connexion…", 16, UiTheme.MUTED)
	line.add_child(top_status)
	var bar := HBoxContainer.new()
	bar.add_theme_constant_override("separation", 8)
	column.add_child(bar)
	play_button = UiTheme.button(bar, "Démarrer", func(): Session.command("pause"), 36)
	speed = OptionButton.new()
	for multiplier in [1, 2, 4]:
		speed.add_item("Vitesse ×%d" % multiplier, multiplier)
	speed.item_selected.connect(func(index: int): Session.command("speed", speed.get_item_id(index)))
	bar.add_child(speed)
	for action in CAPTIONS:
		commands[action] = UiTheme.button(bar, CAPTIONS[action], Session.command.bind(action), 36)
	district = OptionButton.new()
	for caption in ["Tous les quartiers", "Quartier haut", "Quartier bas"]:
		district.add_item(caption)
	bar.add_child(district)
	var spacer := Control.new()
	spacer.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	bar.add_child(spacer)
	UiTheme.button(bar, "Suivre (F)", func(): follow_requested.emit(), 36)
	UiTheme.button(bar, "Menu (Échap)", func(): toggle_pause_menu(), 36)


func _build_side() -> void:
	var panel := _panel(Control.PRESET_RIGHT_WIDE)
	panel.offset_left = -360
	panel.offset_right = -16
	panel.offset_top = 132
	panel.offset_bottom = -16
	var column := VBoxContainer.new()
	column.add_theme_constant_override("separation", 8)
	panel.add_child(column)
	column.add_child(UiTheme.label("Inspecteur", 22))
	residents = OptionButton.new()
	residents.item_selected.connect(func(index: int): resident_chosen.emit(str(residents.get_item_metadata(index))))
	column.add_child(residents)
	inspector = RichTextLabel.new()
	inspector.bbcode_enabled = true
	inspector.size_flags_vertical = Control.SIZE_EXPAND_FILL
	inspector.text = "Cliquez sur un habitant pour l’inspecter."
	column.add_child(inspector)
	column.add_child(UiTheme.label("Événements récents", 18))
	events = RichTextLabel.new()
	events.custom_minimum_size.y = 170
	column.add_child(events)


func _build_bottom() -> void:
	var panel := _panel(Control.PRESET_BOTTOM_LEFT)
	panel.offset_left = 16
	panel.offset_top = -250
	panel.offset_right = 560
	panel.offset_bottom = -16
	var column := VBoxContainer.new()
	panel.add_child(column)
	var header := HBoxContainer.new()
	column.add_child(header)
	var title := UiTheme.label("Courbe épidémique", 18)
	title.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	header.add_child(title)
	for key in UiTheme.STATES:
		header.add_child(UiTheme.label(" %s " % key, 17, UiTheme.STATES[key]))
	chart = ChartView.new()
	chart.chart = true
	chart.custom_minimum_size = Vector2(520, 180)
	chart.mouse_filter = Control.MOUSE_FILTER_IGNORE
	column.add_child(chart)


func _build_help() -> void:
	help = UiTheme.label("Clic : inspecter · Clic droit : tourner · Molette : zoom · ZQSD : déplacer · F : suivre · C : cinéma · H : interface · Échap : menu", 14, UiTheme.MUTED)
	help.set_anchors_and_offsets_preset(Control.PRESET_BOTTOM_WIDE)
	help.offset_top = -54
	help.offset_bottom = -12
	help.offset_left = 580
	help.offset_right = -376
	help.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	help.add_theme_constant_override("outline_size", 6)
	help.add_theme_color_override("font_outline_color", Color("0f1b20"))
	help.add_theme_color_override("font_color", Color("dfe9e7"))
	help.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	help.visible = bool(Reglages.get_value("interface/aide"))
	add_child(help)


func _build_toast() -> void:
	toast = UiTheme.label("", 18, UiTheme.WARM)
	toast.set_anchors_and_offsets_preset(Control.PRESET_CENTER_TOP)
	toast.offset_top = 140
	toast.offset_left = -300
	toast.offset_right = 300
	toast.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	add_child(toast)


func show_toast(text: String) -> void:
	toast.text = text
	toast_time = 3.5


func _overlay() -> Control:
	var layer := ColorRect.new()
	layer.color = Color(0.03, 0.06, 0.08, 0.72)
	layer.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	layer.visible = false
	add_child(layer)
	var center := CenterContainer.new()
	center.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	layer.add_child(center)
	return layer


func _build_loading() -> void:
	var layer := ColorRect.new()
	layer.color = Color(0.03, 0.06, 0.08, 0.85)
	layer.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	add_child(layer)
	var center := CenterContainer.new()
	center.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	layer.add_child(center)
	loading = PanelContainer.new()
	loading.custom_minimum_size = Vector2(620, 0)
	center.add_child(loading)
	var column := VBoxContainer.new()
	column.add_theme_constant_override("separation", 12)
	loading.add_child(column)
	column.add_child(UiTheme.label("Corvale se prépare", 30))
	loading_text = UiTheme.label("Démarrage de la simulation…", 18, UiTheme.MUTED)
	loading_text.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	column.add_child(loading_text)
	loading_log = UiTheme.label("", 13, Color("8fb0b3"))
	loading_log.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	column.add_child(loading_log)
	loading_back = UiTheme.button(column, "Retour au menu", func(): leave_requested.emit(), 44)
	loading_back.visible = false
	loading.set_meta("layer", layer)


func set_loading(text: String, log_text := "", failed := false) -> void:
	var layer: Control = loading.get_meta("layer")
	layer.visible = text != ""
	loading_text.text = text
	loading_log.text = log_text
	loading_back.visible = failed


func _build_pause() -> void:
	pause_layer = _overlay()
	var panel := PanelContainer.new()
	panel.custom_minimum_size = Vector2(380, 0)
	pause_layer.get_child(0).add_child(panel)
	var column := VBoxContainer.new()
	column.add_theme_constant_override("separation", 12)
	panel.add_child(column)
	column.add_child(UiTheme.label("Pause", 32))
	UiTheme.button(column, "Reprendre", func(): toggle_pause_menu(false), 48)
	UiTheme.button(column, "Paramètres", _open_settings, 48)
	UiTheme.button(column, "Menu principal", func(): leave_requested.emit(), 48)
	UiTheme.button(column, "Quitter le jeu", _quit, 48)
	settings_layer = _overlay()
	settings_panel = SettingsPanel.new()
	settings_panel.closed.connect(_close_settings)
	settings_layer.get_child(0).add_child(settings_panel)


func _close_settings() -> void:
	settings_layer.visible = false
	pause_layer.visible = true


func _open_settings() -> void:
	settings_panel.refresh()
	pause_layer.visible = false
	settings_layer.visible = true


func _quit() -> void:
	Session.stop()
	get_tree().quit()


func is_menu_open() -> bool:
	return pause_layer.visible or settings_layer.visible


func toggle_pause_menu(open: Variant = null) -> void:
	var want: bool = not is_menu_open() if open == null else bool(open)
	pause_layer.visible = want
	settings_layer.visible = false
	var frame := Session.frame
	if want and not frame.is_empty() and not frame.get("paused", true) and not frame.get("finished", false):
		paused_by_menu = Session.command("pause")
	elif not want and paused_by_menu:
		# « pause » bascule l'état : la commande inverse annule celle du menu,
		# même si la première n'a pas encore été appliquée.
		paused_by_menu = false
		Session.command("pause")
	pause_menu_toggled.emit(want)


func _build_end() -> void:
	end_layer = _overlay()
	var panel := PanelContainer.new()
	panel.custom_minimum_size = Vector2(560, 0)
	end_layer.get_child(0).add_child(panel)
	var column := VBoxContainer.new()
	column.add_theme_constant_override("separation", 12)
	panel.add_child(column)
	column.add_child(UiTheme.label("Fin de la simulation", 32))
	end_text = RichTextLabel.new()
	end_text.fit_content = true
	end_text.bbcode_enabled = true
	column.add_child(end_text)
	var actions := HBoxContainer.new()
	actions.add_theme_constant_override("separation", 10)
	column.add_child(actions)
	UiTheme.button(actions, "Continuer à observer", func(): end_layer.visible = false, 44)
	UiTheme.button(actions, "Menu principal", func(): leave_requested.emit(), 44)


func show_end(frame: Dictionary) -> void:
	var point: Dictionary = frame.curve.back()
	var population: int = frame.agents.size()
	var infected := population - int(point.S)
	var text := "[b]%s[/b], %d habitants.\n\n" % [UiTheme.clock_text(int(frame.tick)), population]
	text += "Infections cumulées : [b]%d[/b] (%.0f %%)\n" % [infected, 100.0 * infected / maxf(population, 1)]
	text += "État final : S %d · E %d · I %d · R %d\n" % [point.S, point.E, point.I, point.R]
	text += "Consensus final : %.0f %%\n" % (float(point.consensus) * 100)
	if point.has("accuracy"):
		text += "Exactitude de la cause : %.0f %%\n" % (float(point.accuracy) * 100)
		if point.get("emergence") != null:
			text += "Émergence d’un récit commun : %s\n" % ("oui, jour %d" % int(point.emergence_day) if int(point.emergence) == 1 else "non")
	end_text.text = text
	end_layer.visible = true


func toggle_chrome() -> void:
	var show := not _chrome_visible()
	for node in chrome:
		node.visible = show
	help.visible = show and bool(Reglages.get_value("interface/aide"))


func _chrome_visible() -> bool:
	return chrome.is_empty() or chrome[0].visible


func _process(delta: float) -> void:
	if toast_time > 0:
		toast_time -= delta
		toast.modulate.a = clampf(toast_time, 0.0, 1.0)


func set_online(online: bool) -> void:
	var frame := Session.frame
	if frame.is_empty():
		top_status.text = "Connexion…"
	else:
		top_status.text = ("Rejeu enregistré" if Session.is_replay() else "En direct") if online else "Reconnexion…"
	_refresh_buttons(online)


## Dossier de preuve d'une décision de modèle : texte rédigé, souvenirs,
## scores d'OpenJEV pour chaque action, verdict du validateur.
func _evidence_text(proof: Dictionary) -> String:
	if proof.is_empty():
		return ""
	var text := "\n[b]Preuves[/b]\n"
	text += "Rédigé par %s · décidé par %s\n" % [Session.decider_label(str(proof.get("modele", "?"))), "OpenJEV 2B" if str(proof.get("decideur", "")) == "openjev" else Session.decider_label(str(proof.get("decideur", "?")))]
	var written: Dictionary = proof.get("texte", {})
	if written.has("raison"):
		text += "« %s »\n" % str(written.raison)
	if proof.get("action_proposee") != null:
		var agree: bool = proof.get("accord", false)
		text += "Le rédacteur proposait : %s %s\n" % [ACTION_NAMES.get(str(proof.action_proposee), str(proof.action_proposee)), "[color=#93c69e](suivi)[/color]" if agree else "[color=#f2d098](non suivi)[/color]"]
	var scores: Dictionary = proof.get("scores", {})
	if not scores.is_empty():
		var keys := scores.keys()
		keys.sort_custom(func(a, b): return float(scores[a]) > float(scores[b]))
		text += "Scores d'OpenJEV :\n"
		for key in keys:
			var value := float(scores[key])
			var bar := "█".repeat(int(round(value * 12))) + "░".repeat(12 - int(round(value * 12)))
			var mark := "[color=#e0a23a]%s[/color]" if str(key) == str(proof.get("action", "")) else "%s"
			text += (mark % ("%s %3d %% %s" % [bar, int(round(value * 100)), ACTION_NAMES.get(str(key), str(key))])) + "\n"
	var memories: Array = proof.get("souvenirs", [])
	if not memories.is_empty():
		text += "Souvenirs consultés : %d\n" % memories.size()
		for memory in memories.slice(0, 3):
			text += "· %s\n" % str(memory).left(90)
	var times: Dictionary = proof.get("latences", {})
	var verdict := "accepté par le validateur" if str(proof.get("verdict", "")) == "accepte" else "[color=#f2d098]repli sur la règle[/color]"
	text += "Verdict : %s" % verdict
	if times.get("redaction_ms") != null and times.get("decision_ms") != null:
		text += " · rédaction %.1f s, décision %.1f s" % [float(times.redaction_ms) / 1000.0, float(times.decision_ms) / 1000.0]
	return text + "\n"


func _refresh_buttons(online: bool) -> void:
	var frame := Session.frame
	var finished: bool = frame.get("finished", false)
	play_button.disabled = not online or finished
	speed.disabled = not online or finished
	for action in commands:
		commands[action].disabled = not online or finished or action not in frame.get("allowed", []) or (action == "fermer_marche" and frame.get("market_closed", false))
		# Interventions du scénario étendu : absentes des autres scénarios.
		if action in ["distribuer_masques", "campagne_depistage"]:
			commands[action].visible = action in frame.get("allowed", []) and not commands[action].has_meta("cache")


func update_frame(frame: Dictionary) -> void:
	var tick := int(frame.tick)
	var point: Dictionary = frame.curve.back()
	var through_kafka: bool = frame.has("kafka") and not Session.kafka_metric.is_empty()
	if through_kafka:
		# Les indicateurs affichés sont ceux que le consommateur Kafka a projetés.
		point = Session.kafka_metric
	top_clock.text = UiTheme.clock_text(tick)
	var stats := "S %d   E %d   I %d   R %d    Consensus %.0f %%" % [point.S, point.E, point.I, point.R, float(point.consensus) * 100]
	if point.has("accuracy"):
		stats += "    Exactitude %.0f %%    Précautions %.0f %%" % [float(point.accuracy) * 100, float(point.precautions) * 100]
	if frame.has("systems"):
		var sy: Dictionary = frame.systems
		var parts := PackedStringArray()
		parts.append("Kafka actif" if sy.get("kafka", false) else "Kafka inactif")
		parts.append("mémoire %s" % ("BGE-M3" if str(sy.get("memoire", "")).begins_with("bge") else "lexicale"))
		var names := PackedStringArray(["règles"])
		for d in sy.get("decideurs", []):
			names.append(Session.decider_label(str(d)))
		parts.append("décideurs : " + ", ".join(names))
		stats += "\nSystèmes : " + " · ".join(parts)
	elif Session.is_replay():
		stats += "\nSystèmes : rejeu d'une archive scellée, sans modèle ni Kafka"
	if frame.has("kafka"):
		var k: Dictionary = frame.kafka
		stats += "\nKafka : %d événements publiés · %d projetés · décalage %s" % [int(k.published), int(k.projected), ("%d ms" % int(k.lag_ms)) if k.lag_ms != null else "…"]
		if through_kafka:
			stats += " · indicateurs du pas %d lus depuis Kafka" % int(point.tick)
	top_stats.text = stats
	play_button.text = "Démarrer" if frame.paused else "Pause"
	var index := speed.get_item_index(int(frame.get("speed", 1)))
	if index >= 0 and speed.selected != index:
		speed.select(index)
	set_online(Session.online)
	chart.frame = frame
	chart.queue_redraw()
	if resident_ids.size() != frame.agents.size():
		_refresh_residents(frame)
	_refresh_inspector(frame)
	var feed := ""
	var kinds := {"message": "Message", "belief": "Croyance", "exposure": "Exposition", "command": "Intervention"}
	for event in frame.activity:
		feed += "%d h  %s · %s\n" % [int(event.tick), kinds.get(event.kind, event.kind), str(event.get("source", event.get("agent", ""))).replace("_", " ")]
	events.text = feed if feed != "" else "En attente des premiers événements."


func _refresh_residents(frame: Dictionary) -> void:
	resident_ids = frame.agents.keys()
	resident_ids.sort()
	residents.clear()
	for id in resident_ids:
		residents.add_item(str(id).replace("_", " "))
		residents.set_item_metadata(residents.item_count - 1, id)


func select(agent_id: String) -> void:
	selected = agent_id
	for i in range(residents.item_count):
		if residents.get_item_metadata(i) == agent_id:
			residents.select(i)
			break
	if not Session.frame.is_empty():
		_refresh_inspector(Session.frame)


func _refresh_inspector(frame: Dictionary) -> void:
	if not frame.agents.has(selected):
		return
	var agent: Dictionary = frame.agents[selected]
	var state := str(agent.state)
	var color: Color = UiTheme.STATES.get(state, Color.WHITE)
	var source := str(agent.get("provider", "rules"))
	var provider := "Agent à règles" if source == "rules" else "[color=#81d4db]Décidé par %s[/color]" % Session.decider_label(source)
	var text := "[b]%s[/b]\n%s · %s\n" % [str(selected).replace("_", " "), str(agent.profile).capitalize(), provider]
	text += "[color=#%s]%s[/color] · %s\n\n" % [color.to_html(false), UiTheme.STATE_NAMES.get(state, state), str(agent.location).replace("_", " ")]
	text += "Cause retenue : %s\nConfiance : %.0f %%\n" % [str(agent.beliefs.cause_presumee).replace("_", " "), float(agent.trust) * 100]
	var extended: Dictionary = agent.get("etendu", {})
	if not extended.is_empty():
		var parts := PackedStringArray()
		parts.append("Masque porté" if extended.get("masque", false) else "Sans masque")
		if str(extended.get("test", "")) != "":
			parts.append("dernier test %s" % str(extended.test))
		if extended.get("positif_connu", false):
			parts.append("[color=#f58273]se sait positif[/color]")
		text += " · ".join(parts) + "\n"
	if agent.decision is Dictionary:
		text += "\n[b]Dernière décision[/b] : %s\n%s\n" % [ACTION_NAMES.get(str(agent.decision.action), str(agent.decision.action)), agent.decision.reason]
		var choix: Dictionary = agent.decision.get("choix", {})
		var lines := {
			"croyance": "Croit désormais : %s",
			"prevenu": "A prévenu : %s",
			"message": "Lui a dit : « %s »",
			"cause_transmise": "Cause portée par ce message : %s",
			"message_refuse": "[color=#f2d098]Message non transmis : %s[/color]",
			"sortie_de_role": "[color=#f58273]Sortie de rôle : %s[/color]",
			"lieu": "Va vers : %s",
			"croyance_refusee": "[color=#f2d098]Croyance refusée (jamais reçue) : %s[/color]",
			"prevenu_refuse": "[color=#f2d098]Alerte refusée (rien à transmettre) : %s[/color]",
			"lieu_refuse": "[color=#f2d098]Sortie refusée (reste chez soi) : %s[/color]",
			"souvenirs_consultes": "Souvenirs consultés (RAG) : %s",
		}
		for key in lines:
			if choix.has(key):
				var value := str(choix[key])
				if key == "souvenirs_consultes":
					value = " / ".join(PackedStringArray(choix[key]))
				text += lines[key] % (value if key in ["message", "message_refuse", "sortie_de_role", "souvenirs_consultes"] else value.replace("_", " ")) + "\n"
		text += _evidence_text(agent.decision.get("preuve", {}))
	else:
		text += "\nPremière décision en attente.\n"
	if not agent.memories.is_empty():
		text += "\n[b]Messages reçus[/b]\n"
		for memory in agent.memories:
			text += "%d h · %s\n" % [int(memory.tick), memory.get("title", "Message reçu")]
			if str(memory.get("text", "")) != str(memory.get("title", "")) and str(memory.get("text", "")) != "":
				text += "« %s »\n" % str(memory.text)
			text += "Source : %s\n" % str(memory.source).replace("_", " ")
	inspector.text = text
