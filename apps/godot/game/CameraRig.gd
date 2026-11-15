class_name CameraRig
extends Node3D
## Caméra d'observation : orbite, déplacement, zoom, suivi d'un habitant
## et mode cinématique automatique. Aucun personnage joueur.

signal clicked(screen_point: Vector2)

var camera: Camera3D
var target := Vector3.ZERO
var yaw := deg_to_rad(35.0)
var pitch := deg_to_rad(-48.0)
var distance := 95.0
var goal_target := Vector3.ZERO
var goal_yaw := yaw
var goal_pitch := pitch
var goal_distance := distance
var limits := AABB(Vector3(-60, 0, -70), Vector3(120, 1, 140))
var follow: Callable = Callable()
var cinematic := false
var cinematic_time := 0.0
var input_enabled := true
var rotating := false
var panning := false
var press_point := Vector2.ZERO
var home := {"target": Vector3.ZERO, "distance": 95.0}


func _ready() -> void:
	camera = Camera3D.new()
	camera.fov = 50.0
	camera.far = 900.0
	add_child(camera)
	camera.current = true
	cinematic = bool(Reglages.get_value("camera/cinematique"))
	_place()


func frame_bounds(bounds: AABB) -> void:
	limits = bounds.grow(10.0)
	home.target = bounds.get_center()
	home.distance = clampf(maxf(bounds.size.x, bounds.size.z) * 0.95, 45.0, 220.0)
	reset_view(true)


func reset_view(instant := false) -> void:
	follow = Callable()
	goal_target = home.target
	goal_distance = home.distance
	goal_yaw = deg_to_rad(35.0)
	goal_pitch = deg_to_rad(-48.0)
	if instant:
		target = goal_target
		distance = goal_distance
		yaw = goal_yaw
		pitch = goal_pitch
		_place()


func follow_point(provider: Callable) -> void:
	follow = provider
	goal_distance = minf(goal_distance, 34.0)


func _unhandled_input(event: InputEvent) -> void:
	if not input_enabled:
		return
	var sensitivity: float = Reglages.get_value("camera/sensibilite")
	if event is InputEventMouseButton:
		var button := event as InputEventMouseButton
		if button.button_index == MOUSE_BUTTON_WHEEL_UP or button.button_index == MOUSE_BUTTON_WHEEL_DOWN:
			if button.pressed:
				var zoom_in := button.button_index == MOUSE_BUTTON_WHEEL_UP
				if Reglages.get_value("camera/zoom_inverse"):
					zoom_in = not zoom_in
				goal_distance = clampf(goal_distance * (0.88 if zoom_in else 1.13), 12.0, 260.0)
				_stop_cinematic()
		elif button.button_index == MOUSE_BUTTON_RIGHT:
			rotating = button.pressed
			if button.pressed:
				_stop_cinematic()
		elif button.button_index == MOUSE_BUTTON_MIDDLE:
			panning = button.pressed
			if button.pressed:
				_stop_cinematic()
		elif button.button_index == MOUSE_BUTTON_LEFT:
			if button.pressed:
				press_point = button.position
			elif button.position.distance_to(press_point) < 6.0:
				clicked.emit(button.position)
	elif event is InputEventMouseMotion:
		var motion := event as InputEventMouseMotion
		if rotating:
			goal_yaw -= motion.relative.x * 0.006 * sensitivity
			goal_pitch = clampf(goal_pitch - motion.relative.y * 0.005 * sensitivity, deg_to_rad(-85), deg_to_rad(-12))
		elif panning or (motion.button_mask & MOUSE_BUTTON_MASK_LEFT and motion.position.distance_to(press_point) > 6.0):
			_pan(-motion.relative * 0.0016 * goal_distance * sensitivity)
	elif event is InputEventKey and event.pressed and not event.echo:
		match event.keycode:
			KEY_HOME:
				reset_view()
			KEY_C:
				cinematic = not cinematic
				cinematic_time = 0.0


func _pan(amount: Vector2) -> void:
	follow = Callable()
	var right := Vector3(cos(goal_yaw), 0, -sin(goal_yaw))
	var forward := Vector3(sin(goal_yaw), 0, cos(goal_yaw))
	goal_target += right * amount.x + forward * amount.y
	_stop_cinematic()


func _stop_cinematic() -> void:
	cinematic = false


func _process(delta: float) -> void:
	if input_enabled:
		var move := Vector2.ZERO
		if Input.is_key_pressed(KEY_W) or Input.is_key_pressed(KEY_UP) or Input.is_key_pressed(KEY_Z):
			move.y -= 1
		if Input.is_key_pressed(KEY_S) or Input.is_key_pressed(KEY_DOWN):
			move.y += 1
		if Input.is_key_pressed(KEY_A) or Input.is_key_pressed(KEY_LEFT) or Input.is_key_pressed(KEY_Q):
			move.x -= 1
		if Input.is_key_pressed(KEY_D) or Input.is_key_pressed(KEY_RIGHT):
			move.x += 1
		if move != Vector2.ZERO:
			_pan(move.normalized() * goal_distance * 0.9 * delta)
		if Input.is_key_pressed(KEY_E):
			goal_yaw -= 1.4 * delta
		if Input.is_key_pressed(KEY_R):
			goal_yaw += 1.4 * delta
	if cinematic:
		cinematic_time += delta
		goal_yaw += delta * 0.07
		goal_pitch = deg_to_rad(-38.0 + sin(cinematic_time * 0.11) * 12.0)
		if not follow.is_valid():
			goal_target = home.target + Vector3(sin(cinematic_time * 0.05) * 18.0, 0, cos(cinematic_time * 0.04) * 22.0)
			goal_distance = home.distance * (0.75 + 0.2 * sin(cinematic_time * 0.08))
	if follow.is_valid():
		goal_target = follow.call()
	goal_target.x = clampf(goal_target.x, limits.position.x, limits.end.x)
	goal_target.z = clampf(goal_target.z, limits.position.z, limits.end.z)
	var weight := 1.0 - exp(-delta * 6.0)
	target = target.lerp(goal_target, weight)
	distance = lerpf(distance, goal_distance, weight)
	yaw = lerp_angle(yaw, goal_yaw, weight)
	pitch = lerpf(pitch, goal_pitch, weight)
	_place()


func _place() -> void:
	if camera == null:
		return
	var offset := Vector3(sin(yaw) * cos(pitch), -sin(pitch), cos(yaw) * cos(pitch)) * distance
	camera.global_position = target + offset
	camera.look_at(target, Vector3.UP)
