using System.Collections.Generic;
using System.Linq;

namespace ProjectD;

/// <summary>
/// Found in raid (inventory transfer spec s1): an item is found when it was not yours at raid start and you kept it at raid
/// end, however you got it. Raid start marks everything carried <see cref="ItemInstance.BroughtIn"/>; raid end flags the
/// rest and clears the mark. When in doubt, not found. Pure logic.
/// </summary>
public static class FoundInRaid
{
	/// <summary>An item and everything in or on it: inserted magazine, attached parts, grid contents.</summary>
	public static IEnumerable<ItemInstance> Walk(ItemInstance item)
	{
		yield return item;
		if (item.InsertedMagazine is { } mag)
		{
			foreach (var i in Walk(mag))
				yield return i;
		}
		foreach (var part in item.Parts.Values)
		{
			foreach (var i in Walk(part))
				yield return i;
		}
		foreach (var grid in item.Grids)
		{
			foreach (var nested in grid.Items)
			{
				foreach (var i in Walk(nested))
					yield return i;
			}
		}
	}

	/// <summary>Everything a character carries: worn items and pockets, with their contents.</summary>
	public static IEnumerable<ItemInstance> Carried(CharacterInventory character)
		=> character.EquippedItems.Select(kv => kv.Value).Concat(character.Pockets.SelectMany(p => p.Items)).SelectMany(Walk);

	/// <summary>Raid start: everything carried was yours.</summary>
	public static void OnRaidStart(CharacterInventory carried)
	{
		foreach (var item in Carried(carried))
			item.BroughtIn = true;
	}

	/// <summary>
	/// Raid end, after the gear strip: an extraction flags every kept item that was not brought in; a death or MIA flags only
	/// the secure container's (it keeps what you put in it). Then the mark is cleared on what you kept and what you lost, so
	/// gear a nemesis takes comes back found when you take it back.
	/// </summary>
	public static void OnRaidEnd(RaidOutcome outcome, CharacterInventory carried, IEnumerable<ItemInstance> lost)
	{
		var kept = outcome == RaidOutcome.Extracted ? Carried(carried)
			: carried.InSlot(EquipSlot.SecureContainer) is { } secure ? Walk(secure) : Enumerable.Empty<ItemInstance>();
		foreach (var item in kept.Where(i => !i.BroughtIn))
			item.FoundInRaid = true;
		foreach (var item in Carried(carried).Concat(lost.SelectMany(Walk)))
			item.BroughtIn = false;
	}

	/// <summary>Two stacks became one: brought in if either was, found only if both were.</summary>
	public static void Merge(ItemInstance into, ItemInstance from)
	{
		into.BroughtIn |= from.BroughtIn;
		into.FoundInRaid &= from.FoundInRaid;
	}

	/// <summary>
	/// Rounds taken out of a magazine. Rounds carry no flag of their own inside it, so they come out as brought in: your
	/// rounds in a found magazine stay yours. ponytail: found rounds unloaded from a found magazine lose found too; track a
	/// flag per round if a quest ever asks for found ammo.
	/// </summary>
	public static ItemInstance Unloaded(ItemInstance stack)
	{
		stack.BroughtIn = true;
		return stack;
	}
}
