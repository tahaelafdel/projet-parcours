extends RefCounted
## Chargement des images pixel art (dossier res://pixel/assets) sans passer par
## l'import de l'éditeur : les fichiers sont lus tels quels puis mis en cache.

static var cache := {}

const DIRECTIONS := ["south", "north", "east", "west"]


static func tex(path: String) -> Texture2D:
	if cache.has(path):
		return cache[path]
	var texture: Texture2D = null
	var full := ProjectSettings.globalize_path("res://pixel/" + path)
	if FileAccess.file_exists(full):
		var image := Image.load_from_file(full)
		if image != null and not image.is_empty():
			texture = ImageTexture.create_from_image(image)
	cache[path] = texture
	return texture


## state : « Idle » (habituel) ou « Masque » (masque porté) ; repli sur Idle si absent.
static func rotation(profile: String, direction: String, state := "Idle") -> Texture2D:
	var texture := tex("assets/personnages/%s/%s/rotations/%s.png" % [profile, state, direction])
	if texture == null and state != "Idle":
		return rotation(profile, direction)
	return texture


## Images de la marche d'un habitant dans une direction (vide si l'animation n'existe pas).
static func walk(profile: String, direction: String, state := "Idle") -> Array:
	var key := "walk:%s:%s:%s" % [profile, direction, state]
	if cache.has(key):
		return cache[key]
	var frames := []
	for index in 24:
		var texture := tex("assets/personnages/%s/%s/animations/marche/%s/frame_%03d.png" % [profile, state, direction, index])
		if texture == null:
			break
		frames.append(texture)
	if frames.is_empty() and state != "Idle":
		frames = walk(profile, direction)
	cache[key] = frames
	return frames


static func icon(action: String) -> Texture2D:
	return tex("assets/icones/%s.png" % action)


static func building(name: String) -> Texture2D:
	return tex("assets/objets/%s.png" % name)


## Sépare les tuiles du tileset route/herbe : retourne {"herbe": Rect2, "terre": Rect2, "image": Texture2D}.
static func ground() -> Dictionary:
	if cache.has("ground"):
		return cache["ground"]
	var result := {}
	var full := ProjectSettings.globalize_path("res://pixel/charte/echantillon_tileset_route_herbe.png")
	if FileAccess.file_exists(full):
		var image := Image.load_from_file(full)
		if image != null and not image.is_empty():
			var size := 32
			var best_grass := -1000.0
			var best_dirt := 1000.0
			for ty in int(image.get_height() / size):
				for tx in int(image.get_width() / size):
					var score := 0.0
					for y in range(4, size - 4, 4):
						for x in range(4, size - 4, 4):
							var c := image.get_pixel(tx * size + x, ty * size + y)
							score += c.g - c.r
					if score > best_grass:
						best_grass = score
						result["herbe"] = Rect2(tx * size, ty * size, size, size)
					if score < best_dirt:
						best_dirt = score
						result["terre"] = Rect2(tx * size, ty * size, size, size)
			result["image"] = ImageTexture.create_from_image(image)
	cache["ground"] = result
	return result
