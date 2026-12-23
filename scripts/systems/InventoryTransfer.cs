namespace ProjectD;

public enum TransferKind { Done, Refused, LoadMagazine }

/// <summary>What a move did. <see cref="TransferKind.LoadMagazine"/>: the caller starts the timed load of <see cref="Magazine"/>.</summary>
public readonly record struct TransferResult(TransferKind Kind, string? ReasonKey = null, ItemInstance? Magazine = null)
{
	public static readonly TransferResult Done = new(TransferKind.Done);

	public static TransferResult Refused(string? reasonKey = null) => new(TransferKind.Refused, reasonKey);

	public static TransferResult Of(bool done) => done ? Done : Refused();

	public bool IsDone => Kind == TransferKind.Done;
}

/// <summary>
/// Every move that is more than a grid-to-grid move (inventory transfer spec s2): ammo onto a magazine, gear off a searched
/// body's worn slot, taking from a world container, picking up from the ground. A failed move leaves both inventories as
/// they were. The screens and the player call it; none of them change grids directly for these moves. Pure logic.
/// </summary>
public static class InventoryTransfer
{
	/// <summary>
	/// Drops an item onto a grid cell. <paramref name="under"/> is the item under the cursor (ammo on a magazine loads it);
	/// <paramref name="fromBody"/> is the searched body whose worn slot the item comes from, if any.
	/// </summary>
	public static TransferResult ToGrid(CharacterInventory inv, ItemInstance item, ItemLocation from, CharacterInventory? fromBody,
		InventoryGrid dest, int x, int y, ItemInstance? under = null)
	{
		if (under is not null && under != item && MagazineLoader.CanLoad(under, item))
			return new TransferResult(TransferKind.LoadMagazine, Magazine: under);
		if (fromBody is not null && from.Slot is { } bodySlot)
		{
			if (!dest.CanPlace(item, x, y) || !fromBody.Remove(item))
				return TransferResult.Refused();
			if (dest.TryPlace(item, x, y))
				return TransferResult.Done;
			fromBody.TryEquip(item, bodySlot);
			return TransferResult.Refused();
		}
		return TransferResult.Of(inv.TryMoveToGrid(item, from, dest, x, y));
	}

	/// <summary>
	/// Drops an item onto an equipment slot. <paramref name="destBody"/>: the slot is a searched body's, which only gives.
	/// </summary>
	public static TransferResult ToSlot(CharacterInventory inv, ItemInstance item, ItemLocation from, CharacterInventory? fromBody,
		EquipSlot dest, CharacterInventory? destBody = null)
	{
		if (destBody is not null)
			return TransferResult.Refused();
		if (fromBody is not null && from.Slot is { } bodySlot)
		{
			if (!CharacterInventory.SlotAccepts(dest, item.Spec) || inv.InSlot(dest) is not null || !fromBody.Remove(item))
				return TransferResult.Refused();
			if (inv.TryEquip(item, dest))
				return TransferResult.Done;
			fromBody.TryEquip(item, bodySlot);
			return TransferResult.Refused();
		}
		return TransferResult.Of(inv.TryEquipFrom(item, from, dest));
	}

	/// <summary>
	/// Double-click on a searched body's worn item or a world container's item: into your storage, else into the same free
	/// slot (body). Nothing moves when there is no room.
	/// </summary>
	public static TransferResult Take(CharacterInventory inv, ItemInstance item, ItemLocation from, CharacterInventory? fromBody)
	{
		if (fromBody is null || from.Slot is not { } bodySlot)
			return TransferResult.Of(inv.TryTake(item, from));
		if (!fromBody.Remove(item))
			return TransferResult.Refused();
		if (inv.TryAutoStore(item)
			|| CharacterInventory.SlotAccepts(bodySlot, item.Spec) && inv.InSlot(bodySlot) is null && inv.TryEquip(item, bodySlot))
			return TransferResult.Done;
		fromBody.TryEquip(item, bodySlot);
		return TransferResult.Refused();
	}

	/// <summary>An item from the ground: into pockets, rig or backpack, else equipped if only its slot is free.</summary>
	public static TransferResult PickUp(CharacterInventory inv, ItemInstance item)
	{
		if (inv.TryAutoStore(item))
			return TransferResult.Done;
		var action = InventoryActions.Quick(inv, item, null);
		if (action is { Kind: QuickActionKind.Equip, Slot: { } slot } && inv.InSlot(slot) is null && inv.TryEquip(item, slot))
			return TransferResult.Done;
		return TransferResult.Refused("msg.pickup.no_room");
	}
}
