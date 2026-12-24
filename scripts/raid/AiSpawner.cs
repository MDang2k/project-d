using Godot;

namespace ProjectD;

/// <summary>Placing AI on the navmesh; shared by the raid start population and the timed waves.</summary>
public static class AiSpawner
{
	/// <summary>Waits until the baked navmesh has joined the navigation map (it takes a few physics frames).</summary>
	public static async System.Threading.Tasks.Task WaitForNavigation(SceneTree tree, Rid map)
	{
		for (var i = 0; i < 120 && (NavigationServer3D.MapGetIterationId(map) == 0 || NavigationServer3D.MapGetRegions(map).Count == 0); i++)
			await tree.ToSignal(tree, SceneTree.SignalName.PhysicsFrame);
		for (var i = 0; i < 6; i++)
			await tree.ToSignal(tree, SceneTree.SignalName.PhysicsFrame);
	}

	/// <summary>Closest navmesh point, or the point itself when the map is not synced yet or the answer is implausibly far.</summary>
	public static Vector3 Snap(Rid map, Vector3 p)
	{
		if (NavigationServer3D.MapGetIterationId(map) == 0)
			return p;
		var snapped = NavigationServer3D.MapGetClosestPoint(map, p);
		return snapped.DistanceTo(p) < 6f ? snapped : p;
	}

	/// <summary>
	/// An AI of the actor <paramref name="presetId"/> at a point, walking a patrol loop; null for an unknown actor.
	/// <paramref name="configure"/> runs before the AI enters the tree (nemesis gear, toughness).
	/// </summary>
	public static AiHuman? Spawn(Node parent, string presetId, string name, Vector3 position, Vector3[] patrol, bool debug,
		System.Action<AiHuman>? configure = null)
	{
		if (!ActorDb.Catalog.Has(presetId))
		{
			GD.PushWarning($"[Raid] unknown actor '{presetId}'");
			return null;
		}
		var ai = new AiHuman
		{
			Name = name,
			Actor = ActorDb.Create(presetId),
			PatrolPoints = patrol,
			Position = position + Vector3.Up * 0.1f,
			Rotation = new Vector3(0f, GD.Randf() * Mathf.Tau, 0f),
		};
		configure?.Invoke(ai);
		parent.AddChild(ai);
		ai.ShowDebug = debug;
		return ai;
	}

	/// <summary>
	/// An AI and, when its actor leads a gang (the <c>gang</c> cell, faction looks spec s1), its followers around it, all
	/// in one closed squad with it as the named leader. <paramref name="size"/> fixes the whole gang's size (a wave entry's
	/// count); null rolls the followers from the cell. Returns everyone spawned, leader first.
	/// </summary>
	public static System.Collections.Generic.List<AiHuman> SpawnGang(Node parent, string presetId, string name, Vector3 position,
		Vector3[] patrol, bool debug, int? size = null)
	{
		var spawned = new System.Collections.Generic.List<AiHuman>();
		if (!ActorDb.Catalog.Has(presetId))
		{
			GD.PushWarning($"[Raid] unknown actor '{presetId}'");
			return spawned;
		}
		var gang = GangSpec.Parse(ActorDb.Catalog.Get(presetId).Text("gang"));
		var squad = gang is null ? null : new SquadCoordinator { Closed = true };
		var followers = gang is null ? 0 : size is { } n ? System.Math.Max(0, n - 1) : gang.RollCount(new System.Random((int)GD.Randi()));
		var map = parent.GetViewport().World3D.NavigationMap;
		var offsets = WavePlanner.Offsets(followers + 1);
		for (var i = 0; i <= followers; i++)
		{
			var at = i == 0 ? position : Snap(map, position + offsets[i]);
			var ai = Spawn(parent, i == 0 ? presetId : gang!.Follower, i == 0 ? name : $"{name}_f{i}", at, patrol, debug, a =>
			{
				a.Gang = squad;
				a.GangLeader = i == 0 && squad is not null;
			});
			if (ai is null)
				break;
			spawned.Add(ai);
		}
		if (squad is not null)
			GD.Print($"GANG {name}: {presetId} leads {spawned.Count - 1} {gang!.Follower}");
		return spawned;
	}
}
