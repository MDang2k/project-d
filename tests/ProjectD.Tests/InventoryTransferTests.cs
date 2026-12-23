using System.Linq;
using Xunit;

namespace ProjectD.Tests;

/// <summary>Inventory transfer spec s2 and s4: each move, each refusal, and rollback leaving both inventories as before.</summary>
public class InventoryTransferTests
{
	private static readonly ItemSpec Rifle = new("ak", "ak", ItemCategory.Weapon, 5, 2, 3.6f, WeaponClass: WeaponClass.Primary);
	private static readonly ItemSpec Vest = new("vest", "vest", ItemCategory.Armor, 3, 3, 4f);
	private static readonly ItemSpec Helmet = new("helmet", "helmet", ItemCategory.Helmet, 2, 2, 1f);
	private static readonly ItemSpec Pack = new("pack", "pack", ItemCategory.Backpack, 4, 4, 1f, Grids: new[] { new GridSize(6, 6) });
	private static readonly ItemSpec Watch = new("watch", "watch", ItemCategory.Misc, 1, 1, 0.1f);
	private static readonly ItemSpec Mag = new("mag", "mag", ItemCategory.Magazine, 1, 2, 0.2f, MagazineCapacity: 10,
		RoundWeightKg: 0.01f, Caliber: "7.62x39");
	private static readonly ItemSpec Ammo = new("ammo_ball", "ammo", ItemCategory.Ammo, 1, 1, 0.01f, 60, Caliber: "7.62x39", AmmoId: "ball");

	private static ItemInstance I(ItemSpec spec, int count = 1) => ItemInstance.Create(spec, count);

	private static (CharacterInventory Inv, InventoryGrid Pack) WithPack()
	{
		var inv = new CharacterInventory();
		var pack = I(Pack);
		Assert.True(inv.TryEquip(pack, EquipSlot.Backpack));
		return (inv, pack.Grids[0]);
	}

	/// <summary>No storage at all: pockets filled with watches, no rig or backpack.</summary>
	private static CharacterInventory Full()
	{
		var inv = new CharacterInventory();
		while (inv.TryAutoStore(I(Watch))) { }
		return inv;
	}

	private static (CharacterInventory Body, ItemInstance Worn) BodyWearing(ItemSpec spec, EquipSlot slot)
	{
		var body = new CharacterInventory();
		var worn = I(spec);
		Assert.True(body.TryEquip(worn, slot));
		return (body, worn);
	}

	private static string[] Ids(CharacterInventory inv) => inv.AllItems().Select(i => i.Spec.Id).OrderBy(i => i).ToArray();

	[Fact]
	public void AmmoDroppedOnAMagazineAsksForTheTimedLoad()
	{
		var (inv, pack) = WithPack();
		var mag = I(Mag);
		Assert.True(pack.TryPlace(mag, 0, 0));
		var ammo = I(Ammo, 20);
		Assert.True(inv.TryAutoStore(ammo));
		var result = InventoryTransfer.ToGrid(inv, ammo, new ItemLocation(null, inv.Pockets[0]), null, pack, 0, 0, under: mag);
		Assert.Equal(TransferKind.LoadMagazine, result.Kind);
		Assert.Same(mag, result.Magazine);
		Assert.Empty(mag.Rounds); // the node runs the load
	}

	[Fact]
	public void WrongAmmoOnAMagazineIsAnOrdinaryMove()
	{
		var (inv, pack) = WithPack();
		var mag = I(Mag);
		Assert.True(pack.TryPlace(mag, 0, 0));
		var other = I(new ItemSpec("ammo_9", "9mm", ItemCategory.Ammo, 1, 1, 0.01f, 60, Caliber: "9x19", AmmoId: "nine"), 5);
		Assert.True(inv.TryAutoStore(other));
		var result = InventoryTransfer.ToGrid(inv, other, new ItemLocation(null, inv.Pockets[0]), null, pack, 0, 0, under: mag);
		Assert.Equal(TransferKind.Refused, result.Kind); // the cell is taken
	}

	[Fact]
	public void BodySlotToYourGrid()
	{
		var (inv, pack) = WithPack();
		var (body, vest) = BodyWearing(Vest, EquipSlot.Vest);
		Assert.True(InventoryTransfer.ToGrid(inv, vest, new ItemLocation(EquipSlot.Vest, null), body, pack, 0, 0).IsDone);
		Assert.Null(body.InSlot(EquipSlot.Vest));
		Assert.Equal((0, 0), pack.PositionOf(vest));
	}

	[Fact]
	public void BodySlotToAGridWithNoRoomLeavesTheBodyAsItWas()
	{
		var (inv, pack) = WithPack();
		Assert.True(pack.TryPlace(I(Watch), 1, 1));
		var (body, vest) = BodyWearing(Vest, EquipSlot.Vest);
		Assert.False(InventoryTransfer.ToGrid(inv, vest, new ItemLocation(EquipSlot.Vest, null), body, pack, 0, 0).IsDone);
		Assert.Same(vest, body.InSlot(EquipSlot.Vest));
		Assert.Equal(new[] { "pack", "watch" }, Ids(inv));
	}

	[Fact]
	public void BodySlotToYourSlot()
	{
		var inv = new CharacterInventory();
		var (body, helmet) = BodyWearing(Helmet, EquipSlot.Head);
		Assert.True(InventoryTransfer.ToSlot(inv, helmet, new ItemLocation(EquipSlot.Head, null), body, EquipSlot.Head).IsDone);
		Assert.Same(helmet, inv.InSlot(EquipSlot.Head));
		Assert.Null(body.InSlot(EquipSlot.Head));
	}

	[Fact]
	public void BodySlotToATakenOrWrongSlotIsRefusedAndNothingMoves()
	{
		var inv = new CharacterInventory();
		var mine = I(Helmet);
		Assert.True(inv.TryEquip(mine, EquipSlot.Head));
		var (body, helmet) = BodyWearing(Helmet, EquipSlot.Head);
		Assert.False(InventoryTransfer.ToSlot(inv, helmet, new ItemLocation(EquipSlot.Head, null), body, EquipSlot.Head).IsDone);
		Assert.False(InventoryTransfer.ToSlot(inv, helmet, new ItemLocation(EquipSlot.Head, null), body, EquipSlot.Vest).IsDone);
		Assert.Same(mine, inv.InSlot(EquipSlot.Head));
		Assert.Same(helmet, body.InSlot(EquipSlot.Head));
	}

	[Fact]
	public void ABodysSlotOnlyGives()
	{
		var inv = new CharacterInventory();
		var mine = I(Helmet);
		Assert.True(inv.TryEquip(mine, EquipSlot.Head));
		var body = new CharacterInventory();
		Assert.False(InventoryTransfer.ToSlot(inv, mine, new ItemLocation(EquipSlot.Head, null), null, EquipSlot.Head, destBody: body).IsDone);
		Assert.Same(mine, inv.InSlot(EquipSlot.Head));
		Assert.Null(body.InSlot(EquipSlot.Head));
	}

	[Fact]
	public void YourOwnMovesStillWork()
	{
		var (inv, pack) = WithPack();
		var watch = I(Watch);
		Assert.True(inv.TryAutoStore(watch));
		Assert.True(InventoryTransfer.ToGrid(inv, watch, new ItemLocation(null, inv.Pockets[0]), null, pack, 3, 3).IsDone);
		Assert.Equal((3, 3), pack.PositionOf(watch));
		var rifle = I(Rifle);
		Assert.True(pack.TryPlace(rifle, 0, 0));
		Assert.True(InventoryTransfer.ToSlot(inv, rifle, new ItemLocation(null, pack), null, EquipSlot.Primary).IsDone);
		Assert.Same(rifle, inv.InSlot(EquipSlot.Primary));
	}

	[Fact]
	public void TakeFromABodyStoresElseEquipsInTheSameSlot()
	{
		var (inv, _) = WithPack();
		var (vestBody, vest) = BodyWearing(Vest, EquipSlot.Vest);
		Assert.True(InventoryTransfer.Take(inv, vest, new ItemLocation(EquipSlot.Vest, null), vestBody).IsDone);
		Assert.Contains(vest, inv.AllItems());

		var full = Full();
		var (helmetBody, helmet) = BodyWearing(Helmet, EquipSlot.Head);
		Assert.True(InventoryTransfer.Take(full, helmet, new ItemLocation(EquipSlot.Head, null), helmetBody).IsDone);
		Assert.Same(helmet, full.InSlot(EquipSlot.Head));
	}

	[Fact]
	public void TakeFromABodyWithNoRoomPutsItBack()
	{
		var full = Full();
		Assert.True(full.TryEquip(I(Vest), EquipSlot.Vest));
		var before = Ids(full);
		var (body, vest) = BodyWearing(Vest, EquipSlot.Vest);
		Assert.False(InventoryTransfer.Take(full, vest, new ItemLocation(EquipSlot.Vest, null), body).IsDone);
		Assert.Same(vest, body.InSlot(EquipSlot.Vest));
		Assert.Equal(before, Ids(full));
	}

	[Fact]
	public void TakeFromAContainer()
	{
		var (inv, _) = WithPack();
		var container = new LootContainerModel(3, 3, 0f, 0f);
		var watch = I(Watch);
		Assert.True(container.Grid.TryPlaceAnywhere(watch));
		Assert.True(InventoryTransfer.Take(inv, watch, new ItemLocation(null, container.Grid), null).IsDone);
		Assert.Empty(container.Grid.Items);
		Assert.Contains(watch, inv.AllItems());
	}

	[Fact]
	public void TakeFromAContainerWithNoRoomLeavesItThere()
	{
		var full = Full();
		var container = new LootContainerModel(3, 3, 0f, 0f);
		var watch = I(Watch);
		Assert.True(container.Grid.TryPlaceAnywhere(watch));
		Assert.False(InventoryTransfer.Take(full, watch, new ItemLocation(null, container.Grid), null).IsDone);
		Assert.Contains(watch, container.Grid.Items);
	}

	[Fact]
	public void PickUpStoresElseEquipsElseRefusesWithAReason()
	{
		var (inv, _) = WithPack();
		var watch = I(Watch);
		Assert.True(InventoryTransfer.PickUp(inv, watch).IsDone);
		Assert.Contains(watch, inv.AllItems());

		var full = Full();
		var rifle = I(Rifle);
		Assert.True(InventoryTransfer.PickUp(full, rifle).IsDone);
		Assert.Same(rifle, full.InSlot(EquipSlot.Primary));

		Assert.True(InventoryTransfer.PickUp(full, I(Rifle)).IsDone); // the secondary slot
		var refused = InventoryTransfer.PickUp(full, I(Rifle));
		Assert.Equal(TransferKind.Refused, refused.Kind);
		Assert.Equal("msg.pickup.no_room", refused.ReasonKey);
	}
}
