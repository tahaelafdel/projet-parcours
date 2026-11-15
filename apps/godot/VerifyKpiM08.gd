extends SceneTree

func _initialize() -> void:
	call_deferred("verify")

func verify() -> void:
	var args := OS.get_cmdline_user_args()
	var socket := WebSocketPeer.new()
	if args.size() != 2 or socket.connect_to_url(args[0]) != OK:
		quit(1)
		return
	var frames := []
	var chart := preload("res://WorldView.gd").new()
	chart.chart = true
	root.add_child(chart)
	chart.size = Vector2(560, 220)
	var curve := []
	var announced := false
	for _attempt in range(6000):
		socket.poll()
		if not announced and socket.get_ready_state() == WebSocketPeer.STATE_OPEN:
			print("M08_KPI_CONNECTED")
			announced = true
		while socket.get_available_packet_count():
			var row: Dictionary = JSON.parse_string(socket.get_packet().get_string_from_utf8())
			curve.append(row.payload)
			var population: int = int(row.payload.S + row.payload.E + row.payload.I + row.payload.R)
			var agents := {}
			for i in range(population):
				agents[str(i)] = {}
			chart.frame = {"curve": curve, "tick": row.payload.tick, "agents": agents}
			chart.queue_redraw()
			row["godot_received_epoch"] = Time.get_unix_time_from_system()
			frames.append(row)
		if frames.size() >= 337:
			var file := FileAccess.open(args[1], FileAccess.WRITE)
			if file == null:
				quit(1)
				return
			file.store_string(JSON.stringify(frames))
			print("M08_KPI_OK ", frames.size())
			quit()
			return
		await create_timer(0.05).timeout
	push_error("Flux KPI incomplet")
	quit(1)
