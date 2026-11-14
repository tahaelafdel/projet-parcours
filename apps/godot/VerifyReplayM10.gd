extends SceneTree

func _initialize() -> void:
	call_deferred("verify")

func verify() -> void:
	var app = load("res://Main.tscn").instantiate()
	root.add_child(app)
	for i in range(160):
		if not app.frame.is_empty():
			if app.frame.mode != "replay" or not app.frame.allowed.is_empty():
				break
			if app.frame.paused and app.frame.tick == 0:
				app.command("pause")
			if app.frame.tick >= 2 and app.frame.curve.size() == int(app.frame.tick) + 1:
				print("M10_GODOT_OK tick=%d" % app.frame.tick)
				quit()
				return
		await create_timer(0.05).timeout
	quit(1)
