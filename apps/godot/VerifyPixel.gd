extends SceneTree
## godot --path apps/godot --script res://VerifyPixel.gd -- [launch|replay] [CAPTURE.png]
## Vérifie la partie en pixel art : ville, habitants, sélection, rumeur, horloge, mouvement.

var failed := false


func _initialize() -> void:
	verify.call_deferred()


func fail(message: String) -> void:
	push_error(message)
	failed = true
	quit(1)


func until(condition: Callable, seconds := 20.0) -> bool:
	var deadline := Time.get_ticks_msec() + int(seconds * 1000.0)
	while Time.get_ticks_msec() < deadline:
		if condition.call():
			return true
		await process_frame
	return false


func verify() -> void:
	var args := OS.get_cmdline_user_args()
	var mode := args[0] if not args.is_empty() else "launch"
	var capture := args[1] if args.size() > 1 else ""
	var session = root.get_node("Session")
	var reglages = root.get_node("Reglages")
	if mode == "menu":
		# Menu principal en pixel art : village animé, titre, boutons.
		var menu = load("res://game/Menu.tscn").instantiate()
		root.add_child(menu)
		await create_timer(2.2).timeout
		if not menu.pixel or menu.town.agents.size() == 0:
			fail("Menu pixel absent ou village vide")
			return
		if capture != "":
			var shot: Image = menu.get_viewport().get_texture().get_image()
			if shot == null or shot.save_png(capture) != OK:
				fail("Capture impossible")
				return
		print("PIXEL_MENU_OK agents=%d" % menu.town.agents.size())
		quit()
		return
	var options := {"mode": "live", "population": 40, "seed": 7301, "temporal": "sync", "models": false, "journal": false}
	if mode == "replay":
		options = {"mode": "replay", "replay": reglages.default_archive()}
	session.start(options)
	var game = load("res://pixel/PixelGame.tscn").instantiate()
	root.add_child(game)
	if not await until(func(): return not session.frame.is_empty() or session.last_error != "", 120.0):
		fail("Aucun état reçu")
		return
	if session.last_error != "":
		fail("Échec du lancement : " + session.last_error)
		return
	var expected: int = session.frame.agents.size()
	if not await until(func(): return game.town.agents.size() == expected):
		fail("Habitants pixel incomplets")
		return
	var places := 0
	for child in game.town.get_children():
		if child is Label:
			places += 1
	if places < 6:
		fail("Lieux publics manquants : %d" % places)
		return
	var missing := []
	for id in game.town.agents:
		var profile: String = game.town.agents[id].profile
		if game.town.agents[id].sprite.texture == null and not profile in missing:
			missing.append(profile)
	if not missing.is_empty():
		fail("Image absente pour : " + str(missing))
		return
	var ids: Array = session.frame.agents.keys()
	ids.sort()
	var target: String = ids[min(5, ids.size() - 1)]
	game.select_agent(target)
	await process_frame
	if not target.replace("_", " ") in game.hud.inspector.get_parsed_text():
		fail("Inspecteur non mis à jour")
		return
	if not game.town.agents[target].visual.is_selected:
		fail("Sélection pixel invisible")
		return
	var screen: Vector2 = game.get_viewport().get_canvas_transform() * (game.town.agents[target].node.global_position + Vector2(0, -26))
	if game.town.pick(screen) == "":
		fail("Sélection au clic impossible")
		return
	if not session.is_replay():
		if game.cards.cards.size() != 3:
			fail("Cartes d'intervention absentes")
			return
		if game.cards.cards["rumeur"].get_meta("disabled", true):
			fail("Carte rumeur indisponible")
			return
		game.cards.play("rumeur")
		if not await until(func(): return session.in_flight == ""):
			fail("Commande rumeur sans réponse")
			return
	session.command("pause")
	await until(func(): return session.in_flight == "")
	var start_tick := int(session.frame.tick)
	var start_positions := {}
	for id in game.town.agents:
		start_positions[id] = game.town.agents[id].node.position
	if not await until(func(): return int(session.frame.tick) >= start_tick + 6, 60.0):
		fail("L'horloge n'avance pas")
		return
	await create_timer(1.5).timeout
	var moved := 0
	for id in game.town.agents:
		if game.town.agents[id].node.position.distance_to(start_positions[id]) > 3.0:
			moved += 1
	if moved < expected / 4:
		fail("Habitants immobiles : %d sur %d ont bougé" % [moved, expected])
		return
	game.cards.open_hand()
	await create_timer(1.0).timeout
	if not game.cards.is_open:
		fail("La main de cartes ne s'ouvre pas")
		return
	if capture != "":
		await create_timer(0.3).timeout
		var image: Image = game.get_viewport().get_texture().get_image()
		if image == null or image.save_png(capture) != OK:
			fail("Capture impossible")
			return
	print("PIXEL_OK mode=%s agents=%d lieux=%d bougé=%d tick=%d" % [mode, expected, places, moved, int(session.frame.tick)])
	session.stop()
	quit()
