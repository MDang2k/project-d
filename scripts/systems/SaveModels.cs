using System.Collections.Generic;

namespace ProjectD;

/// <summary>One item in a save: id plus mutable state. The spec itself is never stored.</summary>
public sealed record ItemSave(
	string Id,
	int Count = 1,
	bool Rotated = false,
	float Durability = -1f,
	List<string>? Rounds = null,
	ItemSave? Magazine = null,
	string? Chambered = null,
	List<GridSave>? Grids = null,
	/// <summary>Insured for the next raid, and by whom (v4).</summary>
	bool Insured = false,
	string? InsuredWith = null,
	/// <summary>Taken from a container or body during a raid (v5).</summary>
	bool FoundInRaid = false,
	/// <summary>Attached weapon parts by slot id, each with its own children (v6).</summary>
	Dictionary<string, ItemSave>? Parts = null);

public sealed record PlacedItemSave(int X, int Y, ItemSave Item);

public sealed record GridSave(int Width, int Height, List<PlacedItemSave> Items);

/// <summary>Equipment by <see cref="EquipSlot"/> name, plus the pocket grids.</summary>
public sealed record CharacterSave(Dictionary<string, ItemSave> Slots, List<GridSave> Pockets);
