// Leaf cluster cards: double-sided, and cards seen nearly edge-on fade out (their smeared streaks are
// the classic card-tree artifact). The fade is dithered (alpha hash), so a card thins out gradually
// instead of popping at one angle. The card's real face normal comes from screen derivatives, so the
// mesh keeps its custom normals (pointing out of each clump) for lighting; back faces get those normals
// un-flipped so both sides of a card light the same.
//
// Wind: the crown leans downwind (more the higher the leaves) and rocks, gust fronts roll across the
// forest along the wind, each clump bobs on its own phase and the leaves flutter. Per-clump data comes
// from tools/build_trees.py in UV2: x = the clump's phase, y = 1 - its height share of the tree. Trees
// without that data (UV2 = 0) take the height share from model-space height. The trunk and limbs use
// the bark material and stay still; sway near the limbs is a few centimetres.
shader_type spatial;
render_mode cull_disabled, depth_draw_opaque;

uniform sampler2D albedo_tex : source_color, filter_linear_mipmap, repeat_disable;
uniform sampler2D normal_tex : hint_normal, filter_linear_mipmap, repeat_disable;
uniform float normal_strength : hint_range(0.0, 2.0) = 1.0;
uniform float alpha_cutoff : hint_range(0.0, 1.0) = 0.5;
// |dot(face normal, view)| below fade_start: card hidden; above fade_end: fully shown; dithered between.
uniform float fade_start : hint_range(0.0, 1.0) = 0.15;
uniform float fade_end : hint_range(0.0, 1.0) = 0.6;
uniform float roughness : hint_range(0.0, 1.0) = 0.85;

// One wind for every tree (project settings, shader globals), so weather can drive it later.
global uniform vec3 wind_direction;
global uniform float wind_strength;
global uniform float wind_speed;
uniform float gust_sway : hint_range(0.0, 2.0) = 0.4;  // metres the top leans at wind_strength 1
uniform float gust_wavelength : hint_range(5.0, 200.0) = 40.0;  // metres between gust fronts
uniform float clump_sway : hint_range(0.0, 0.5) = 0.06;  // metres each clump bobs on its own
uniform float flutter : hint_range(0.0, 0.2) = 0.025;  // metres of fast leaf shimmer
uniform float flutter_speed : hint_range(0.0, 20.0) = 7.0;
uniform float fallback_height = 20.0;  // metres: the top, for trees built without wind data

void vertex() {
	float h = 1.0 - UV2.y;
	float phase = UV2.x;
	if (UV2 == vec2(0.0)) {
		h = clamp(VERTEX.y / fallback_height, 0.0, 1.0);
	}
	vec3 origin = MODEL_MATRIX[3].xyz;  // the tree's (or the instance's) place in the world
	vec2 dir = normalize(wind_direction.xz + vec2(1e-4, 0.0));
	float t = TIME * wind_speed;
	float wave = dot(origin.xz, dir) / gust_wavelength * TAU;
	float gust = 0.6 + 0.4 * sin(t * 0.5 - wave);  // slow gust envelope rolling downwind
	float lean = gust * (0.8 + 0.2 * sin(t * 1.6 - wave * 1.7));  // bends downwind and rocks
	float bob = sin(t * 2.1 + phase * TAU) * clump_sway * h * gust;
	float flut = sin(t * flutter_speed + phase * 17.0 + dot(VERTEX, vec3(1.7, 2.3, 1.3))) * flutter;
	vec3 offset = (vec3(dir.x, 0.0, dir.y) * (lean * gust_sway * h * h + bob) + vec3(0.0, flut, 0.0)) * wind_strength;
	mat3 m = mat3(MODEL_MATRIX);
	VERTEX += transpose(m) * offset / dot(m[0], m[0]);  // world offset into model space (rotation + uniform scale)
}

void fragment() {
	vec4 tex = texture(albedo_tex, UV);
	vec3 face_n = normalize(cross(dFdx(VERTEX), dFdy(VERTEX)));
	float facing = abs(dot(face_n, normalize(VERTEX)));
	if (!FRONT_FACING) {
		NORMAL = -NORMAL;  // Godot flips back-face normals; the clump normals are meant for both sides
	}
	ALBEDO = tex.rgb;
	ALPHA = step(alpha_cutoff, tex.a) * smoothstep(fade_start, fade_end, facing);
	ALPHA_HASH_SCALE = 1.0;
	NORMAL_MAP = texture(normal_tex, UV).rgb;
	NORMAL_MAP_DEPTH = normal_strength;
	ROUGHNESS = roughness;
}
