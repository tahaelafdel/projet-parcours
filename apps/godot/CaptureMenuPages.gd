extends SceneTree
## Capture les pages du menu : godot --path apps/godot --script res://CaptureMenuPages.gd -- DOSSIER

func _initialize() -> void:
	call_deferred("go")

func shot(path: String) -> void:
	await create_timer(0.8).timeout
	var drawn := [false]
	RenderingServer.frame_post_draw.connect(func(): drawn[0] = true, CONNECT_ONE_SHOT)
	for i in range(100):
		if drawn[0]:
			break
		await create_timer(0.05).timeout
	root.get_texture().get_image().save_png(path)

func go() -> void:
	var folder := OS.get_cmdline_user_args()[0]
	var menu = load("res://game/Menu.tscn").instantiate()
	root.add_child(menu)
	await create_timer(1.5).timeout
	for page in ["new", "settings"]:
		if page == "settings":
			menu._open_settings()
		else:
			menu.show_page(page)
		await shot(folder.path_join("menu-%s.png" % page))
	var game = load("res://game/Game.tscn").instantiate()
	menu.queue_free()
	root.add_child(game)
	game.hud.set_loading("")
	game.hud.toggle_pause_menu(true)
	await shot(folder.path_join("pause.png"))
	print("PAGES_OK")
	quit()
