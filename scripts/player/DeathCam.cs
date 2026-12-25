using System.Linq;
using Godot;

namespace ProjectD;

/// <summary>
/// What the player sees of their own death (death and ragdoll spec s2): the camera leaves the head, looks down at the body
/// and turns toward where the hit came from, while the colour drains, the sound dulls to a slowing heartbeat and the screen
/// fades to black. A mouse click or the interact key goes straight to the fade. Thin node over <see cref="DeathCamPath"/>.
/// </summary>
public partial class DeathCam : Node3D
{
	private const string ShaderCode = @"
shader_type canvas_item;
uniform sampler2D screen_tex : hint_screen_texture, filter_nearest;
uniform float colour = 1.0;
uniform float light = 1.0;
void fragment() {
	vec3 c = texture(screen_tex, SCREEN_UV).rgb;
	COLOR = vec4(mix(vec3(dot(c, vec3(0.299, 0.587, 0.114))), c, colour) * light, 1.0);
}";

	private readonly RagdollTuning _t = RagdollConfig.Tuning;
	private readonly Camera3D _camera = new() { Near = 0.05f };
	private readonly ShaderMaterial _screen = new() { Shader = new Shader { Code = ShaderCode } };
	private RagdollBody _body = null!;
	private CamView _start;
	private Vector3 _goal;
	private float? _sourceYaw;
	private float _elapsedS;
	private float _fadeAtS;
	private float _nextBeatS;
	private float _beatEveryS = 0.75f;

	/// <summary>The screen is black.</summary>
	public bool Done { get; private set; }

	/// <param name="eye">The player's camera at the moment of death.</param>
	/// <param name="feet">Where the player stood.</param>
	/// <param name="hitVelocity">Flight direction of the killing hit; null when no hit killed.</param>
	public static DeathCam Play(Node parent, Camera3D eye, Vector3 feet, float facing, RagdollBody body, Vector3? hitVelocity)
	{
		var (yaw, pitch) = DeathCamPath.Angles(-eye.GlobalBasis.Z);
		var cam = new DeathCam { Name = "DeathCam", TopLevel = true, _body = body, _start = new CamView(eye.GlobalPosition, yaw, pitch) };
		cam._camera.Fov = eye.Fov;
		cam._fadeAtS = cam._t.CamTotalS;
		if (hitVelocity is { } v && new Vector2(v.X, v.Z).Length() > 0.01f)
			cam._sourceYaw = DeathCamPath.Angles(-v).Yaw;
		parent.AddChild(cam);
		cam._goal = cam.FindPlace(feet, facing);
		cam.Place();
		cam._camera.Current = true;
		return cam;
	}

	public override void _Ready()
	{
		AddChild(_camera);
		var layer = new CanvasLayer { Layer = 50 }; // over the HUD, under the result screen
		var rect = new ColorRect { Material = _screen, MouseFilter = Control.MouseFilterEnum.Ignore };
		rect.SetAnchorsPreset(Control.LayoutPreset.FullRect);
		layer.AddChild(rect);
		AddChild(layer);
		ScreenEffects.Get(this)?.Deafen(_t.CamTotalS + _t.CamFadeS, ring: false);
	}

	/// <summary>The first place around the body with room for the camera; the way there starts at the eye, so it never crosses a wall.</summary>
	private Vector3 FindPlace(Vector3 feet, float facing)
	{
		var places = DeathCamPath.Places(feet, facing, _t);
		var space = GetWorld3D().DirectSpaceState;
		var ball = new SphereShape3D { Radius = 0.15f };
		var clear = places.Select(p => space.CastMotion(new PhysicsShapeQueryParameters3D
		{
			Shape = ball, Transform = new Transform3D(Basis.Identity, _start.At), Motion = p - _start.At, CollisionMask = 1u,
		})[0]).ToList();
		var best = DeathCamPath.Pick(clear);
		return _start.At.Lerp(places[best], clear[best]);
	}

	private void Place()
	{
		var view = DeathCamPath.At(_elapsedS, _start, _goal, _body.Chest, _sourceYaw, _t);
		_camera.Position = view.At;
		_camera.Rotation = new Vector3(view.Pitch, view.Yaw, 0f);
	}

	public override void _Process(double delta)
	{
		if (Done)
			return;
		_elapsedS += (float)delta;
		Place();
		var fade = Mathf.Clamp((_elapsedS - _fadeAtS) / _t.CamFadeS, 0f, 1f);
		_screen.SetShaderParameter("colour", 1f - 0.85f * Mathf.Clamp(_elapsedS / _t.CamTotalS, 0f, 1f));
		_screen.SetShaderParameter("light", 1f - fade);
		if (_elapsedS >= _nextBeatS && fade <= 0f)
		{
			Sfx.Play2D(this, "heartbeat");
			_nextBeatS = _elapsedS + _beatEveryS;
			_beatEveryS *= 1.25f;
		}
		if (fade < 1f)
			return;
		Done = true;
		ScreenEffects.Get(this)?.StopDeafness();
	}

	public override void _UnhandledInput(InputEvent @event)
	{
		// not while the camera still rises: whoever dies shooting is clicking
		if (_elapsedS >= _t.CamRaiseS && (@event is InputEventMouseButton { Pressed: true, ButtonIndex: MouseButton.Left or MouseButton.Right }
			|| @event.IsActionPressed("interact")))
			_fadeAtS = Mathf.Min(_fadeAtS, _elapsedS);
	}
}
