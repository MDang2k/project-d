using System.Collections.Generic;
using System.Linq;
using Godot;

namespace ProjectD;

/// <summary>
/// Keeps the bodies of a map (death and ragdoll spec s3): how many may fall at once, and which one leaves when there are
/// too many. Bodies stay for the whole raid; the oldest looted one out of the player's sight goes first.
/// </summary>
public partial class BodyManager : Node
{
	private const double CheckS = 0.5;

	private sealed record Entry(LootContainer Container, RagdollBody? Ragdoll);

	private readonly List<Entry> _bodies = new(); // oldest first
	private double _next = CheckS;

	/// <summary>The manager of the scene a node is in; the first body on a map makes it.</summary>
	public static BodyManager For(Node node)
	{
		if (node.GetTree().GetFirstNodeInGroup("body_manager") is BodyManager found && !found.IsQueuedForDeletion())
			return found;
		var manager = new BodyManager { Name = "BodyManager" };
		manager.AddToGroup("body_manager");
		node.AddChild(manager);
		return manager;
	}

	public int ActiveCount => _bodies.Count(b => IsInstanceValid(b.Container) && b.Ragdoll is { Active: true });

	/// <summary>Takes a body in; its ragdoll falls, or lies down at once when enough others are falling.</summary>
	public void Add(LootContainer container, RagdollBody? ragdoll)
	{
		if (ragdoll is not null)
		{
			ragdoll.Fall(RagdollConfig.Tuning, ActiveCount < RagdollConfig.Tuning.MaxActive);
			SetSolid(container, !ragdoll.Active);
			container.GlobalPosition = SearchPoint(ragdoll);
		}
		_bodies.Add(new Entry(container, ragdoll));
	}

	/// <summary>Bullets and other bodies stop in a resting body, living characters walk through. While it falls the box would throw it around.</summary>
	private static void SetSolid(LootContainer container, bool solid)
	{
		foreach (var box in container.GetChildren().OfType<StaticBody3D>())
			box.CollisionLayer = solid ? RagdollBody.Layer : 0u;
	}

	public override void _PhysicsProcess(double delta)
	{
		_bodies.RemoveAll(b => !IsInstanceValid(b.Container) || b.Container.IsQueuedForDeletion());
		foreach (var body in _bodies)
			if (body.Ragdoll is { Active: true } falling)
				body.Container.GlobalPosition = SearchPoint(falling);
		_next -= delta;
		if (_next > 0)
			return;
		_next = CheckS;
		foreach (var body in _bodies)
		{
			if (body.Ragdoll is not { } ragdoll)
				continue;
			SetSolid(body.Container, !ragdoll.Active);
			ragdoll.SyncWeapon(body.Container.Body);
		}
		Evict();
	}

	/// <summary>Where the search box of a body goes: around its chest.</summary>
	public static Vector3 SearchPoint(RagdollBody ragdoll) => ragdoll.Chest + Vector3.Down * CorpseSpawner.TorsoBox.Y * 0.5f;

	private void Evict()
	{
		var tuning = RagdollConfig.Tuning;
		var resting = _bodies.Where(b => b.Ragdoll is not { Active: true }).ToList();
		if (resting.Count <= tuning.MaxBodies)
			return;
		var camera = GetViewport().GetCamera3D();
		if (BodyCap.Evict(resting.Select(b => new BodyCap.Entry(IsEmpty(b.Container), InSight(b.Container, camera))).ToList(), tuning.MaxBodies) is not { } index)
			return;
		var gone = resting[index].Container;
		_bodies.Remove(resting[index]);
		gone.RemoveFromGroup("loot_containers");
		var fade = gone.CreateTween().SetParallel();
		foreach (var mesh in gone.FindChildren("*", "GeometryInstance3D", true, false))
			fade.TweenProperty(mesh, "transparency", 1f, tuning.FadeS);
		fade.Chain().TweenCallback(Callable.From(gone.QueueFree));
		GD.Print($"BODY removed: {_bodies.Count} left");
	}

	private static bool IsEmpty(LootContainer c) => c.Taken || (c.Body is { } gear ? !gear.AllItems().Any() : !c.Model.Grid.Items.Any());

	/// <summary>On screen with a clear line to it, or being searched right now.</summary>
	private static bool InSight(LootContainer c, Camera3D? camera)
	{
		if (c.Model.IsSearching)
			return true;
		var at = c.GlobalPosition + Vector3.Up * 0.3f;
		if (camera is null || !camera.IsPositionInFrustum(at))
			return false;
		return camera.GetWorld3D().DirectSpaceState.IntersectRay(PhysicsRayQueryParameters3D.Create(camera.GlobalPosition, at, 1u)).Count == 0;
	}
}
