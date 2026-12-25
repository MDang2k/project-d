using System.Collections.Generic;
using System.Linq;
using Godot;

namespace ProjectD;

/// <summary>A lootable body (GDD s10): either a dead character with equipment and pockets, or a simple box of loot.</summary>
public static class CorpseSpawner
{
	/// <summary>The search box of a ragdoll: about a torso.</summary>
	public static readonly Vector3 TorsoBox = new(0.5f, 0.3f, 0.5f);

	/// <summary>
	/// A dead AI: its weapon, armor, rig, backpack and pockets, searched like in Tarkov where it lies. The ragdoll is what
	/// you see; the container is an unseen box that follows its chest.
	/// </summary>
	public static LootContainer SpawnBody(Node parent, CharacterInventory body, RagdollBody ragdoll)
	{
		var corpse = new LootContainer
		{
			TitleKey = "container.body",
			Body = body,
			SecondsPerItem = 1.0f,
			NoiseRadius = 6f,
			BoxSize = TorsoBox,
		};
		parent.AddChild(corpse);
		corpse.GlobalPosition = BodyManager.SearchPoint(ragdoll);
		foreach (var box in corpse.GetChildren().OfType<StaticBody3D>())
			box.Visible = false;
		corpse.AddChild(ragdoll);
		BodyManager.For(parent).Add(corpse, ragdoll);
		return corpse;
	}

	/// <summary>Test dummies and dev corpses: worn gear stays visible, plus a rolled scavenger table.</summary>
	public static LootContainer Spawn(Node parent, Vector3 position, IEnumerable<string> wornItemIds)
	{
		var corpse = new LootContainer
		{
			TitleKey = "container.body",
			Table = GD.Load<LootTable>("res://data/loot/body_scav.tres"),
			GridSize = new Vector2I(4, 4),
			SecondsPerItem = 1.0f,
			NoiseRadius = 6f,
			BoxSize = new Vector3(1.6f, 0.25f, 0.6f),
			BoxColor = new Color(0.25f, 0.28f, 0.22f),
			Position = position,
		};
		parent.AddChild(corpse);
		foreach (var id in wornItemIds)
		{
			if (ItemDb.Create(id) is { } worn)
				corpse.AddVisible(worn);
		}
		BodyManager.For(parent).Add(corpse, null);
		return corpse;
	}
}
