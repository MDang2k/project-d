using System.Linq;
using Xunit;

namespace ProjectD.Tests;

public class RaidRecoveryTests
{
	private static ItemInstance Item(string id, ItemCategory cat, int w = 1, int h = 1, GridSize[]? grids = null)
		=> ItemInstance.Create(new ItemSpec(id, "n", cat, w, h, 1f, Grids: grids));

	[Fact]
	public void SaveWrittenMidRaidCountsAsDeathAndKeepsOnlyTheSecureContainer()
	{
		var inv = new CharacterInventory();
		var secure = Item("secure", ItemCategory.SecureContainer, 2, 2, new[] { new GridSize(2, 2) });
		inv.TryEquip(secure, EquipSlot.SecureContainer);
		secure.Grids[0].TryPlaceAnywhere(Item("note", ItemCategory.Misc));
		inv.TryEquip(Item("vest", ItemCategory.Armor, 3, 3), EquipSlot.Vest);
		inv.TryAutoStore(Item("bandage", ItemCategory.Medical));
		var run = new RunProgress();
		run.Restore(inv, 3, 2, 0, 1);

		Assert.NotNull(RaidRecovery.Apply(true, run, new GameProfile(), _ => null, () => 0.0));

		Assert.Equal(4, run.Raids);
		Assert.Equal(1, run.Deaths);
		Assert.Equal(new[] { "secure", "note" }, run.Inventory!.AllItems().Select(i => i.Spec.Id).ToArray());
	}

	[Fact]
	public void CleanSaveIsLeftAlone()
	{
		var run = new RunProgress();
		run.Restore(new CharacterInventory(), 3, 2, 0, 1);
		Assert.Null(RaidRecovery.Apply(false, run, new GameProfile(), _ => null, () => 0.0));
		Assert.Equal(3, run.Raids);
	}

	[Fact]
	public void RaidInProgressWithNoSavedGearStillCountsTheDeath()
	{
		var run = new RunProgress();
		Assert.NotNull(RaidRecovery.Apply(true, run, new GameProfile(), _ => null, () => 0.0));
		Assert.NotNull(run.Inventory);
		Assert.Equal(1, run.Deaths);
	}
}
