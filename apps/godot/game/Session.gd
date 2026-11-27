extends Node
## Partie en cours (autoload « Session ») : lance la passerelle Python,
## reçoit les états par WebSocket et envoie les interventions.
## Reste inactive tant que start() n'est pas appelée.

signal frame_received(frame: Dictionary)
signal connection_changed(online: bool)
signal status_changed(text: String)
signal command_finished(ok: bool, message: String)
signal failed(message: String)

const START_TIMEOUT := 90.0
## Modèles génératifs servis sur GPU (miroir de configs/models/gpu.yaml).
## « vram » : mémoire vidéo nette mesurée (Mio, docs/modeles_gpu.md et panel réel).
const MODELS := {
	"gemma3-1b": {"nom": "Gemma 3 1B", "fichier": "gemma3-1b.gguf", "port": 18901, "vram": 920},
	"llama3.2-3b": {"nom": "Llama 3.2 3B", "fichier": "llama3.2-3b.gguf", "port": 18902, "vram": 2500},
	"phi4-mini": {"nom": "Phi-4 mini", "fichier": "phi4-mini.gguf", "port": 18903, "vram": 3050},
	"qwen3-4b": {"nom": "Qwen3 4B", "fichier": "qwen3-4b.gguf", "port": 18904, "vram": 3300},
	"gemma3-4b": {"nom": "Gemma 3 4B", "fichier": "gemma3-4b.gguf", "port": 18905, "vram": 3350},
}
const OPENJEV_VRAM := 4320
const EMBED_VRAM := 600

var options := {}
var frame := {}
var base := ""
var pid := -1
var socket: WebSocketPeer
var request: HTTPRequest
var in_flight := ""
var queued: Array = []
var online := false
var last_error := ""
var active := false
var waited := 0.0
var retry := 0.0
var log_lines: PackedStringArray = []
var pipes: Array = []
var openjev_pid := -1
var model_pid := -1
## Tous les serveurs de modèles lancés (panel de plusieurs modèles).
var model_pids: Array = []
## Serveurs à démarrer avant la passerelle (OpenJEV, puis le modèle rédacteur).
var services: Array = []
const KAFKA_PORT := 19092
var kafka_wait := -1.0
var kpi_socket: WebSocketPeer
var kafka_metric := {}
var embed_pid := -1
const EMBED_PORT := 18910
var health_url := ""
var decider_name := ""
var phase := ""
var phase_wait := 0.0
var poll_clock := 0.0
var health: HTTPRequest
var health_busy := false
var gateway_port := 0


func _ready() -> void:
	request = HTTPRequest.new()
	request.timeout = 5
	request.request_completed.connect(_on_command_result)
	add_child(request)
	health = HTTPRequest.new()
	health.timeout = 2
	health.request_completed.connect(_on_health)
	add_child(health)
	get_tree().auto_accept_quit = false


func _notification(what: int) -> void:
	if what == NOTIFICATION_WM_CLOSE_REQUEST:
		stop()
		get_tree().quit()
	elif what == NOTIFICATION_PREDELETE:
		stop()


## options : mode ("live", "replay" ou "connect"), population, seed,
## temporal ("sync" ou "async"), decider ("rules", "openjev", "gemma_pilot" ou un
## modèle de MODELS), share ("part" : 30 %, "all" : tous), journal (bool), replay, url.
func start(new_options: Dictionary) -> void:
	stop()
	options = new_options.duplicate()
	_normalize_decider()
	frame = {}
	log_lines = []
	last_error = ""
	waited = 0.0
	active = true
	kafka_metric = {}
	if options.get("mode", "live") == "live" and options.get("kafka", false) and not _port_busy(KAFKA_PORT):
		# Kafka d'abord : le conteneur du projet est démarré avec Docker.
		var compose := Reglages.project_root().path_join("compose.yaml")
		var result := OS.execute_with_pipe("docker", PackedStringArray(["compose", "-f", compose, "up", "-d", "--wait", "kafka"]), false)
		if result.is_empty() or int(result.get("pid", -1)) <= 0:
			_fail("Docker est introuvable : Kafka ne peut pas démarrer. Lancez Docker Desktop ou décochez Kafka.")
			return
		pipes.append_array([result.get("stdio"), result.get("stderr")])
		kafka_wait = 0.0
		status_changed.emit("Démarrage de Kafka avec Docker…")
		return
	_start_services()


func _start_services() -> void:
	var mode: String = options.get("mode", "live")
	if mode == "connect":
		base = str(options.get("url", "http://127.0.0.1:8765")).trim_suffix("/")
		status_changed.emit("Connexion à %s…" % base)
	else:
		var port := _free_port(int(Reglages.get_value("simulation/port")))
		base = "http://127.0.0.1:%d" % port
		var decider := str(options.get("decider", "rules"))
		var panel: Array = options.get("panel", [])
		if mode == "live" and decider == "panel" and not panel.is_empty():
			# Panel : OpenJEV (s'il décide l'action), puis chaque modèle rédacteur.
			gateway_port = port
			services = ["openjev"] if options.get("openjev", true) else []
			for entry in panel:
				services.append(str(entry.model))
			_launch_embeddings()
			_next_service()
			return
		if mode == "live" and (decider == "openjev" or MODELS.has(decider)):
			# Les modèles d'abord : la passerelle ne démarre qu'une fois chargés.
			gateway_port = port
			services = [decider]
			var writer := str(options.get("writer", ""))
			if decider == "openjev" and MODELS.has(writer):
				services.append(writer)
			_launch_embeddings()
			_next_service()
			return
		if not _launch(port):
			return
	_connect_stream()


func _next_service() -> void:
	decider_name = str(services.pop_front())
	health_url = "http://127.0.0.1:%d/health" % (8791 if decider_name == "openjev" else int(MODELS[decider_name].port))
	phase = "probe"
	phase_wait = 0.0
	poll_clock = 1.0
	status_changed.emit("Recherche du serveur %s…" % decider_label(decider_name))


## Compatibilité avec l'ancienne option « decisions ».
func _normalize_decider() -> void:
	if options.has("decider"):
		return
	var old := str(options.get("decisions", "gemma_pilot" if options.get("models", false) else "rules"))
	match old:
		"openjev_part":
			options.decider = "openjev"
			options.share = "part"
		"openjev_all":
			options.decider = "openjev"
			options.share = "all"
		"gemma":
			options.decider = "gemma_pilot"
		_:
			options.decider = old


## Mémoire vidéo estimée d'un panel (Mio) : OpenJEV, BGE-M3 et rédacteurs.
func panel_vram(panel: Array, with_openjev: bool) -> int:
	var total := EMBED_VRAM + (OPENJEV_VRAM if with_openjev else 0)
	for entry in panel:
		total += int(MODELS.get(str(entry.model), {}).get("vram", 0))
	return total


func decider_label(name: String) -> String:
	if name.begins_with("openjev+"):
		return "OpenJEV 2B (action) + %s (rédaction)" % decider_label(name.trim_prefix("openjev+"))
	if name == "openjev":
		return "OpenJEV 2B"
	return str(MODELS[name].nom) if MODELS.has(name) else name


## BGE-M3 sur le GPU pour la recherche mémoire des habitants décidés par un modèle.
## Sans fichier ou si le lancement échoue, la passerelle garde la recherche lexicale.
func _launch_embeddings() -> void:
	var runner := Reglages.llamacpp_runner()
	var file := Reglages.embeddings_model()
	if not FileAccess.file_exists(runner) or not FileAccess.file_exists(file):
		return
	var args := PackedStringArray(["-m", file, "--embedding", "--pooling", "cls", "-ngl", "99", "-c", "4096", "-ub", "4096", "-b", "4096", "--host", "127.0.0.1", "--port", str(EMBED_PORT)])
	var result := OS.execute_with_pipe(runner, args, false)
	if not result.is_empty() and int(result.get("pid", -1)) > 0:
		embed_pid = int(result.pid)
		pipes.append_array([result.get("stdio"), result.get("stderr")])


func _launch_model(name: String) -> bool:
	var runner := Reglages.llamacpp_runner()
	var file := Reglages.models_folder().path_join(str(MODELS[name].fichier))
	if not FileAccess.file_exists(runner) or not FileAccess.file_exists(file):
		_fail("Modèle ou llama.cpp introuvable : %s · %s. Réglez les chemins dans Paramètres › Simulation." % [runner, file])
		return false
	var args := PackedStringArray(["-m", file, "-ngl", "99", "-c", "2048", "-np", "1", "--host", "127.0.0.1", "--port", str(int(MODELS[name].port))])
	if str(options.get("decider", "")) == "panel":
		# Plusieurs modèles : llama.cpp place sur le GPU ce qui tient encore,
		# le reste sur le processeur (plus lent).
		args = PackedStringArray(["-m", file, "--fit", "on", "-c", "2048", "-np", "1", "--host", "127.0.0.1", "--port", str(int(MODELS[name].port))])
	var result := OS.execute_with_pipe(runner, args, false)
	if result.is_empty() or int(result.get("pid", -1)) <= 0:
		_fail("Impossible de lancer %s." % runner)
		return false
	model_pid = int(result.pid)
	model_pids.append(model_pid)
	pipes.append_array([result.get("stdio"), result.get("stderr")])
	status_changed.emit("Chargement de %s sur le GPU…" % decider_label(name))
	return true


func _launch_openjev() -> bool:
	var folder := Reglages.openjev_folder()
	var source := folder.path_join("openjev-src")
	var checkpoint := folder.path_join("openjev-checkpoint-local")
	var python := folder.path_join("openjev-venv/Scripts/python.exe" if OS.get_name() == "Windows" else "openjev-venv/bin/python")
	if not DirAccess.dir_exists_absolute(source) or not FileAccess.file_exists(python):
		_fail("OpenJEV introuvable dans %s. Réglez le dossier dans Paramètres › Simulation, ou choisissez les règles." % folder)
		return false
	var args := ["-m", "jev.server", "--checkpoint", checkpoint, "--device", "cuda:0", "--max-length", "4096", "--batch-size", "1", "--no-prefix-cache"]
	var result: Dictionary
	if OS.get_name() == "Windows":
		var line := "cd /d \"%s\" && \"%s\" %s" % [source, python, " ".join(_quoted(PackedStringArray(args)))]
		result = OS.execute_with_pipe("cmd.exe", PackedStringArray(["/c", line]), false)
	else:
		var line := "cd '%s' && exec '%s' %s" % [source, python, " ".join(_quoted(PackedStringArray(args)))]
		result = OS.execute_with_pipe("/bin/sh", PackedStringArray(["-c", line]), false)
	if result.is_empty() or int(result.get("pid", -1)) <= 0:
		_fail("Impossible de lancer OpenJEV avec %s." % python)
		return false
	openjev_pid = int(result.pid)
	pipes.append_array([result.get("stdio"), result.get("stderr")])
	status_changed.emit("Chargement d’OpenJEV 2B sur le GPU… (environ 30 s)")
	return true


func _on_health(result: int, code: int, _headers: PackedStringArray, body: PackedByteArray) -> void:
	health_busy = false
	if phase == "":
		return
	var text := body.get_string_from_utf8()
	var ready := result == HTTPRequest.RESULT_SUCCESS and code == 200 and (text.contains("ready") or text.contains("ok"))
	if ready:
		phase = ""
		if not services.is_empty():
			_next_service()
			return
		status_changed.emit("%s prêt. Démarrage de la simulation…" % decider_label(decider_name))
		if _launch(gateway_port):
			_connect_stream()
	elif phase == "probe":
		phase = "loading"
		if decider_name == "openjev":
			_launch_openjev()
		else:
			_launch_model(decider_name)


func stop() -> void:
	active = false
	kafka_wait = -1.0
	if kpi_socket:
		kpi_socket.close()
		kpi_socket = null
	phase = ""
	if openjev_pid > 0:
		_kill(openjev_pid)
	openjev_pid = -1
	if model_pid > 0 and not model_pids.has(model_pid):
		_kill(model_pid)
	for process in model_pids:
		_kill(int(process))
	model_pids = []
	model_pid = -1
	services = []
	if embed_pid > 0:
		_kill(embed_pid)
	embed_pid = -1
	queued = []
	in_flight = ""
	if socket:
		socket.close()
		socket = null
	if pid > 0:
		_kill(pid)
	pid = -1
	pipes = []
	_set_online(false)


func _kill(process: int) -> void:
	if OS.get_name() == "Windows":
		OS.execute("taskkill", PackedStringArray(["/PID", str(process), "/T", "/F"]))
	elif OS.is_process_running(process):
		OS.kill(process)


func is_replay() -> bool:
	return frame.get("mode", "") == "replay"


func command(action: String, value: Variant = null) -> bool:
	if not online:
		return false
	if not in_flight.is_empty():
		# Une commande attend sa réponse : la suivante est mise en file, pas perdue.
		if queued.size() < 8:
			queued.append([action, value])
			return true
		return false
	return _send(action, value)


func _send(action: String, value: Variant) -> bool:
	var body := {"action": action, "value": value}
	if request.request(base + "/commands", ["Content-Type: application/json"], HTTPClient.METHOD_POST, JSON.stringify(body)) != OK:
		command_finished.emit(false, "Connexion indisponible.")
		return false
	in_flight = action
	return true


func _launch(port: int) -> bool:
	var root := Reglages.project_root()
	if not DirAccess.dir_exists_absolute(root.path_join("backend")):
		_fail("Dossier du projet introuvable : %s\nRéglez-le dans Paramètres › Simulation." % root)
		return false
	var args := PackedStringArray(["-B", "-m", "backend.api", "--port", str(port)])
	if options.get("mode") == "replay":
		args.append_array(["--replay", str(options.get("replay", ""))])
	else:
		args.append_array(["--population", str(int(options.get("population", 60))), "--seed", str(int(options.get("seed", 4207))), "--mode", str(options.get("temporal", "sync"))])
		var decider := str(options.get("decider", "rules"))
		if options.get("scenario", "classique") == "etendu":
			args.append_array(["--config", "configs/runs/etendu.yaml"])
		var share := 0 if options.get("share", "part") == "all" else maxi(1, roundi(int(options.get("population", 60)) * 0.3))
		if embed_pid > 0:
			args.append_array(["--embeddings", "http://127.0.0.1:%d" % EMBED_PORT])
		if decider == "panel":
			var parts := PackedStringArray()
			for entry in options.get("panel", []):
				parts.append("%s:%d" % [str(entry.model), int(entry.share)])
			args.append_array(["--panel", ",".join(parts)])
			if options.get("openjev", true):
				args.append_array(["--openjev", "open-jev"])
		elif decider == "gemma_pilot":
			args.append("--local-models")
		elif decider == "openjev":
			args.append_array(["--openjev", "open-jev", "--openjev-agents", str(share)])
			if MODELS.has(str(options.get("writer", ""))):
				args.append_array(["--llm", str(options.writer)])
		elif MODELS.has(decider):
			args.append_array(["--llm", decider, "--openjev-agents", str(share)])
		if options.get("kafka", false):
			args.append_array(["--kafka", "127.0.0.1:%d" % KAFKA_PORT])
		if options.get("journal", false):
			var stamp := Time.get_datetime_string_from_system().replace(":", "-")
			args.append_array(["--journal", "results/parties/partie-%s.jsonl" % stamp])
	var python := Reglages.python_path()
	var result: Dictionary
	if OS.get_name() == "Windows":
		var line := "cd /d \"%s\" && \"%s\" %s" % [root, python, " ".join(_quoted(args))]
		result = OS.execute_with_pipe("cmd.exe", PackedStringArray(["/c", line]), false)
	else:
		var line := "cd '%s' && exec '%s' %s" % [root, python, " ".join(_quoted(args))]
		result = OS.execute_with_pipe("/bin/sh", PackedStringArray(["-c", line]), false)
	if result.is_empty() or int(result.get("pid", -1)) <= 0:
		_fail("Impossible de lancer la passerelle avec %s." % python)
		return false
	pid = int(result.pid)
	pipes.append_array([result.get("stdio"), result.get("stderr")])
	status_changed.emit("Démarrage de la simulation…")
	return true


func _quoted(args: PackedStringArray) -> PackedStringArray:
	var out := PackedStringArray()
	for arg in args:
		out.append("\"%s\"" % arg if " " in arg else arg)
	return out


func _port_busy(port: int) -> bool:
	var probe := StreamPeerTCP.new()
	if probe.connect_to_host("127.0.0.1", port) != OK:
		return false
	var deadline := Time.get_ticks_msec() + 250
	while Time.get_ticks_msec() < deadline:
		probe.poll()
		if probe.get_status() != StreamPeerTCP.STATUS_CONNECTING:
			break
		OS.delay_msec(10)
	var busy := probe.get_status() == StreamPeerTCP.STATUS_CONNECTED
	probe.disconnect_from_host()
	return busy


func _free_port(start_port: int) -> int:
	for port in range(start_port, start_port + 20):
		if not _port_busy(port):
			return port
	return start_port


func _connect_stream() -> void:
	socket = WebSocketPeer.new()
	socket.inbound_buffer_size = 4194304
	socket.connect_to_url(base.replace("https://", "wss://").replace("http://", "ws://") + "/stream")


func _process(delta: float) -> void:
	if not active:
		return
	_read_logs()
	if kafka_wait >= 0.0:
		kafka_wait += delta
		poll_clock += delta
		if poll_clock >= 1.5:
			poll_clock = 0.0
			if _port_busy(KAFKA_PORT):
				kafka_wait = -1.0
				_start_services()
			elif kafka_wait > 150.0:
				kafka_wait = -1.0
				_fail("Kafka n'a pas démarré après 150 s. Vérifiez que Docker Desktop est lancé.")
		return
	_poll_kpi()
	if phase != "":
		phase_wait += delta
		poll_clock += delta
		if (openjev_pid > 0 and not OS.is_process_running(openjev_pid)) or (model_pid > 0 and not OS.is_process_running(model_pid)):
			_fail("Le serveur %s s'est arrêté au démarrage." % decider_label(decider_name))
			return
		if phase_wait > 240.0:
			_fail("%s n'est pas prêt après 4 minutes." % decider_label(decider_name))
			return
		if poll_clock >= 1.0 and not health_busy:
			poll_clock = 0.0
			health_busy = health.request(health_url) == OK
		return
	if pid > 0 and not OS.is_process_running(pid) and frame.is_empty():
		_fail("La passerelle s'est arrêtée au démarrage.")
		return
	if socket == null:
		return
	socket.poll()
	var state := socket.get_ready_state()
	if state == WebSocketPeer.STATE_OPEN:
		retry = 0.0
		var budget := 64
		while socket.get_ready_state() == WebSocketPeer.STATE_OPEN and socket.get_available_packet_count() > 0 and budget > 0:
			budget -= 1
			var packet: Variant = JSON.parse_string(socket.get_packet().get_string_from_utf8())
			if packet is Dictionary:
				_receive(packet)
	elif state == WebSocketPeer.STATE_CLOSED:
		_set_online(false)
		if frame.is_empty():
			waited += delta
			if waited > START_TIMEOUT:
				_fail("Aucun état reçu de la passerelle après %d s." % int(START_TIMEOUT))
				return
		retry += delta
		if retry >= 0.8:
			retry = 0.0
			_connect_stream()


## Indicateurs projetés depuis Kafka (/kpi) : ce flux alimente la barre d'état.
func _poll_kpi() -> void:
	if not frame.has("kafka"):
		return
	if kpi_socket == null:
		kpi_socket = WebSocketPeer.new()
		kpi_socket.inbound_buffer_size = 1048576
		kpi_socket.connect_to_url(base.replace("http://", "ws://") + "/kpi/" + str(frame.kafka.run_id))
	kpi_socket.poll()
	var state := kpi_socket.get_ready_state()
	if state == WebSocketPeer.STATE_OPEN:
		while kpi_socket.get_ready_state() == WebSocketPeer.STATE_OPEN and kpi_socket.get_available_packet_count() > 0:
			var row: Variant = JSON.parse_string(kpi_socket.get_packet().get_string_from_utf8())
			if row is Dictionary and row.has("payload"):
				kafka_metric = row.payload
	elif state == WebSocketPeer.STATE_CLOSED:
		kpi_socket = null


func _receive(packet: Dictionary) -> void:
	if packet.get("type") == "snapshot":
		frame = packet
	elif frame.is_empty() or packet.get("session") != frame.get("session") or packet.get("base_revision") != frame.get("revision"):
		socket.close()
		return
	else:
		frame.agents.merge(packet.agents, true)
		frame.curve.resize(int(packet.curve_from))
		frame.curve.append_array(packet.curve)
		for key in packet:
			if key not in ["type", "agents", "curve", "curve_from"]:
				frame[key] = packet[key]
	_set_online(true)
	frame_received.emit(frame)


func _set_online(value: bool) -> void:
	if online != value:
		online = value
		connection_changed.emit(value)


func _read_logs() -> void:
	for pipe in pipes:
		if pipe == null:
			continue
		var chunk: PackedByteArray = pipe.get_buffer(8192)
		if chunk.is_empty():
			continue
		for line in chunk.get_string_from_utf8().split("\n", false):
			log_lines.append(line.strip_edges())
	if log_lines.size() > 60:
		log_lines = log_lines.slice(log_lines.size() - 60)


func log_tail(count := 14) -> String:
	return "\n".join(log_lines.slice(maxi(0, log_lines.size() - count)))


func _fail(message: String) -> void:
	_read_logs()
	var text := message
	if not log_lines.is_empty():
		text += "\n\nJournal de la passerelle :\n" + log_tail()
	stop()
	last_error = text
	failed.emit(text)


func _on_command_result(result: int, code: int, _headers: PackedStringArray, body: PackedByteArray) -> void:
	var action := in_flight
	in_flight = ""
	if not queued.is_empty() and online:
		var next: Array = queued.pop_front()
		call_deferred("_send", next[0], next[1])
	if result == HTTPRequest.RESULT_SUCCESS and code == 200:
		var captions := {"bulletin": "Bulletin annoncé au prochain pas.", "rumeur": "Rumeur injectée au prochain pas.", "fermer_marche": "Marché fermé au prochain pas."}
		command_finished.emit(true, captions.get(action, ""))
	else:
		var response: Variant = JSON.parse_string(body.get_string_from_utf8())
		command_finished.emit(false, str(response.get("detail", "Commande refusée.")) if response is Dictionary else "Connexion indisponible.")
