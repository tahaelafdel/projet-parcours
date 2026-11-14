extends Node

const View := preload("res://WorldView.gd")
var base := "http://127.0.0.1:8765"
var socket := WebSocketPeer.new()
var retry := 0.0
var frame := {}
var selected := ""
var map_view: Control
var chart: Control
var status: Label
var summary: Label
var feedback: Label
var inspector: RichTextLabel
var activity: RichTextLabel
var residents: OptionButton
var filter: OptionButton
var pause: Button
var commands := {}
var request: HTTPRequest
var in_flight := ""

func _ready() -> void:
	if "--smoke" in OS.get_cmdline_user_args():
		print("FIEVRE_GRISE_GODOT_OK")
		get_tree().quit()
		return
	if OS.has_environment("FIEVRE_API_URL"):
		base = OS.get_environment("FIEVRE_API_URL").trim_suffix("/")
	build_ui()
	connect_stream()

func label(text: String, size_px: int, color := Color("e9eee9")) -> Label:
	var node := Label.new()
	node.text = text
	node.add_theme_font_size_override("font_size", size_px)
	node.add_theme_color_override("font_color", color)
	return node

func button(row: Container, text: String, handler: Callable) -> Button:
	var node := Button.new()
	node.text = text
	node.custom_minimum_size.y = 38
	node.pressed.connect(handler)
	row.add_child(node)
	return node

func build_ui() -> void:
	var margin := MarginContainer.new()
	margin.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	for side in ["left", "right", "top", "bottom"]:
		margin.add_theme_constant_override("margin_" + side, 24)
	add_child(margin)
	var theme := Theme.new()
	theme.default_font_size = 16
	for kind in ["Button", "OptionButton"]:
		for state in ["normal", "hover", "pressed", "disabled", "focus"]:
			var box := StyleBoxFlat.new()
			box.bg_color = Color("203741") if state == "normal" else Color("31505a")
			if state == "disabled":
				box.bg_color = Color("192b33")
			box.border_color = Color("b5d5cf") if state == "focus" else Color("395660")
			box.set_border_width_all(1)
			box.set_corner_radius_all(6)
			box.content_margin_left = 13
			box.content_margin_right = 13
			theme.set_stylebox(state, kind, box)
	margin.theme = theme
	var root := VBoxContainer.new()
	root.add_theme_constant_override("separation", 10)
	margin.add_child(root)
	var header := HBoxContainer.new()
	root.add_child(header)
	var title := label("Corvale", 31)
	title.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	header.add_child(title)
	status = label("Connexion…", 15, Color("a5c5c5"))
	header.add_child(status)
	summary = label("En attente des données de simulation", 16)
	root.add_child(summary)
	var toolbar := HBoxContainer.new()
	toolbar.add_theme_constant_override("separation", 8)
	root.add_child(toolbar)
	pause = button(toolbar, "Démarrer", func(): command("pause"))
	var speeds := OptionButton.new()
	speeds.custom_minimum_size.y = 38
	for multiplier in [1, 2, 4]:
		speeds.add_item("×%s" % multiplier, multiplier)
	speeds.item_selected.connect(func(index: int): command("speed", speeds.get_item_id(index)))
	toolbar.add_child(speeds)
	for action in ["bulletin", "rumeur", "fermer_marche"]:
		var captions := {"bulletin": "Annoncer le bulletin", "rumeur": "Injecter la rumeur", "fermer_marche": "Fermer le marché"}
		commands[action] = button(toolbar, captions[action], command.bind(action))
	filter = OptionButton.new()
	filter.custom_minimum_size.y = 38
	for title_text in ["Tous les quartiers", "Quartier haut", "Quartier bas"]:
		filter.add_item(title_text)
	filter.item_selected.connect(func(_index: int): refresh_residents())
	toolbar.add_child(filter)
	feedback = label("", 14, Color("f2d098"))
	root.add_child(feedback)
	var content := HBoxContainer.new()
	content.size_flags_vertical = Control.SIZE_EXPAND_FILL
	content.add_theme_constant_override("separation", 18)
	root.add_child(content)
	var main := VBoxContainer.new()
	main.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	main.add_theme_constant_override("separation", 8)
	content.add_child(main)
	map_view = View.new()
	map_view.custom_minimum_size.y = 265
	map_view.size_flags_vertical = Control.SIZE_EXPAND_FILL
	map_view.picked.connect(select_resident)
	main.add_child(map_view)
	main.add_child(label("Cyan · message et relais    Violet · croyance    Corail · exposition    Pointillé · contact à risque", 13, Color("a8c3c7")))
	var chart_header := HBoxContainer.new()
	main.add_child(chart_header)
	var chart_title := label("Courbe épidémique", 19)
	chart_title.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	chart_header.add_child(chart_title)
	for key in View.STATES:
		chart_header.add_child(label(key, 15, View.STATES[key]))
	chart = View.new()
	chart.chart = true
	chart.custom_minimum_size.y = 175
	main.add_child(chart)
	var sidebar := VBoxContainer.new()
	sidebar.custom_minimum_size.x = 322
	sidebar.add_theme_constant_override("separation", 8)
	content.add_child(sidebar)
	sidebar.add_child(label("Inspecteur", 21))
	residents = OptionButton.new()
	residents.custom_minimum_size.y = 38
	residents.item_selected.connect(func(index: int): select_resident(str(residents.get_item_metadata(index))))
	sidebar.add_child(residents)
	inspector = RichTextLabel.new()
	inspector.custom_minimum_size.y = 220
	inspector.size_flags_vertical = Control.SIZE_EXPAND_FILL
	sidebar.add_child(inspector)
	sidebar.add_child(label("Événements récents", 18))
	activity = RichTextLabel.new()
	activity.custom_minimum_size.y = 140
	sidebar.add_child(activity)
	request = HTTPRequest.new()
	request.timeout = 4
	request.request_completed.connect(command_result)
	add_child(request)
	set_connection(false)

func connect_stream() -> void:
	socket = WebSocketPeer.new()
	socket.inbound_buffer_size = 1048576
	socket.connect_to_url(base.replace("https://", "wss://").replace("http://", "ws://") + "/stream")

func _process(delta: float) -> void:
	if status == null:
		return
	socket.poll()
	if socket.get_ready_state() == WebSocketPeer.STATE_OPEN:
		retry = 0.0
		while socket.get_available_packet_count() > 0:
			var packet: Variant = JSON.parse_string(socket.get_packet().get_string_from_utf8())
			if packet is Dictionary:
				receive_frame(packet)
	elif socket.get_ready_state() == WebSocketPeer.STATE_CLOSED:
		set_connection(false)
		retry += delta
		if retry >= 0.8:
			retry = 0.0
			connect_stream()

func receive_frame(packet: Dictionary) -> void:
	if packet.type == "snapshot":
		frame = packet
		refresh_residents()
	elif frame.is_empty() or packet.session != frame.session or packet.base_revision != frame.revision:
		socket.close()
		set_connection(false)
		return
	else:
		frame.agents.merge(packet.agents, true)
		frame.curve.resize(int(packet.curve_from))
		frame.curve.append_array(packet.curve)
		for key in packet:
			if key not in ["type", "agents", "curve", "curve_from"]:
				frame[key] = packet[key]
	refresh()

func set_connection(online: bool) -> void:
	status.text = ("Lecture enregistrée" if frame.mode == "replay" else "En direct") if online else "Flux déconnecté · reconnexion…"
	pause.disabled = not online or frame.get("finished", false)
	for action in commands:
		commands[action].disabled = not online or frame.get("finished", false) or action not in frame.get("allowed", []) or (action == "fermer_marche" and frame.get("market_closed", false))

func command(action: String, value: Variant = null) -> void:
	if not in_flight.is_empty() or socket.get_ready_state() != WebSocketPeer.STATE_OPEN:
		return
	var body := {"action": action, "value": value}
	var result := request.request(base + "/commands", ["Content-Type: application/json"], HTTPClient.METHOD_POST, JSON.stringify(body))
	if result == OK:
		in_flight = action
	else:
		feedback.text = "Connexion indisponible."

func command_result(result: int, code: int, _headers: PackedStringArray, body: PackedByteArray) -> void:
	if result == HTTPRequest.RESULT_SUCCESS and code == 200:
		feedback.text = "Intervention prévue au prochain pas." if in_flight in commands else ""
	else:
		var response: Variant = JSON.parse_string(body.get_string_from_utf8())
		feedback.text = str(response.get("detail", "Commande refusée.")) if response is Dictionary else "Connexion indisponible."
	in_flight = ""

func refresh_residents() -> void:
	if frame.is_empty():
		return
	var districts := ["", "quartier_haut", "quartier_bas"]
	map_view.district = districts[filter.selected]
	residents.clear()
	var ids: Array = frame.agents.keys()
	ids.sort()
	for id in ids:
		if map_view.district != "" and frame.agents[id].district != map_view.district:
			continue
		residents.add_item(id.replace("_", " "))
		residents.set_item_metadata(residents.item_count - 1, id)
	var found := false
	for i in range(residents.item_count):
		if residents.get_item_metadata(i) == selected:
			found = true
	if not found:
		selected = str(residents.get_item_metadata(0)) if residents.item_count else ""
	select_resident(selected)

func select_resident(agent_id: String) -> void:
	selected = agent_id
	for i in range(residents.item_count):
		if residents.get_item_metadata(i) == selected:
			residents.select(i)
			break
	refresh()

func refresh() -> void:
	if frame.is_empty():
		return
	set_connection(socket.get_ready_state() == WebSocketPeer.STATE_OPEN)
	pause.text = "Démarrer" if frame.paused else "Pause"
	var point: Dictionary = frame.curve.back()
	var tick := int(frame.tick)
	summary.text = "Jour %d · %02d h    |    %d habitants    |    S %d   E %d   I %d   R %d    |    Consensus %.0f %%" % [floori(tick / 24.0) + 1, tick % 24, frame.agents.size(), point.S, point.E, point.I, point.R, point.consensus * 100]
	if point.has("accuracy"):
		var emergence := "en attente"
		if point.emergence != null:
			emergence = "oui (J%d)" % point.emergence_day if point.emergence == 1 else "non"
		summary.text += "\nExactitude %.0f %%   Précautions %.0f %%   Émergence %s" % [point.accuracy * 100, point.precautions * 100, emergence]
		if point.district_gap != null:
			summary.text += "   Écart quartiers %.0f points" % (point.district_gap * 100)
	map_view.frame = frame
	map_view.selected = selected
	map_view.queue_redraw()
	chart.frame = frame
	chart.queue_redraw()
	if frame.agents.has(selected):
		var agent: Dictionary = frame.agents[selected]
		var conditions := {"S": "Susceptible", "E": "Exposé", "I": "Infectieux", "R": "Rétabli"}
		var text := "%s · Agent à règles\n%s · %s\n\nCause retenue   %s\nConfiance   %.0f %%\n" % [str(agent.profile).capitalize(), conditions[agent.state], str(agent.location).replace("_", " "), str(agent.beliefs.cause_presumee).replace("_", " "), agent.trust * 100]
		if agent.decision is Dictionary:
			text += "\nDernière décision   %s\n%s\n" % [agent.decision.action, agent.decision.reason]
		else:
			text += "\nPremière décision en attente.\n"
		text += "\nMessages reçus et sources\n"
		for memory in agent.memories:
			text += "%d h · %s\nSource : %s\n" % [memory.tick, memory.get("title", "Message reçu"), str(memory.source).replace("_", " ")]
		inspector.text = text
	var feed := ""
	var labels := {"message": "Message", "belief": "Croyance", "exposure": "Exposition", "command": "Intervention"}
	for event in frame.activity:
		feed += "%d h  %s · %s\n" % [event.tick, labels.get(event.kind, event.kind), str(event.get("source", event.get("agent", ""))).replace("_", " ")]
	activity.text = feed if feed != "" else "En attente des premiers événements."
