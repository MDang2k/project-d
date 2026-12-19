using System;
using System.Collections.Generic;
using System.Linq;
using Godot;

namespace ProjectD;

/// <summary>
/// Tree LOD test: a dense wood at walking height (both birches unless told otherwise), to judge the look of the bent branch cards (13,000 triangles close up) and
/// what they cost. The sun, shadow reach and field of view are those of the raid maps.
/// Keys: 1-6 pick a setup, Up/Down move the close-up distance, L tints trees by LOD, WASD + mouse walk, Shift fast, Esc frees the mouse.
/// Dev args after "--": --perf (measure every setup, print <c>TREEPERF</c> lines, quit), --lowest (cheapest shadow filter), --noshadow,
/// --shots=dir (a picture of every setup, quit), --autumn, --trees=willow_01,poplar_01 (plant these), --spacing=9 (metres between trees). Perf needs a window: headless has no renderer to measure.
/// </summary>
public partial class TreeRange : Node3D
{
	private const float HalfSize = 100f;
	private const float PathHalfWidth = 1.6f;
	private const float EyeHeight = 1.65f;
	private const float Never = 100000f;

	/// <summary>One thing to compare. Ends: how far LOD 0, 1 and 2 reach (equal ends skip a LOD); the impostor takes the rest.
	/// LightShadow: LOD 1 casts the shadow of the trees that show LOD 0.</summary>
	private record Setup(string Name, float End0, float End1, float End2, bool LightShadow = false, bool Empty = false);

	private static readonly Setup[] Setups =
	{
		new("no trees", 0f, 0f, 0f, Empty: true),
		new("cards, light only", 0f, 35f, 70f),
		new("cards, 6x6 to 10 m", 10f, 35f, 70f),
		new("cards, 6x6 to 10 m, light shadow", 10f, 35f, 70f, true),
		new("cards, 6x6 to 15 m, light shadow", 15f, 35f, 70f, true),
		new("cards, 6x6 to 25 m, light shadow", 25f, 35f, 70f, true),
	};

	/// <summary>Plant the autumn versions.</summary>
	[Export] public bool Autumn { get; set; }

	/// <summary>Model ids in assets/models/props/vegetation, planted in turns.</summary>
	[Export] public string[] Trees { get; set; } = { "birch_02", "birch_01" };

	/// <summary>Metres between trees.</summary>
	[Export] public float Spacing { get; set; } = 5f;

	private readonly List<(MeshInstance3D Node, int Lod, bool ShadowOnly)> _meshes = new();
	private readonly List<Vector3> _trees = new();
	private readonly StandardMaterial3D[] _tints = new[] { Colors.Red, Colors.Orange, Colors.Yellow, Colors.SkyBlue }
		.Select(c => new StandardMaterial3D { AlbedoColor = new Color(c, 0.35f), Transparency = BaseMaterial3D.TransparencyEnum.Alpha }).ToArray();
	private Camera3D _cam = null!;
	private Label _label = null!;
	private Setup _setup = Setups[4]; // 15 m: the spec's distance
	private bool _tint;
	private bool _measuring;

	public override void _Ready()
	{
		DisplayServer.WindowSetVsyncMode(DisplayServer.VSyncMode.Disabled);
		GetViewport().MeshLodThreshold = 0f; // only our own LODs count, not Godot's automatic ones
		RenderingServer.ViewportSetMeasureRenderTime(GetViewport().GetViewportRid(), true);
		var args = OS.GetCmdlineUserArgs();
		if (args.Contains("--lowest"))
		{
			RenderingServer.DirectionalShadowAtlasSetSize(2048, false);
			RenderingServer.DirectionalSoftShadowFilterSetQuality(RenderingServer.ShadowQuality.Hard);
		}
		if (args.FirstOrDefault(a => a.StartsWith("--trees=")) is { } trees)
			Trees = trees["--trees=".Length..].Split(',');
		if (args.FirstOrDefault(a => a.StartsWith("--spacing=")) is { } spacing)
			Spacing = spacing["--spacing=".Length..].ToFloat();
		BuildWorld();
		PlantTrees();
		Apply(_setup);
		if (args.Contains("--perf"))
			Measure();
		else if (args.FirstOrDefault(a => a.StartsWith("--shots=")) is { } shots)
			TakeShots(shots["--shots=".Length..]);
		else
			Input.MouseMode = Input.MouseModeEnum.Captured;
	}

	private void BuildWorld()
	{
		AddChild(new MeshInstance3D
		{
			Mesh = new PlaneMesh { Size = Vector2.One * HalfSize * 4f },
			MaterialOverride = new StandardMaterial3D { AlbedoColor = new Color(0.27f, 0.31f, 0.17f), Roughness = 1f },
		});
		MapDresser.AddEnvironment(this); // the raid maps' own sun, shadows, sky and fog
		if (OS.GetCmdlineUserArgs().Contains("--noshadow"))
			foreach (var sun in GetChildren().OfType<DirectionalLight3D>())
				sun.ShadowEnabled = false;
		_cam = new Camera3D { Current = true, Fov = 75f, Far = 400f, Position = new Vector3(0f, EyeHeight, 0f) };
		AddChild(_cam);
		var layer = new CanvasLayer();
		_label = new Label { Position = new Vector2(12f, 12f) };
		_label.AddThemeConstantOverride("outline_size", 6);
		_label.AddThemeColorOverride("font_outline_color", Colors.Black);
		layer.AddChild(_label);
		AddChild(layer);
	}

	private void PlantTrees()
	{
		var season = Autumn || OS.GetCmdlineUserArgs().Contains("--autumn") ? "_autumn" : "";
		var models = Trees.Select(id => LoadLods(ResourceLoader.Exists(ModelPath(id + season)) ? id + season : id)).ToArray();
		var rng = new RandomNumberGenerator { Seed = 1970 };
		for (var x = -HalfSize; x <= HalfSize; x += Spacing)
			for (var z = -HalfSize; z <= HalfSize; z += Spacing)
			{
				var at = new Vector3(x + rng.RandfRange(-1.6f, 1.6f), 0f, z + rng.RandfRange(-1.6f, 1.6f));
				var basis = new Basis(Vector3.Up, rng.RandfRange(0f, Mathf.Tau)).Scaled(Vector3.One * rng.RandfRange(0.85f, 1.15f));
				if (Mathf.Abs(at.X) < PathHalfWidth || Mathf.Abs(at.Z) < PathHalfWidth) // two crossing paths to walk
					continue;
				var lods = models[_trees.Count % models.Length];
				_trees.Add(at);
				for (var lod = 0; lod < lods.Length; lod++)
					AddMesh(lods[lod], new Transform3D(basis, at), lod, false);
				AddMesh(lods[1], new Transform3D(basis, at), 1, true);
			}
	}

	private void AddMesh(Mesh mesh, Transform3D at, int lod, bool shadowOnly)
	{
		var node = new MeshInstance3D { Mesh = mesh, Transform = at };
		AddChild(node);
		_meshes.Add((node, lod, shadowOnly));
	}

	private static string ModelPath(string id) => $"res://assets/models/props/vegetation/{id}.glb";

	/// <summary>The LOD meshes of a tree, with the leaf shader materials put in place of the plain imported ones.</summary>
	private static Mesh[] LoadLods(string id)
	{
		var root = GD.Load<PackedScene>(ModelPath(id)).Instantiate<Node3D>();
		var lods = Enumerable.Range(0, 4).Select(i =>
		{
			var mesh = root.FindChildren($"*_LOD{i}", "MeshInstance3D", true, false).OfType<MeshInstance3D>().Single().Mesh;
			for (var s = 0; s < mesh.GetSurfaceCount(); s++)
			{
				var path = $"res://assets/materials/vegetation/{mesh.SurfaceGetMaterial(s).ResourceName}.tres";
				if (ResourceLoader.Exists(path))
					mesh.SurfaceSetMaterial(s, GD.Load<Material>(path));
			}
			GD.Print($"TREE {id} LOD{i}: {mesh.GetFaces().Length / 3} triangles, {string.Join(" + ", Enumerable.Range(0, mesh.GetSurfaceCount()).Select(s => mesh.SurfaceGetMaterial(s).GetType().Name))}");
			return mesh;
		}).ToArray();
		root.Free();
		return lods;
	}

	private void Apply(Setup setup)
	{
		_setup = setup;
		var ends = new[] { setup.End0, setup.End1, setup.End2, Never };
		foreach (var (node, lod, shadowOnly) in _meshes)
		{
			var begin = shadowOnly || lod == 0 ? 0f : ends[lod - 1];
			var end = shadowOnly ? ends[0] : ends[lod];
			node.Visible = !setup.Empty && end > begin && (!shadowOnly || setup.LightShadow);
			node.VisibilityRangeBegin = begin;
			node.VisibilityRangeEnd = end == Never ? 0f : end;
			node.CastShadow = shadowOnly ? GeometryInstance3D.ShadowCastingSetting.ShadowsOnly
				: lod > 1 || (lod == 0 && setup.LightShadow) ? GeometryInstance3D.ShadowCastingSetting.Off
				: GeometryInstance3D.ShadowCastingSetting.On;
			node.MaterialOverlay = _tint && !shadowOnly ? _tints[lod] : null;
		}
	}

	private async void Measure()
	{
		_measuring = true;
		var vp = GetViewport().GetViewportRid();
		var spots = new[] { new Vector3(0f, EyeHeight, 0f), new Vector3(0f, EyeHeight, 45f), new Vector3(-40f, EyeHeight, 0f) };
		var gpu = Setups.ToDictionary(s => s, _ => new List<double>());
		var cpu = Setups.ToDictionary(s => s, _ => new List<double>());
		var prims = Setups.ToDictionary(s => s, _ => new List<double>());
		var draws = Setups.ToDictionary(s => s, _ => new List<double>());
		GD.Print($"TREEPERF {RenderingServer.GetVideoAdapterName()}, {GetViewport().GetVisibleRect().Size}, {_trees.Count} trees, args: {string.Join(" ", OS.GetCmdlineUserArgs())}");
		await Frames(200); // shaders compile, the GPU clocks up
		for (var pass = 0; pass < 2; pass++) // twice through, so a laptop slowing down does not land on one setup
			foreach (var setup in Setups)
			{
				Apply(setup);
				foreach (var spot in spots)
					for (var h = 0; h < 4; h++)
					{
						_cam.Position = spot;
						_cam.Rotation = new Vector3(0.12f, h * Mathf.Pi / 2f + 0.3f, 0f);
						await Frames(25);
						for (var i = 0; i < 40; i++)
						{
							await Frames(1);
							gpu[setup].Add(RenderingServer.ViewportGetMeasuredRenderTimeGpu(vp));
							cpu[setup].Add(RenderingServer.ViewportGetMeasuredRenderTimeCpu(vp));
							prims[setup].Add(RenderingServer.GetRenderingInfo(RenderingServer.RenderingInfo.TotalPrimitivesInFrame));
							draws[setup].Add(RenderingServer.GetRenderingInfo(RenderingServer.RenderingInfo.TotalDrawCallsInFrame));
						}
					}
			}
		foreach (var s in Setups)
		{
			var sorted = gpu[s].OrderBy(v => v).ToList();
			GD.Print($"TREEPERF {s.Name,-34} gpu median {sorted[sorted.Count / 2],5:0.00} ms  95% {sorted[(int)(sorted.Count * 0.95)],5:0.00} ms  " +
				$"cpu {cpu[s].Average(),4:0.00} ms  triangles {prims[s].Average() / 1000,6:0}k (max {prims[s].Max() / 1000:0}k)  draws {draws[s].Average(),5:0}");
		}
		GetTree().Quit();
	}

	private async void TakeShots(string dir)
	{
		_measuring = true;
		_label.Visible = false;
		// beside the path, seen from the path: nothing stands in between
		Vector3 Beside(int model) => _trees.Where((t, i) => i % Trees.Length == model && Mathf.Abs(t.X) < Spacing + 1f && t.Z < -10f).OrderByDescending(t => t.Z).First();
		(string, Vector3, Vector3) View(string name, Vector3 tree) => (name, new Vector3(0f, EyeHeight, tree.Z + 4f + Spacing), tree + Vector3.Up * 6f);
		var views = Trees.Select((id, i) => View(id, Beside(i))).Prepend(("wood", new Vector3(0f, EyeHeight, 8f), new Vector3(-1f, 4.5f, -10f))).ToArray();
		for (var i = 1; i < Setups.Length; i++)
			foreach (var (name, at, look) in views)
			{
				Apply(Setups[i]);
				_cam.Position = at;
				_cam.LookAt(look);
				await Frames(60);
				GetViewport().GetTexture().GetImage().SavePng($"{dir}/tree_range_{i + 1}_{name}.png");
			}
		GetTree().Quit();
	}

	private async System.Threading.Tasks.Task Frames(int n)
	{
		for (var i = 0; i < n; i++)
			await ToSignal(GetTree(), SceneTree.SignalName.ProcessFrame);
	}

	public override void _UnhandledInput(InputEvent @event)
	{
		if (_measuring)
			return;
		switch (@event)
		{
			case InputEventKey { Pressed: true, Echo: false } k:
				if (k.PhysicalKeycode >= Key.Key1 && k.PhysicalKeycode < Key.Key1 + Setups.Length)
					Apply(Setups[k.PhysicalKeycode - Key.Key1]);
				else if (k.PhysicalKeycode is Key.Up or Key.Down && !_setup.Empty)
				{
					var end = Mathf.Clamp(_setup.End0 + (k.PhysicalKeycode == Key.Up ? 1f : -1f), 0f, _setup.End1);
					Apply(_setup with { Name = $"cards, 6x6 to {end:0} m{(_setup.LightShadow ? ", light shadow" : "")}", End0 = end });
				}
				else if (k.PhysicalKeycode == Key.L)
				{
					_tint = !_tint;
					Apply(_setup);
				}
				else if (k.PhysicalKeycode == Key.Escape)
					Input.MouseMode = Input.MouseModeEnum.Visible;
				break;
			case InputEventMouseButton { Pressed: true }:
				Input.MouseMode = Input.MouseModeEnum.Captured;
				break;
			case InputEventMouseMotion mm when Input.MouseMode == Input.MouseModeEnum.Captured:
				_cam.Rotation = new Vector3(Mathf.Clamp(_cam.Rotation.X - mm.Relative.Y * 0.002f, -1.5f, 1.5f), _cam.Rotation.Y - mm.Relative.X * 0.002f, 0f);
				break;
		}
	}

	public override void _Process(double delta)
	{
		if (_measuring)
			return;
		var move = new Vector3(Axis(Key.A, Key.D), 0f, Axis(Key.W, Key.S)).Rotated(Vector3.Up, _cam.Rotation.Y);
		_cam.Position += move.LimitLength(1f) * (Input.IsPhysicalKeyPressed(Key.Shift) ? 12f : 3f) * (float)delta;
		var vp = GetViewport().GetViewportRid();
		var close = _setup.Empty ? 0 : _trees.Count(t => t.DistanceTo(_cam.Position) < _setup.End0);
		_label.Text = $"{Engine.GetFramesPerSecond():0} fps   gpu {RenderingServer.ViewportGetMeasuredRenderTimeGpu(vp):0.0} ms   " +
			$"{RenderingServer.GetRenderingInfo(RenderingServer.RenderingInfo.TotalPrimitivesInFrame) / 1000}k triangles\n" +
			$"{_setup.Name}   ({close} trees at 6x6)\n\n" +
			string.Join("\n", Setups.Select((s, i) => $"[{i + 1}] {s.Name}")) +
			"\n[Up/Down] close-up distance   [L] tint by LOD   [WASD] walk   [Shift] fast   [Esc] free mouse";
	}

	private static float Axis(Key minus, Key plus) =>
		(Input.IsPhysicalKeyPressed(plus) ? 1f : 0f) - (Input.IsPhysicalKeyPressed(minus) ? 1f : 0f);
}
