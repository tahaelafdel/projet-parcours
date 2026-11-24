extends Node2D
## Caméra 2D d'observation : glisser pour déplacer, molette pour zoomer, suivi d'un habitant.

signal clicked(screen_point: Vector2)

var camera: Camera2D
var goal_position := Vector2.ZERO
var goal_zoom := 0.8
var follow: Callable = Callable()
var limits := Rect2(-800, -800, 1600, 1600)
var home := {"position": Vector2.ZERO, "zoom": 0.8}
var input_enabled := true
var press_point := Vector2.ZERO
var dragging := false


func _ready() -> void:
	camera = Camera2D.new()
	camera.position_smoothing_enabled = false
	add_child(camera)
	camera.make_current()


func frame_bounds(bounds: Rect2) -> void:
	limits = bounds
	var view := get_viewport_rect().size
	home.zoom = clampf(minf(view.x / bounds.size.x, view.y / bounds.size.y) * 0.9, 0.3, 1.6)
	# Décalé vers le haut de l'écran pour dégager la barre d'état.
	home.position = bounds.get_center() - Vector2(0, 40.0 / home.zoom)
	reset_view(true)


func reset_view(instant := false) -> void:
	follow = Callable()
	goal_position = home.position
	goal_zoom = home.zoom
	if instant:
		camera.position = goal_position
		camera.zoom = Vector2.ONE * goal_zoom


func follow_point(provider: Callable) -> void:
	follow = provider
	goal_zoom = maxf(goal_zoom, 1.3)


func _unhandled_input(event: InputEvent) -> void:
	if not input_enabled:
		return
	if event is InputEventMouseButton:
		var button := event as InputEventMouseButton
		if button.pressed and (button.button_index == MOUSE_BUTTON_WHEEL_UP or button.button_index == MOUSE_BUTTON_WHEEL_DOWN):
			var zoom_in := button.button_index == MOUSE_BUTTON_WHEEL_UP
			if Reglages.get_value("camera/zoom_inverse"):
				zoom_in = not zoom_in
			goal_zoom = clampf(goal_zoom * (1.12 if zoom_in else 0.89), 0.3, 3.0)
		elif button.button_index == MOUSE_BUTTON_LEFT:
			if button.pressed:
				press_point = button.position
				dragging = true
			else:
				dragging = false
				if button.position.distance_to(press_point) < 6.0:
					clicked.emit(button.position)
	elif event is InputEventMouseMotion and dragging:
		var motion := event as InputEventMouseMotion
		if motion.position.distance_to(press_point) > 6.0:
			follow = Callable()
			goal_position -= motion.relative / camera.zoom.x
			goal_position = Vector2(clampf(goal_position.x, limits.position.x, limits.end.x), clampf(goal_position.y, limits.position.y, limits.end.y))
	elif event is InputEventKey and event.pressed and not event.echo and event.keycode == KEY_HOME:
		reset_view()


func _process(delta: float) -> void:
	if follow.is_valid():
		goal_position = follow.call()
	var blend := 1.0 - exp(-8.0 * delta)
	camera.position = camera.position.lerp(goal_position, blend)
	camera.zoom = camera.zoom.lerp(Vector2.ONE * goal_zoom, blend)
	if input_enabled and not follow.is_valid():
		var pan := Input.get_vector("ui_left", "ui_right", "ui_up", "ui_down")
		if pan != Vector2.ZERO:
			goal_position += pan * 520.0 * delta / camera.zoom.x
