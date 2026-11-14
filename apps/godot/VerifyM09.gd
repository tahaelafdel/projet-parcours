extends SceneTree

func _initialize() -> void:
	call_deferred("verify")

func verify() -> void:
	var expected := int(OS.get_cmdline_user_args()[0])
	var app = load("res://Main.tscn").instantiate()
	root.add_child(app)
	for attempt in range(750):
		if not app.frame.is_empty():
			var point: Dictionary = app.frame.curve.back()
			if point.emergence != null:
				if int(point.emergence) != expected or point.consensus < 0.79 or point.lineage_through != 96:
					push_error("Résultat M09 incohérent")
					quit(1)
					return
				var label_text := "Émergence oui (J5)" if expected == 1 else "Émergence non"
				if label_text not in app.summary.text:
					push_error("Le HUD ne reflète pas le KPI")
					quit(1)
					return
				print("M09_GODOT_OK E=%d tick=%d lineage=%d" % [expected, point.tick, point.lineage_through])
				quit()
				return
		await create_timer(0.05).timeout
	push_error("Résultat M09 absent")
	quit(1)
