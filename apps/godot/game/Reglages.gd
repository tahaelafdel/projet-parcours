extends Node
## Réglages persistants du jeu, chargés au démarrage (autoload « Reglages »).

signal changed

const PATH := "user://reglages.cfg"
const DEFAULTS := {
	"graphismes/pixel": false,
	"graphismes/plein_ecran": false,
	"graphismes/vsync": true,
	"graphismes/anticrenelage": 2,
	"graphismes/ombres": true,
	"graphismes/echelle_rendu": 1.0,
	"graphismes/fps_max": 0,
	"interface/echelle": 1.0,
	"interface/etiquettes": true,
	"interface/liens": true,
	"interface/aide": true,
	"camera/sensibilite": 1.0,
	"camera/zoom_inverse": false,
	"camera/cinematique": false,
	"simulation/python": "",
	"simulation/projet": "",
	"simulation/port": 8765,
	"simulation/archive": "",
	"openjev/dossier": "",
	"modeles/llamacpp": "",
	"modeles/dossier": "",
	"modeles/embeddings": "",
}

var values := DEFAULTS.duplicate()
var path := PATH


func _ready() -> void:
	load_file()
	apply()


func get_value(key: String) -> Variant:
	return values.get(key, DEFAULTS.get(key))


func set_value(key: String, value: Variant) -> void:
	values[key] = value


func load_file() -> void:
	values = DEFAULTS.duplicate()
	var file := ConfigFile.new()
	if file.load(path) != OK:
		return
	for key in DEFAULTS:
		var parts: PackedStringArray = key.split("/")
		if file.has_section_key(parts[0], parts[1]):
			values[key] = file.get_value(parts[0], parts[1])


func save() -> Error:
	var file := ConfigFile.new()
	for key in values:
		var parts: PackedStringArray = key.split("/")
		file.set_value(parts[0], parts[1], values[key])
	return file.save(path)


func apply() -> void:
	var root := get_tree().root
	if DisplayServer.get_name() != "headless":
		var fullscreen: bool = get_value("graphismes/plein_ecran")
		var mode := DisplayServer.WINDOW_MODE_FULLSCREEN if fullscreen else DisplayServer.WINDOW_MODE_WINDOWED
		if DisplayServer.window_get_mode() != mode:
			DisplayServer.window_set_mode(mode)
		DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_ENABLED if get_value("graphismes/vsync") else DisplayServer.VSYNC_DISABLED)
	var msaa: int = get_value("graphismes/anticrenelage")
	root.msaa_3d = [Viewport.MSAA_DISABLED, Viewport.MSAA_2X, Viewport.MSAA_4X, Viewport.MSAA_8X][clampi(int(log(maxf(msaa, 1)) / log(2)), 0, 3)] if msaa > 1 else Viewport.MSAA_DISABLED
	root.scaling_3d_scale = clampf(float(get_value("graphismes/echelle_rendu")), 0.5, 1.0)
	Engine.max_fps = int(get_value("graphismes/fps_max"))
	root.content_scale_factor = clampf(float(get_value("interface/echelle")), 0.75, 1.5)
	changed.emit()


func project_root() -> String:
	var configured: String = get_value("simulation/projet")
	if configured != "":
		return configured
	if OS.has_environment("FIEVRE_PROJET"):
		return OS.get_environment("FIEVRE_PROJET")
	return ProjectSettings.globalize_path("res://").path_join("../..").simplify_path()


func python_path() -> String:
	var configured: String = get_value("simulation/python")
	if configured != "":
		return configured
	if OS.has_environment("FIEVRE_PYTHON"):
		return OS.get_environment("FIEVRE_PYTHON")
	var venv := project_root().path_join(".venv/Scripts/python.exe" if OS.get_name() == "Windows" else ".venv/bin/python")
	return venv if FileAccess.file_exists(venv) else ("python" if OS.get_name() == "Windows" else "python3")


func default_archive() -> String:
	var configured: String = get_value("simulation/archive")
	if configured != "":
		return configured
	return project_root().path_join("data/replays/Corvale_M10.jsonl").simplify_path()


## Dossier contenant openjev-src, openjev-venv et openjev-checkpoint-local.
func openjev_folder() -> String:
	var configured: String = get_value("openjev/dossier")
	if configured != "":
		return configured
	if OS.has_environment("FIEVRE_OPENJEV"):
		return OS.get_environment("FIEVRE_OPENJEV")
	return project_root().path_join("../../work").simplify_path()


func openjev_ready_on_disk() -> bool:
	var folder := openjev_folder()
	return DirAccess.dir_exists_absolute(folder.path_join("openjev-src")) and DirAccess.dir_exists_absolute(folder.path_join("openjev-checkpoint-local"))


## Serveur llama.cpp avec CUDA pour les modèles génératifs sur GPU.
func llamacpp_runner() -> String:
	var configured: String = get_value("modeles/llamacpp")
	if configured != "":
		return configured
	var exe := "llama-server.exe" if OS.get_name() == "Windows" else "llama-server"
	return openjev_folder().path_join("llamacpp-cuda").path_join(exe)


## Dossier des fichiers GGUF.
func models_folder() -> String:
	var configured: String = get_value("modeles/dossier")
	if configured != "":
		return configured
	return openjev_folder().path_join("m00-models")


## Modèle d'embeddings GGUF (BGE-M3) pour la recherche mémoire.
func embeddings_model() -> String:
	var configured: String = get_value("modeles/embeddings")
	if configured != "":
		return configured
	return openjev_folder().path_join("embeddings/bge-m3-q8_0.gguf")
