extends SceneTree
## Vérifie le jeu (affichage pixel) de bout en bout.
## godot --path apps/godot --script res://VerifyJeu.gd -- [launch|connect] [CAPTURE.png]
## « launch » : le jeu lance lui-même la passerelle (Python et projet détectés,
## ou FIEVRE_PYTHON / FIEVRE_PROJET). « connect » : passerelle déjà lancée (FIEVRE_API_URL).

func _initialize() -> void:
	call_deferred("verify")


func until(predicate: Callable, seconds := 10.0) -> bool:
	var deadline := Time.get_ticks_msec() + int(seconds * 1000)
	while Time.get_ticks_msec() < deadline:
		if predicate.call():
			return true
		await create_timer(0.05).timeout
	return predicate.call()


func fail(message: String) -> void:
	push_error(message)
	var session = root.get_node("Session")
	session.stop()
	quit(1)


func verify() -> void:
	var args := OS.get_cmdline_user_args()
	var mode := args[0] if not args.is_empty() else "launch"
	var reglages = root.get_node("Reglages")
	var session = root.get_node("Session")
	# Paramètres : enregistrement et relecture dans un fichier de test.
	reglages.path = "user://reglages_verification.cfg"
	reglages.set_value("interface/echelle", 1.25)
	reglages.set_value("camera/sensibilite", 1.7)
	if reglages.save() != OK:
		fail("Paramètres non enregistrés")
		return
	reglages.values = reglages.DEFAULTS.duplicate()
	reglages.load_file()
	if absf(float(reglages.get_value("interface/echelle")) - 1.25) > 0.001 or absf(float(reglages.get_value("camera/sensibilite")) - 1.7) > 0.001:
		fail("Paramètres non relus")
		return
	reglages.values = reglages.DEFAULTS.duplicate()
	reglages.apply()
	# Menu principal.
	var menu = load("res://game/Menu.tscn").instantiate()
	root.add_child(menu)
	await process_frame
	for page in ["main", "new", "connect", "about", "settings"]:
		if not menu.pages.has(page):
			fail("Page de menu absente : " + page)
			return
	menu.show_page("new")
	menu.fields.population.value = 40
	menu.fields.seed.value = 7301
	if menu.town.agents.size() == 0:
		fail("Fond du menu vide")
		return
	# Lancement d'une partie.
	var options := {"mode": "live", "population": 40, "seed": 7301, "temporal": "sync", "models": false, "journal": false}
	# « complet » : Kafka, Phi-4 mini autonome, mémoire BGE-M3 et messages, ensemble.
	var duo := mode == "duo"
	if duo:
		mode = "openjev"
	var full := mode == "complet"
	if full:
		mode = "llm-phi4-mini"
	var model_mode := mode == "openjev" or mode.begins_with("llm-")
	var model_label := "openjev" if mode == "openjev" else mode.trim_prefix("llm-")
	var reason := "Maximum du score OpenJEV" if mode == "openjev" else "Choix du modèle " + model_label
	if model_mode:
		options["decider"] = model_label
		options["share"] = "part"
		if duo:
			options["writer"] = "gemma3-1b"
			model_label = "openjev+gemma3-1b"
	if mode == "kafka" or full:
		options["kafka"] = true
	if mode == "fin":
		options["population"] = 40
	if mode == "replay":
		options = {"mode": "replay", "replay": reglages.default_archive()}
	if mode == "connect":
		options = {"mode": "connect", "url": OS.get_environment("FIEVRE_API_URL") if OS.has_environment("FIEVRE_API_URL") else "http://127.0.0.1:8765"}
	session.start(options)
	menu.queue_free()
	var game = load("res://pixel/PixelGame.tscn").instantiate()
	root.add_child(game)
	if not await until(func(): return not session.frame.is_empty() or session.last_error != "", 240.0):
		fail("Aucun état reçu")
		return
	if session.last_error != "":
		fail("Échec du lancement : " + session.last_error)
		return
	var expected: int = session.frame.agents.size()
	if (mode in ["launch", "kafka", "fin"] or model_mode) and expected != 40:
		fail("Population demandée non appliquée : %d" % expected)
		return
	if not await until(func(): return game.town.agents.size() == expected):
		fail("Habitants incomplets")
		return
	var buildings := 0
	for child in game.town.get_children():
		if child is Label:
			buildings += 1
	if buildings < 6:
		fail("Lieux publics manquants")
		return
	# Sélection d'un habitant par un clic à l'écran, sinon par la liste.
	var ids: Array = session.frame.agents.keys()
	ids.sort()
	var target: String = ids[min(5, ids.size() - 1)]
	game.select_agent(target)
	await process_frame
	if not target.replace("_", " ") in game.hud.inspector.get_parsed_text():
		fail("Inspecteur non mis à jour")
		return
	if not game.town.agents[target].visual.is_selected:
		fail("Sélection invisible")
		return
	# Intervention, démarrage de l'horloge et avancée du temps.
	if session.is_replay() == false:
		if not session.command("rumeur"):
			fail("Commande rumeur non envoyée")
			return
		if not await until(func(): return session.in_flight == ""):
			fail("Commande rumeur sans réponse")
			return
	session.command("pause")
	await until(func(): return session.in_flight == "")
	var start_tick := int(session.frame.tick)
	if not await until(func(): return int(session.frame.tick) >= start_tick + 3, 30.0):
		fail("L'horloge n'avance pas")
		return
	if mode == "kafka":
		# Les indicateurs affichés doivent venir de la projection Kafka.
		if not await until(func(): return not session.kafka_metric.is_empty() and int(session.kafka_metric.tick) >= start_tick + 2, 40.0):
			fail("Aucun indicateur reçu depuis Kafka")
			return
		if not session.frame.has("kafka") or int(session.frame.kafka.projected) < 50:
			fail("Événements non projetés depuis Kafka")
			return
		if not "lus depuis Kafka" in game.hud.top_run.text:
			fail("Barre d'état non alimentée par Kafka")
			return
		print("KAFKA_OK projetes=%d decalage_ms=%s consensus=%s" % [int(session.frame.kafka.projected), str(session.frame.kafka.lag_ms), str(session.kafka_metric.get("consensus"))])
	if mode == "fin":
		# Partie complète à vitesse maximale : l'écran de bilan doit apparaître.
		session.command("speed", 4)
		if not await until(func(): return session.frame.get("finished", false), 240.0):
			fail("La partie n'atteint pas sa fin (pas %d)" % int(session.frame.tick))
			return
		await process_frame
		if not game.hud.end_layer.visible or not "Infections cumulées" in game.hud.end_text.get_parsed_text():
			fail("Écran de fin absent")
			return
		print("FIN_OK tick=%d %s" % [int(session.frame.tick), game.hud.end_text.get_parsed_text().replace("
", " | ")])
		session.stop()
		quit()
		return
	# Menu pause : la simulation s'arrête puis reprend.
	game.hud.toggle_pause_menu(true)
	if not await until(func(): return session.frame.get("paused", false)):
		fail("Le menu pause n'arrête pas la simulation")
		return
	if game.rig.input_enabled:
		fail("Caméra active sous le menu pause")
		return
	game.hud.toggle_pause_menu(false)
	if not await until(func(): return not session.frame.get("paused", true)):
		fail("La simulation ne reprend pas")
		return
	if model_mode:
		# Le modèle décide réellement : au moins une décision appliquée porte sa raison.
		var assigned := []
		for id in session.frame.agents:
			if session.frame.agents[id].get("provider") == model_label:
				assigned.append(id)
		if assigned.size() != 12:
			fail("Habitants confiés au modèle attendus : 12, obtenus %d" % assigned.size())
			return
		session.command("speed", 4)
		var decided := func():
			for id in assigned:
				var decision = session.frame.agents[id].get("decision")
				if decision is Dictionary and decision.has("choix"):
					return true
			return false
		if not await until(decided, 120.0):
			fail("Aucune décision du modèle appliquée")
			return
		await process_frame
		if not game.town.agents[assigned[0]].visual.model_marker:
			fail("Repère OpenJEV invisible")
			return
		var count := 0
		for id in assigned:
			var decision = session.frame.agents[id].get("decision")
			# Une décision de modèle appliquée porte ses choix autonomes validés.
			if decision is Dictionary and decision.has("choix"):
				count += 1
		print("MODEL_DECISIONS %s %d/%d tick=%d" % [model_label, count, assigned.size(), int(session.frame.tick)])
		var _reason := reason
		if duo:
			var reasons := 0
			var by_openjev := 0
			for id in assigned:
				var d = session.frame.agents[id].get("decision")
				if d is Dictionary and d.has("choix"):
					by_openjev += 1
					reasons += int(str(d.get("reason", "")) != "Maximum du score OpenJEV")
			if reasons == 0:
				fail("Aucune raison rédigée par le modèle local")
				return
			print("DUO_OK decisions=%d raisons_redigees=%d" % [by_openjev, reasons])
		if full:
			# Toutes les briques actives dans la même partie, d'après la passerelle.
			var sy: Dictionary = session.frame.get("systems", {})
			if not sy.get("kafka", false) or not str(sy.get("memoire", "")).begins_with("bge"):
				fail("Systèmes incomplets : %s" % str(sy))
				return
			if not await until(func(): return not session.kafka_metric.is_empty() and int(session.frame.kafka.projected) > 200, 40.0):
				fail("Indicateurs absents de la projection Kafka")
				return
			var consulted := 0
			var written := 0
			for id in assigned:
				var choice: Dictionary = session.frame.agents[id].get("decision", {}).get("choix", {}) if session.frame.agents[id].get("decision") is Dictionary else {}
				consulted += int(choice.has("souvenirs_consultes"))
				written += int(choice.has("message"))
			if consulted == 0:
				fail("Aucun souvenir consulté (RAG) dans les décisions du modèle")
				return
			if not "Kafka actif · mémoire BGE-M3" in game.hud.top_run.text:
				fail("Barre d'état sans les systèmes actifs")
				return
			print("COMPLET_OK kafka_projetes=%d decalage_ms=%s rag=%d/%d messages=%d memoire=%s" % [int(session.frame.kafka.projected), str(session.frame.kafka.lag_ms), consulted, assigned.size(), written, str(sy.memoire)])
		game.select_agent(assigned[0])
		await process_frame
		if not "Décidé par" in game.hud.inspector.get_parsed_text():
			fail("Inspecteur sans mention du modèle")
			return
	if not model_mode:
		game.follow_selected()
	await create_timer(1.0).timeout
	if args.size() > 2:
		# Capture en vue d'ensemble à une heure donnée (ex. 11 pour le plein jour).
		session.command("speed", 4)
		await until(func(): return session.in_flight == "")
		var wanted := int(args[2])
		await until(func(): return int(session.frame.tick) >= wanted, 60.0)
		session.command("pause")
		game.rig.reset_view()
		game.rig.goal_zoom *= 1.3
		await create_timer(2.5).timeout
	if args.size() > 1:
		var drawn := [false]
		RenderingServer.frame_post_draw.connect(func(): drawn[0] = true, CONNECT_ONE_SHOT)
		if await until(func(): return drawn[0], 5.0):
			root.get_texture().get_image().save_png(args[1])
	print("JEU_OK mode=%s agents=%d tick=%d" % [mode, expected, int(session.frame.tick)])
	session.stop()
	DirAccess.remove_absolute(ProjectSettings.globalize_path("user://reglages_verification.cfg"))
	quit()
