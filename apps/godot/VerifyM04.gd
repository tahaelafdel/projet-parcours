extends SceneTree

func _initialize() -> void:
	call_deferred("verify")

func until(predicate: Callable) -> bool:
	for i in range(150):
		if predicate.call():
			return true
		await create_timer(0.05).timeout
	return false

func verify() -> void:
	var app = load("res://Main.tscn").instantiate()
	root.add_child(app)
	if not await until(func(): return not app.frame.is_empty()):
		fail("Snapshot absent")
		return
	if app.frame.agents.size() != 60:
		fail("Population incorrecte")
		return
	var id := "commercant_quartier_bas_01"
	app.select_resident(id)
	if not "Commercant" in app.inspector.text:
		fail("Inspecteur vide")
		return
	if app.frame.mode == "live":
		var start_consensus: float = app.frame.curve.back().consensus
		app.command("rumeur")
		if not await until(func(): return app.in_flight == "" and "prochain pas" in app.feedback.text):
			fail("Rumeur refusée")
			return
		app.command("pause")
		if not await until(func(): return app.frame.tick >= 9):
			fail("Horloge ou deltas bloqués")
			return
		if not "rumeur manuel" in app.inspector.text or not "Dernière décision" in app.inspector.text or app.frame.curve.back().consensus <= start_consensus:
			fail("Propagation ou inspection absente")
			return
		var before: int = app.frame.revision
		app.socket.close()
		if not await until(func(): return app.socket.get_ready_state() == WebSocketPeer.STATE_OPEN and app.frame.revision > before and app.frame.curve.size() == int(app.frame.tick) + 1):
			fail("Reconnexion ou courbe incohérente")
			return
	else:
		if not app.frame.allowed.is_empty():
			fail("Commandes permises en lecture")
			return
		app.command("pause")
		if not await until(func(): return app.frame.tick >= 9):
			fail("Lecture bloquée")
			return
		if not "rumeur manuel" in app.inspector.text or not "Dernière décision" in app.inspector.text:
			fail("Inspection enregistrée absente")
			return
	await process_frame
	var args := OS.get_cmdline_user_args()
	if not args.is_empty():
		# Attente bornée : une fenêtre non dessinée (masquée ou réduite) n'émet
		# jamais frame_post_draw et bloquait la vérification sans message.
		var drawn := [false]
		RenderingServer.frame_post_draw.connect(func(): drawn[0] = true, CONNECT_ONE_SHOT)
		if not await until(func(): return drawn[0]):
			fail("Rendu de la capture absent")
			return
		if root.get_texture().get_image().save_png(args[0]) != OK:
			fail("Écriture de la capture impossible")
			return
	print("M04_GODOT_OK mode=%s tick=%d revision=%d" % [app.frame.mode, app.frame.tick, app.frame.revision])
	quit()

func fail(message: String) -> void:
	push_error(message)
	quit(1)
