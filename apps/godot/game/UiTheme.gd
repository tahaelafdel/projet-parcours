class_name UiTheme
extends RefCounted
## Thème commun du menu, de l'interface en partie et des panneaux.

const INK := Color("0f1b20")
const PANEL := Color("162a32")
const PANEL_SOFT := Color("1d343d")
const LINE := Color("395660")
const TEXT := Color("e9eee9")
const MUTED := Color("a5c0c2")
const ACCENT := Color("91c8c1")
const WARM := Color("f2d098")
const STATES := {"S": Color("68bdca"), "E": Color("e9b761"), "I": Color("f58273"), "R": Color("93c69e")}
const STATE_NAMES := {"S": "Susceptible", "E": "Exposé", "I": "Infectieux", "R": "Rétabli"}


static func box(color: Color, radius := 8, border := Color(0, 0, 0, 0), padding := 12) -> StyleBoxFlat:
	var style := StyleBoxFlat.new()
	style.bg_color = color
	style.set_corner_radius_all(radius)
	if border.a > 0:
		style.border_color = border
		style.set_border_width_all(1)
	style.content_margin_left = padding
	style.content_margin_right = padding
	style.content_margin_top = padding * 0.6
	style.content_margin_bottom = padding * 0.6
	return style


static func make() -> Theme:
	var theme := Theme.new()
	theme.default_font_size = 17
	for kind in ["Button", "OptionButton", "CheckButton", "MenuButton"]:
		theme.set_stylebox("normal", kind, box(Color("203741"), 6, LINE, 14))
		theme.set_stylebox("hover", kind, box(Color("2b4954"), 6, ACCENT, 14))
		theme.set_stylebox("pressed", kind, box(Color("34606a"), 6, ACCENT, 14))
		theme.set_stylebox("focus", kind, box(Color(0, 0, 0, 0), 6, ACCENT, 14))
		theme.set_stylebox("disabled", kind, box(Color("17282f"), 6, Color("27404a"), 14))
		theme.set_color("font_color", kind, TEXT)
		theme.set_color("font_hover_color", kind, Color.WHITE)
		theme.set_color("font_disabled_color", kind, Color("6f8a8f"))
	theme.set_stylebox("panel", "Panel", box(Color(PANEL, 0.94), 10, LINE))
	theme.set_stylebox("panel", "PanelContainer", box(Color(PANEL, 0.94), 10, LINE, 16))
	theme.set_stylebox("panel", "TabContainer", box(PANEL_SOFT, 8, LINE, 16))
	theme.set_stylebox("normal", "LineEdit", box(Color("10222a"), 6, LINE, 10))
	theme.set_stylebox("focus", "LineEdit", box(Color("10222a"), 6, ACCENT, 10))
	theme.set_stylebox("normal", "SpinBox", box(Color("10222a"), 6, LINE, 6))
	theme.set_color("font_color", "Label", TEXT)
	theme.set_color("font_color", "LineEdit", TEXT)
	theme.set_color("default_color", "RichTextLabel", TEXT)
	theme.set_color("font_color", "CheckBox", TEXT)
	theme.set_color("font_color", "CheckButton", TEXT)
	theme.set_color("font_selected_color", "TabContainer", TEXT)
	theme.set_color("font_unselected_color", "TabContainer", MUTED)
	theme.set_stylebox("tab_selected", "TabContainer", box(PANEL_SOFT, 6, LINE, 14))
	theme.set_stylebox("tab_unselected", "TabContainer", box(Color("13242b"), 6, Color(0, 0, 0, 0), 14))
	theme.set_stylebox("tab_hovered", "TabContainer", box(Color("203741"), 6, Color(0, 0, 0, 0), 14))
	theme.set_stylebox("slider", "HSlider", box(Color("27404a"), 3, Color(0, 0, 0, 0), 2))
	theme.set_stylebox("grabber_area", "HSlider", box(ACCENT, 3, Color(0, 0, 0, 0), 2))
	theme.set_stylebox("grabber_area_highlight", "HSlider", box(Color("b5ddd7"), 3, Color(0, 0, 0, 0), 2))
	return theme


static func label(text: String, size_px := 17, color := TEXT) -> Label:
	var node := Label.new()
	node.text = text
	node.add_theme_font_size_override("font_size", size_px)
	node.add_theme_color_override("font_color", color)
	return node


static func button(parent: Node, text: String, handler: Callable, min_height := 40) -> Button:
	var node := Button.new()
	node.text = text
	node.custom_minimum_size.y = min_height
	node.pressed.connect(handler)
	parent.add_child(node)
	return node


static func clock_text(tick: int) -> String:
	return "Jour %d · %02d h" % [floori(tick / 24.0) + 1, tick % 24]
