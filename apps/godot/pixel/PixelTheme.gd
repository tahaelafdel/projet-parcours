extends RefCounted
## Thème « pixel » de l'interface : angles droits, bordures épaisses, ombre portée dure.
## Palette Corvale (voir docs/charte_pixel.md).

const UiTheme := preload("res://game/UiTheme.gd")
const PixelAssets := preload("res://pixel/PixelAssets.gd")

const BORDER := Color("1b1f24")
const PANEL := Color("2e3640")
const PANEL_SOFT := Color("3a444f")
const BUTTON := Color("4a5560")
const BUTTON_HOVER := Color("6e7a82")
const BUTTON_PRESSED := Color("2f4a3a")
const ACCENT := Color("e0a23a")
const TEXT := Color("f2efe6")


static func box(color: Color, border := BORDER, padding := 12, shadow := true) -> StyleBoxFlat:
	var style := StyleBoxFlat.new()
	style.bg_color = color
	style.set_corner_radius_all(0)
	style.set_border_width_all(3)
	style.border_color = border
	if shadow:
		style.shadow_color = Color(0, 0, 0, 0.45)
		style.shadow_offset = Vector2(4, 4)
		style.shadow_size = 0
	style.content_margin_left = padding
	style.content_margin_right = padding
	style.content_margin_top = padding * 0.6
	style.content_margin_bottom = padding * 0.6
	return style


## Cadre de panneau dessiné avec Pixellab (assets/interface/panneau.png), étiré en
## 9 tranches : coins et bordure dorée gardent leur taille, l'intérieur s'étire.
static func frame(padding := 18) -> StyleBox:
	var texture := PixelAssets.tex("assets/interface/panneau.png")
	if texture == null:
		return box(Color(PANEL, 0.96), BORDER, padding)
	var style := StyleBoxTexture.new()
	style.texture = texture
	style.set_texture_margin_all(24)
	style.set_content_margin_all(padding + 6)
	return style


static var font_cache: Font = null


## Police pixel générée pour le jeu ; les lettres accentuées absentes de l'atlas
## retombent sur la police par défaut.
static func font() -> Font:
	if font_cache != null:
		return font_cache
	var path := "res://pixel/assets/police/corvale_pixel.ttf"
	var full := ProjectSettings.globalize_path(path)
	if FileAccess.file_exists(full):
		var file := FontFile.new()
		file.data = FileAccess.get_file_as_bytes(full)
		file.antialiasing = TextServer.FONT_ANTIALIASING_NONE
		file.hinting = TextServer.HINTING_NONE
		file.subpixel_positioning = TextServer.SUBPIXEL_POSITIONING_DISABLED
		file.fallbacks = [ThemeDB.fallback_font]
		font_cache = file
	return font_cache


static func make() -> Theme:
	var theme := UiTheme.make()
	var pixel_font := font()
	if pixel_font != null:
		theme.default_font = pixel_font
	for kind in ["Button", "OptionButton", "CheckButton", "MenuButton"]:
		theme.set_stylebox("normal", kind, box(BUTTON, BORDER, 14))
		theme.set_stylebox("hover", kind, box(BUTTON_HOVER, ACCENT, 14))
		theme.set_stylebox("pressed", kind, box(BUTTON_PRESSED, ACCENT, 14, false))
		theme.set_stylebox("focus", kind, box(Color(0, 0, 0, 0), ACCENT, 14, false))
		theme.set_stylebox("disabled", kind, box(Color("2e3640"), Color("1b1f24"), 14, false))
		theme.set_color("font_color", kind, TEXT)
		theme.set_color("font_hover_color", kind, Color.WHITE)
	theme.set_stylebox("panel", "Panel", box(Color(PANEL, 0.96), BORDER, 12))
	theme.set_stylebox("panel", "PanelContainer", frame())
	theme.set_stylebox("panel", "TabContainer", box(PANEL_SOFT, BORDER, 16))
	theme.set_stylebox("normal", "LineEdit", box(Color("1b1f24"), Color("6e7a82"), 10, false))
	return theme
