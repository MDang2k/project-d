using System;
using System.Collections.Generic;
using System.Linq;
using System.Text.Json;
using System.Text.Json.Nodes;

namespace ProjectD;

/// <summary>
/// One piece of saved state (save parts spec s1): it writes and reads its own top-level keys of the save JSON.
/// Adding a profile feature means one part and one line in <see cref="SaveParts.For"/>.
/// </summary>
public interface ISavePart
{
	void Write(JsonObject root);

	/// <summary>Reads into fresh objects. Throws when the data is unusable: the whole file then counts as unreadable.</summary>
	void Read(JsonObject root, LoadContext ctx);
}

/// <summary>Everything one load needs besides the JSON: item lookup, warnings, and parts that no longer fit their slot.</summary>
public sealed class LoadContext(Func<string, ItemSpec?> lookup, List<string> warnings)
{
	public Func<string, ItemSpec?> Lookup { get; } = lookup;

	public List<string> Warnings { get; } = warnings;

	/// <summary>Parts that no longer fit their slot after a spec change; the serializer puts them in the stash after every part has read.</summary>
	public List<ItemInstance> Detached { get; } = new();

	public CharacterInventory Character(CharacterSave save)
	{
		if (save.Slots is null || save.Pockets is null)
			throw new JsonException("save character is missing slots or pockets");
		// Pocket layout is a design constant, not save data: use the current one and re-place the items.
		var inv = new CharacterInventory();
		for (var i = 0; i < save.Pockets.Count; i++)
		{
			if (i >= inv.Pockets.Count)
			{
				Validate(save.Pockets[i]);
				Warnings.Add($"pocket {i} no longer exists, its items were dropped");
				continue;
			}
			PlaceAll(inv.Pockets[i], save.Pockets[i]);
		}
		foreach (var (key, itemSave) in save.Slots)
		{
			if (!Enum.TryParse<EquipSlot>(key, out var slot))
			{
				Validate(itemSave);
				Warnings.Add($"unknown equipment slot '{key}' dropped");
				continue;
			}
			if (Item(itemSave) is { } item && !inv.TryEquip(item, slot))
				Warnings.Add($"'{item.Spec.Id}' no longer fits slot {slot}, dropped");
		}
		return inv;
	}

	public void PlaceAll(InventoryGrid grid, GridSave? save)
	{
		Validate(save);
		foreach (var placed in save!.Items)
		{
			if (Item(placed?.Item) is not { } item)
				continue;
			if (!grid.TryPlace(item, placed!.X, placed.Y))
				Warnings.Add($"'{item.Spec.Id}' no longer fits at {placed.X},{placed.Y}, dropped");
		}
	}

	public ItemInstance? Item(ItemSave? save)
	{
		Validate(save);
		if (Lookup(save!.Id) is not { } spec)
		{
			Warnings.Add($"unknown item '{save.Id}' dropped");
			return null;
		}
		var item = ItemInstance.Create(spec, save.Count);
		item.Rotated = save.Rotated;
		item.Durability = save.Durability;
		if (save.Rounds is not null)
			item.Rounds.AddRange(save.Rounds);
		if (save.Magazine is not null)
			item.InsertedMagazine = Item(save.Magazine);
		item.Chambered = save.Chambered;
		item.Insured = save.Insured;
		item.InsuredWith = save.InsuredWith;
		item.FoundInRaid = save.FoundInRaid;
		item.BroughtIn = save.BroughtIn == true;
		foreach (var (slotId, partSave) in save.Parts ?? new Dictionary<string, ItemSave>())
		{
			if (Item(partSave) is not { } part)
				continue;
			if (!WeaponBuild.Attach(item, slotId, part))
			{
				Warnings.Add($"part '{part.Spec.Id}' no longer fits slot '{slotId}' of '{item.Spec.Id}', detached");
				Detached.Add(part);
			}
		}
		// A weapon whose spec gained a required slot gets the default part for it.
		WeaponBuild.ApplyDefaults(item, id => Lookup(id) is { } partSpec ? ItemInstance.Create(partSpec) : null);
		if (save.Grids is not null)
		{
			for (var i = 0; i < save.Grids.Count; i++)
			{
				if (i < item.Grids.Count)
					PlaceAll(item.Grids[i], save.Grids[i]);
				else
					Validate(save.Grids[i]);
			}
		}
		return item;
	}

	// System.Text.Json does not enforce non-nullable members: a broken item or grid makes the file unreadable.
	private static void Validate(GridSave? grid)
	{
		if (grid?.Items is null)
			throw new JsonException("save grid has no items list");
	}

	private static void Validate(ItemSave? item)
	{
		if (item is null || string.IsNullOrEmpty(item.Id))
			throw new JsonException("save item has no id");
	}
}

/// <summary>Write side of items, grids and characters, shared by every part that saves gear.</summary>
public static class ItemSaves
{
	public static CharacterSave ToSave(CharacterInventory inv) => new(
		inv.EquippedItems.ToDictionary(kv => kv.Key.ToString(), kv => ToSave(kv.Value)),
		inv.Pockets.Select(ToSave).ToList());

	public static GridSave ToSave(InventoryGrid grid) => new(grid.Width, grid.Height,
		grid.Items.Select(i =>
		{
			var (x, y) = grid.PositionOf(i)!.Value;
			return new PlacedItemSave(x, y, ToSave(i));
		}).ToList());

	public static ItemSave ToSave(ItemInstance item) => new(
		item.Spec.Id, item.Count, item.Rotated, item.Durability,
		item.Rounds.Count > 0 ? item.Rounds.ToList() : null,
		item.InsertedMagazine is { } m ? ToSave(m) : null,
		item.Chambered,
		item.Grids.Count > 0 ? item.Grids.Select(ToSave).ToList() : null,
		item.Insured, item.InsuredWith, item.FoundInRaid,
		item.Parts.Count > 0 ? item.Parts.ToDictionary(kv => kv.Key, kv => ToSave(kv.Value)) : null,
		item.BroughtIn ? true : null);
}

/// <summary>JSON settings and key access shared by the parts. Keys are camelCase; null values are not written.</summary>
public static class SaveJson
{
	public static readonly JsonSerializerOptions Options = new()
	{
		PropertyNamingPolicy = JsonNamingPolicy.CamelCase,
		WriteIndented = true,
		DefaultIgnoreCondition = System.Text.Json.Serialization.JsonIgnoreCondition.WhenWritingNull,
	};

	public static T? Get<T>(JsonObject root, string key) => root[key] is { } node ? node.Deserialize<T>(Options) : default;

	public static void Put<T>(JsonObject root, string key, T? value)
	{
		if (value is not null)
			root[key] = JsonSerializer.SerializeToNode(value, Options);
	}
}
