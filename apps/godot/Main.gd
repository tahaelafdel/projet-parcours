extends Node

func _ready() -> void:
	if "--smoke" in OS.get_cmdline_user_args():
		print("FIEVRE_GRISE_GODOT_OK")
		get_tree().quit()
