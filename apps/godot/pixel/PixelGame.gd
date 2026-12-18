extends Node2D
const Town := preload("res://pixel/PixelTown.gd")
const Rig := preload("res://pixel/PixelCamera.gd")
const Hud := preload("res://game/Hud.gd")
const PixelTheme := preload("res://pixel/PixelTheme.gd")
const Cards := preload("res://pixel/PixelCards.gd")
const Overlay := preload("res://pixel/PixelOverlay.gd")
const ACTION_NAMES := preload("res://game/Hud.gd").ACTION_NAMES
## Partie en pixel art : la scène de jeu, branchée sur la session (Session.gd).

const MENU_SCENE := "res://game/Menu.tscn"

var town: Town
var rig: Rig
var hud: Hud
var cards: Cards
var overlay: Overlay
var hover_clock := 0.0
var last_tick := -1
var tick_clock := 0.0
var tick_interval := 1.0
var map_size := -1
var end_shown := false


func _ready() -> void:
	town = Town.new()
	add_child(town)
	rig = Rig.new()
	add_child(rig)
	rig.clicked.connect(_on_click)
	var layer := CanvasLayer.new()
	add_child(layer)
	hud = Hud.new()
	layer.add_child(hud)
	hud.theme = PixelTheme.make()
	# Les interventions se jouent avec des cartes (touches 1, 2, 3) au lieu des boutons.
	for button in hud.commands.values():
		button.visible = false
		button.set_meta("cache", true)
	cards = Cards.new()
	layer.add_child(cards)
	overlay = Overlay.new()
	layer.add_child(overlay)
	overlay.layer_changed.connect(func(name: String):
		town.set_layer(name)
		overlay.set_legend(town.legend()))
	overlay.icons_toggled.connect(town.set_icons)
	overlay.set_legend(town.legend())
	hud.resident_chosen.connect(select_agent)
	hud.follow_requested.connect(follow_selected)
	hud.leave_requested.connect(leave)
	hud.pause_menu_toggled.connect(func(open: bool): rig.input_enabled = not open)
	hud.district.item_selected.connect(_on_district)
	Session.frame_received.connect(_on_frame)
	Session.connection_changed.connect(hud.set_online)
	Session.status_changed.connect(_on_status)
	Session.failed.connect(_on_failed)
	Session.command_finished.connect(_on_command)
	if Session.last_error != "":
		_on_failed(Session.last_error)
	elif not Session.frame.is_empty():
		_on_frame(Session.frame)
	else:
		hud.set_loading("Démarrage de la simulation…")


func _on_status(text: String) -> void:
	if Session.frame.is_empty():
		hud.set_loading(text)


func _on_command(ok: bool, message: String) -> void:
	if message != "":
		hud.show_toast(message if ok else "Refusé : " + message)


func _on_failed(message: String) -> void:
	hud.set_loading("La simulation n’a pas pu démarrer.", message, true)


func _on_frame(frame: Dictionary) -> void:
	if frame.map.locations.size() != map_size:
		map_size = frame.map.locations.size()
		town.build(frame.map)
		rig.frame_bounds(town.bounds)
		hud.set_loading("")
		if hud.selected == "":
			var ids: Array = frame.agents.keys()
			ids.sort()
			if not ids.is_empty():
				hud.select(ids[0])
	town.set_market(bool(frame.get("market_closed", false)))
	town.update_agents(frame.agents, frame.get("pulses", []))
	town.select(hud.selected)
	var tick := int(frame.tick)
	if tick != last_tick:
		if last_tick >= 0 and tick_clock > 0.05:
			tick_interval = clampf(tick_clock, 0.2, 4.0)
		tick_clock = 0.0
		last_tick = tick
	hud.update_frame(frame)
	cards.update_frame(frame)
	overlay.refresh_place(frame)
	if town.layer == "modeles":
		overlay.set_legend(town.legend())
	if frame.get("finished", false) and not end_shown:
		end_shown = true
		hud.show_end(frame)


func _process(delta: float) -> void:
	if Session.frame.is_empty():
		var log_text := Session.log_tail(6)
		if log_text != "" and Session.last_error == "":
			hud.loading_log.text = log_text
		return
	tick_clock += delta
	hover_clock += delta
	if hover_clock > 0.1:
		hover_clock = 0.0
		_hover()
	var paused: bool = Session.frame.get("paused", true) or Session.frame.get("finished", false)
	var fraction := 0.0 if paused else clampf(tick_clock / tick_interval, 0.0, 0.98)
	town.set_hour(float(int(Session.frame.tick) % 24) + fraction)


func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventKey and event.pressed and not event.echo:
		match event.keycode:
			KEY_ESCAPE:
				hud.toggle_pause_menu()
			KEY_F:
				follow_selected()
			KEY_H:
				hud.toggle_chrome()
				overlay.visible = not overlay.visible
				cards.visible = not cards.visible
			KEY_SPACE:
				if not hud.is_menu_open():
					Session.command("pause")


func _on_click(point: Vector2) -> void:
	var id := town.pick(point)
	if id != "":
		select_agent(id)
		return
	var place := town.pick_place(point)
	if place != "":
		overlay.show_place(place, Session.frame)


## Bulle au survol : nom, qui décide, action en cours.
func _hover() -> void:
	var mouse := get_viewport().get_mouse_position()
	var id := town.pick(mouse)
	if id == "" or not Session.frame.get("agents", {}).has(id):
		overlay.show_tooltip("", mouse)
		return
	var info: Dictionary = Session.frame.agents[id]
	var provider := str(info.get("provider", "rules"))
	var who := "règles" if provider == "rules" else Session.decider_label(provider)
	var action := str(info.get("action", "maintenir"))
	var text := "%s
%s · %s" % [id.replace("_", " "), ACTION_NAMES.get(action, action), who]
	if info.get("etendu", {}).get("masque", false):
		text += " · masqué"
	overlay.show_tooltip(text, mouse)


func select_agent(id: String) -> void:
	hud.select(id)
	town.select(id)


func follow_selected() -> void:
	if hud.selected != "":
		var id := hud.selected
		rig.follow_point(func(): return town.agent_position(id) + Vector2(0, -30))
		hud.show_toast("Suivi de %s · Origine pour revenir à la vue d’ensemble" % id.replace("_", " "))


func _on_district(index: int) -> void:
	town.district_filter = ["", "quartier_haut", "quartier_bas"][index]
	if not Session.frame.is_empty():
		town.update_agents(Session.frame.agents, [])


func leave() -> void:
	Session.stop()
	get_tree().change_scene_to_file(MENU_SCENE)
