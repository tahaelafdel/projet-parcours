extends SceneTree
## Capture d'écran d'une scène : godot --path apps/godot --script res://Capture.gd -- SCENE SORTIE.png [SECONDES]

func _initialize() -> void:
	call_deferred("go")

func go() -> void:
	var args := OS.get_cmdline_user_args()
	var scene = load(args[0]).instantiate()
	root.add_child(scene)
	var seconds := float(args[2]) if args.size() > 2 else 3.0
	await create_timer(seconds).timeout
	var drawn := [false]
	RenderingServer.frame_post_draw.connect(func(): drawn[0] = true, CONNECT_ONE_SHOT)
	for i in range(100):
		if drawn[0]:
			break
		await create_timer(0.05).timeout
	var error := root.get_texture().get_image().save_png(args[1])
	print("CAPTURE ", error == OK)
	quit()
