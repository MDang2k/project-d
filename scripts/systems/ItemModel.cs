using System;
using System.Collections.Generic;
using System.Linq;

namespace ProjectD;

public enum ItemCategory
{
	Weapon, Magazine, Ammo, Armor, Helmet, Rig, Backpack, Medical, Food, Drink, Melee, SecureContainer, Misc,
	/// <summary>A weapon part (scope, muzzle device, stock, ...) that attaches to a weapon's slot tree.</summary>
	WeaponPart,
	/// <summary>A document, note or log that carries knowledge (M8d); only the Scientist buys it.</summary>
	Knowledge,
	/// <summary>An Ewigstein shard (M8e): story resource, never sold, rejected by the secure container.</summary>
	Ewigstein,
	/// <summary>A lead-lined canister (M8e): its grid takes shards only and shields what is inside from exposure.</summary>
	Canister,
}

/// <summary>Primary weapons go in the primary or secondary slot, pistols only in the pistol slot.</summary>
public enum WeaponClass { None, Primary, Pistol, Melee }

/// <param name="Width">Grid cells wide (before rotation).</param>
public readonly record struct GridSize(int Width, int Height);

/// <summary>Static definition of an item type (GDD s10). Built from data resources.</summary>
public sealed record ItemSpec(
	string Id,
	string NameKey,
	ItemCategory Category,
	int Width,
	int Height,
	float WeightKg,
	int MaxStack = 1,
	WeaponClass WeaponClass = WeaponClass.None,
	/// <summary>Grids this item provides when worn (rigs, backpacks, secure container).</summary>
	IReadOnlyList<GridSize>? Grids = null,
	/// <summary>Magazines: rounds capacity and per-round weight.</summary>
	int MagazineCapacity = 0,
	float RoundWeightKg = 0f,
	/// <summary>Ammo and magazines: caliber string used to match them.</summary>
	string? Caliber = null,
	/// <summary>Ammo: the AmmoData id this stack represents.</summary>
	string? AmmoId = null,
	/// <summary>Trade value in currency units; 0 means not sellable (GDD s13).</summary>
	int BaseValue = 0,
	/// <summary>Armor and helmets: full durability, so wear can price them down; 0 for everything else.</summary>
	float MaxDurability = 0f,
	/// <summary>False for money, ammo, medical, food, drink and the secure container (GDD s15).</summary>
	bool Insurable = true,
	/// <summary>Weapons: slot tree, default parts and base ergonomics (weapon modding).</summary>
	WeaponBuildSpec? Build = null,
	/// <summary>Weapon parts: interface tags, added slots and modifiers.</summary>
	PartSpec? Part = null);

/// <summary>One concrete item in the world, a grid or a slot: spec plus mutable state.</summary>
public sealed class ItemInstance
{
	private static int _nextUid = 1;

	private ItemInstance(ItemSpec spec, int count)
	{
		Uid = _nextUid++;
		Spec = spec;
		Count = Math.Clamp(count, 1, Math.Max(1, spec.MaxStack));
		if (spec.Grids is { } grids)
			Grids = grids.Select(g => new InventoryGrid(g.Width, g.Height, GridRuleFor(spec.Category))).ToList();
	}

	public int Uid { get; }
	public ItemSpec Spec { get; }
	/// <summary>Stack size (ammo, meds); 1 for everything else.</summary>
	public int Count { get; set; }
	public bool Rotated { get; set; }
	/// <summary>Armor: remaining durability; negative means "full" (not yet set).</summary>
	public float Durability { get; set; } = -1f;
	/// <summary>Grids this item provides (rigs, backpacks, secure container).</summary>
	public List<InventoryGrid> Grids { get; } = new();
	/// <summary>Magazines: loaded rounds as ammo ids, last is fed first.</summary>
	public List<string> Rounds { get; } = new();
	/// <summary>Weapons: the magazine currently inserted (its weight counts with the weapon).</summary>
	public ItemInstance? InsertedMagazine { get; set; }
	/// <summary>Weapons: ammo id of the round in the chamber, if any.</summary>
	public string? Chambered { get; set; }
	/// <summary>Insured for the next raid (GDD s15); cleared at the end of every raid.</summary>
	public bool Insured { get; set; }
	/// <summary>Id of the trader that sold the insurance; null when not insured.</summary>
	public string? InsuredWith { get; set; }
	/// <summary>Not yours at raid start and kept at raid end (see <see cref="ProjectD.FoundInRaid"/>); quests can ask for found items.</summary>
	public bool FoundInRaid { get; set; }
	/// <summary>Carried into the current raid; set at raid start, cleared at raid end (saved, so a crash still knows).</summary>
	public bool BroughtIn { get; set; }
	/// <summary>Weapons and parts: attached parts keyed by slot id (each part may hold its own children).</summary>
	public Dictionary<string, ItemInstance> Parts { get; } = new();

	public int Width => Rotated ? Spec.Height : Spec.Width;
	public int Height => Rotated ? Spec.Width : Spec.Height;

	public static ItemInstance Create(ItemSpec spec, int count = 1) => new(spec, count);

	private static GridRule GridRuleFor(ItemCategory category) => category switch
	{
		ItemCategory.SecureContainer => GridRule.NoEwigstein,
		ItemCategory.Canister => GridRule.EwigsteinOnly,
		_ => GridRule.Any,
	};

	/// <summary>This item is a shard or a canister, or holds one (the secure container rejects all three).</summary>
	public bool HoldsEwigstein => Spec.Category is ItemCategory.Ewigstein or ItemCategory.Canister
		|| Grids.Any(g => g.Items.Any(i => i.HoldsEwigstein));

	/// <summary>Weight of this item with everything inside it.</summary>
	public float WeightKg
	{
		get
		{
			var w = Spec.WeightKg * Count + Rounds.Count * Spec.RoundWeightKg + (InsertedMagazine?.WeightKg ?? 0f)
				+ Parts.Values.Sum(part => part.WeightKg);
			foreach (var grid in Grids)
				w += grid.Items.Sum(i => i.WeightKg);
			return w;
		}
	}

	/// <summary>True if this item (or anything nested inside it) is the given grid's owner chain.</summary>
	public bool Contains(InventoryGrid grid)
		=> Grids.Contains(grid) || Grids.Any(g => g.Items.Any(i => i.Contains(grid)));
}

/// <summary>What a grid accepts beyond its size (M8e): the secure container refuses Ewigstein, a canister takes shards only.</summary>
public enum GridRule { Any, NoEwigstein, EwigsteinOnly }

/// <summary>A rectangular grid of cells holding rotated or unrotated items (GDD s10). Pure logic.</summary>
public sealed class InventoryGrid
{
	private readonly List<(ItemInstance Item, int X, int Y)> _entries = new();

	public InventoryGrid(int width, int height, GridRule rule = GridRule.Any)
	{
		Width = width;
		Height = height;
		Rule = rule;
	}

	public GridRule Rule { get; }

	public int Width { get; }
	public int Height { get; }
	public IEnumerable<ItemInstance> Items => _entries.Select(e => e.Item);
	public int ItemCount => _entries.Count;

	public bool Contains(ItemInstance item) => _entries.Any(e => e.Item == item);

	public (int X, int Y)? PositionOf(ItemInstance item)
	{
		foreach (var e in _entries)
		{
			if (e.Item == item)
				return (e.X, e.Y);
		}
		return null;
	}

	public ItemInstance? ItemAt(int x, int y)
	{
		foreach (var (item, ix, iy) in _entries)
		{
			if (x >= ix && x < ix + item.Width && y >= iy && y < iy + item.Height)
				return item;
		}
		return null;
	}

	/// <summary>Whether the item fits at the cell using its current rotation (ignoring itself).</summary>
	public bool CanPlace(ItemInstance item, int x, int y)
	{
		if (x < 0 || y < 0 || x + item.Width > Width || y + item.Height > Height)
			return false;
		if (Rule == GridRule.NoEwigstein && item.HoldsEwigstein)
			return false;
		if (Rule == GridRule.EwigsteinOnly && item.Spec.Category != ItemCategory.Ewigstein)
			return false;
		foreach (var (other, ox, oy) in _entries)
		{
			if (other == item)
				continue;
			var overlapX = x < ox + other.Width && ox < x + item.Width;
			var overlapY = y < oy + other.Height && oy < y + item.Height;
			if (overlapX && overlapY)
				return false;
		}
		return true;
	}

	public bool TryPlace(ItemInstance item, int x, int y)
	{
		if (!CanPlace(item, x, y))
			return false;
		_entries.RemoveAll(e => e.Item == item);
		_entries.Add((item, x, y));
		return true;
	}

	/// <summary>Finds the first free spot, trying the item's rotation then the rotated one.</summary>
	public bool TryPlaceAnywhere(ItemInstance item, bool allowRotate = true)
	{
		var original = item.Rotated;
		for (var pass = 0; pass < (allowRotate ? 2 : 1); pass++)
		{
			item.Rotated = pass == 0 ? original : !original;
			for (var y = 0; y <= Height - item.Height; y++)
			{
				for (var x = 0; x <= Width - item.Width; x++)
				{
					if (TryPlace(item, x, y))
						return true;
				}
			}
		}
		item.Rotated = original;
		return false;
	}

	public bool Remove(ItemInstance item) => _entries.RemoveAll(e => e.Item == item) > 0;

	/// <summary>
	/// Merges as much of a stackable item as fits into existing stacks of the same type.
	/// Returns what is left over (0 means fully merged; the item should then be discarded).
	/// </summary>
	public int MergeInto(ItemInstance item)
	{
		if (item.Spec.MaxStack <= 1)
			return item.Count;
		foreach (var other in Items)
		{
			if (other == item || other.Spec.Id != item.Spec.Id || other.Count >= other.Spec.MaxStack)
				continue;
			var moved = Math.Min(item.Count, other.Spec.MaxStack - other.Count);
			if (moved > 0)
				ProjectD.FoundInRaid.Merge(other, item);
			other.Count += moved;
			item.Count -= moved;
			if (item.Count == 0)
				break;
		}
		return item.Count;
	}
}
