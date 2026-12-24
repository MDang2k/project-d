using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text.Json.Nodes;
using Xunit;

namespace ProjectD.Tests;

/// <summary>Inventory transfer spec s1 and s4: found in raid = not yours at raid start and kept at raid end.</summary>
public class FoundInRaidTests
{
	private static readonly ItemSpec Rifle = new("ak", "ak", ItemCategory.Weapon, 5, 2, 3.6f, WeaponClass: WeaponClass.Primary);
	private static readonly ItemSpec Pack = new("pack", "pack", ItemCategory.Backpack, 4, 4, 1f, Grids: new[] { new GridSize(6, 6) });
	private static readonly ItemSpec Secure = new("secure", "secure", ItemCategory.SecureContainer, 2, 2, 0.5f,
		Grids: new[] { new GridSize(3, 3) }, Insurable: false);
	private static readonly ItemSpec Bandage = new("bandage", "bandage", ItemCategory.Medical, 1, 1, 0.1f, 10);
	private static readonly ItemSpec Watch = new("watch", "watch", ItemCategory.Misc, 1, 1, 0.1f);
	private static readonly ItemSpec Note = new("note", "note", ItemCategory.Knowledge, 1, 1, 0.05f);
	private static readonly ItemSpec Mag = new("mag", "mag", ItemCategory.Magazine, 1, 2, 0.2f, MagazineCapacity: 10,
		RoundWeightKg: 0.01f, Caliber: "7.62x39");
	private static readonly ItemSpec Ammo = new("ammo_ball", "ammo", ItemCategory.Ammo, 1, 1, 0.01f, 60, Caliber: "7.62x39", AmmoId: "ball");

	private static ItemInstance I(ItemSpec spec, int count = 1) => ItemInstance.Create(spec, count);

	/// <summary>A rifle, a backpack with a bandage stack, and a secure container with a watch: all yours, raid started.</summary>
	private static (CharacterInventory Inv, ItemInstance Rifle, ItemInstance Secure) Started()
	{
		var inv = new CharacterInventory();
		var rifle = I(Rifle);
		Assert.True(inv.TryEquip(rifle, EquipSlot.Primary));
		var pack = I(Pack);
		Assert.True(inv.TryEquip(pack, EquipSlot.Backpack));
		Assert.True(pack.Grids[0].TryPlaceAnywhere(I(Bandage, 2)));
		var secure = I(Secure);
		Assert.True(inv.TryEquip(secure, EquipSlot.SecureContainer));
		Assert.True(secure.Grids[0].TryPlaceAnywhere(I(Watch)));
		FoundInRaid.OnRaidStart(inv);
		return (inv, rifle, secure);
	}

	private static RaidEndSummary End(RaidOutcome outcome, CharacterInventory inv)
		=> RaidEnd.Settle(new RaidEndInput(outcome, inv, () => 0.0, _ => null), new GameProfile(), new RunProgress());

	private static ItemInstance Find(CharacterInventory inv, string id) => FoundInRaid.Carried(inv).First(i => i.Spec.Id == id);

	[Fact]
	public void RaidStartMarksEverythingCarriedNestedContentsIncluded()
	{
		var (inv, _, _) = Started();
		Assert.All(FoundInRaid.Carried(inv), i => Assert.True(i.BroughtIn));
		Assert.Equal(5, FoundInRaid.Carried(inv).Count());
	}

	[Fact]
	public void AnExtractionFlagsContainerBodyAndGroundItemsButNotYourOwnRePickedRifle()
	{
		var (inv, rifle, _) = Started();
		var container = new LootContainerModel(4, 4, 0f, 0f);
		var fromContainer = I(Watch);
		Assert.True(container.Grid.TryPlaceAnywhere(fromContainer));
		Assert.True(InventoryTransfer.Take(inv, fromContainer, new ItemLocation(null, container.Grid), null).IsDone);
		var body = new CharacterInventory();
		var vest = I(new ItemSpec("vest", "vest", ItemCategory.Armor, 3, 3, 4f));
		Assert.True(body.TryEquip(vest, EquipSlot.Vest));
		Assert.True(InventoryTransfer.ToSlot(inv, vest, new ItemLocation(EquipSlot.Vest, null), body, EquipSlot.Vest).IsDone);
		var document = I(Note);
		Assert.True(InventoryTransfer.PickUp(inv, document).IsDone);
		Assert.True(inv.Remove(rifle)); // dropped on the ground...
		Assert.True(InventoryTransfer.PickUp(inv, rifle).IsDone); // ...and picked up again

		End(RaidOutcome.Extracted, inv);

		Assert.True(fromContainer.FoundInRaid);
		Assert.True(vest.FoundInRaid);
		Assert.True(document.FoundInRaid);
		Assert.False(rifle.FoundInRaid);
		Assert.False(Find(inv, "bandage").FoundInRaid);
		Assert.All(FoundInRaid.Carried(inv), i => Assert.False(i.BroughtIn));
	}

	[Fact]
	public void ADeathKeepsFoundStatusInTheSecureContainerOnlyAndClearsTheMarkOnLostGear()
	{
		var (inv, rifle, secure) = Started();
		var inSecure = I(Watch);
		Assert.True(secure.Grids[0].TryPlaceAnywhere(inSecure));
		var inPack = I(Watch);
		Assert.True(inv.InSlot(EquipSlot.Backpack)!.Grids[0].TryPlaceAnywhere(inPack));

		var end = End(RaidOutcome.Killed, inv);

		Assert.True(inSecure.FoundInRaid);
		Assert.False(secure.Grids[0].Items.Single(i => i != inSecure).FoundInRaid); // your own watch stays yours
		Assert.Contains(inPack, end.Lost.SelectMany(FoundInRaid.Walk));
		Assert.False(inPack.FoundInRaid);
		Assert.False(rifle.BroughtIn); // a nemesis wearing it gives it back found
		Assert.All(end.Lost.SelectMany(FoundInRaid.Walk), i => Assert.False(i.BroughtIn));
	}

	[Fact]
	public void MiaIsADeathForFoundStatus()
	{
		var (inv, _, secure) = Started();
		var inSecure = I(Watch);
		Assert.True(secure.Grids[0].TryPlaceAnywhere(inSecure));
		End(RaidOutcome.Mia, inv);
		Assert.True(inSecure.FoundInRaid);
	}

	[Fact]
	public void CrashRecoveryEqualsDeathBecauseTheMarkIsSaved()
	{
		var (inv, _, secure) = Started();
		var inSecure = I(Watch);
		Assert.True(secure.Grids[0].TryPlaceAnywhere(inSecure));
		var run = new RunProgress();
		run.Restore(inv, 0, 0, 0, 0);
		var json = SaveSerializer.ToJson(run, new GameProfile(), inv, true);
		var lookup = new Dictionary<string, ItemSpec> { ["ak"] = Rifle, ["pack"] = Pack, ["secure"] = Secure, ["bandage"] = Bandage, ["watch"] = Watch };
		var loaded = SaveSerializer.ReadFresh(json, () => new GameProfile(), id => lookup.GetValueOrDefault(id));

		RaidRecovery.Apply(loaded.Header.RaidInProgress, loaded.Run, loaded.Profile, _ => null, () => 0.0);

		var watches = loaded.Run.Inventory!.InSlot(EquipSlot.SecureContainer)!.Grids[0].Items.ToList();
		Assert.Equal(2, watches.Count);
		Assert.Single(watches, w => w.FoundInRaid); // the one found this raid, not the one brought in
		Assert.All(FoundInRaid.Carried(loaded.Run.Inventory), i => Assert.False(i.BroughtIn));
	}

	[Fact]
	public void MergingABroughtInStackWithAFoundOneGivesABroughtInStack()
	{
		var (inv, _, _) = Started();
		var own = Find(inv, "bandage");
		var looted = I(Bandage, 3);
		var grid = inv.InSlot(EquipSlot.Backpack)!.Grids[0];
		var (x, y) = grid.PositionOf(own)!.Value;
		var ground = new InventoryGrid(2, 2);
		Assert.True(ground.TryPlaceAnywhere(looted));
		Assert.True(inv.TryMoveToGrid(looted, new ItemLocation(null, ground), grid, x, y));
		Assert.Equal(5, own.Count);
		End(RaidOutcome.Extracted, inv);
		Assert.False(own.FoundInRaid);
	}

	[Fact]
	public void MergingAFoundStackWithAnUnfoundOneInTheStashIsNotFound()
	{
		var stash = new InventoryGrid(4, 4);
		var bought = I(Bandage, 2);
		Assert.True(stash.TryPlaceAnywhere(bought));
		var found = I(Bandage, 2);
		found.FoundInRaid = true;
		Assert.Equal(0, stash.MergeInto(found));
		Assert.False(bought.FoundInRaid);
	}

	[Fact]
	public void YourRoundsInAFoundMagazineLeaveTheMagazineFoundAndTheRoundsYours()
	{
		var (inv, _, _) = Started();
		var mag = I(Mag);
		Assert.True(InventoryTransfer.PickUp(inv, mag).IsDone);
		var ammo = I(Ammo, 5);
		ammo.BroughtIn = true;
		var loader = new MagazineLoader(0.1f);
		Assert.True(loader.StartLoad(mag, ammo));
		for (var i = 0; i < 10; i++)
			loader.Update(0.11f);
		Assert.Equal(5, mag.Rounds.Count);
		var unloaded = FoundInRaid.Unloaded(I(Ammo, 5)); // what the player node makes of the rounds it takes out
		Assert.True(inv.TryAutoStore(unloaded));

		End(RaidOutcome.Extracted, inv);

		Assert.True(mag.FoundInRaid);
		Assert.False(unloaded.FoundInRaid);
	}

	[Fact]
	public void FoundOnceIsFoundForGood()
	{
		var (inv, rifle, _) = Started();
		rifle.FoundInRaid = true; // found on an earlier raid, brought in this one
		End(RaidOutcome.Extracted, inv);
		Assert.True(rifle.FoundInRaid);
	}

	[Fact]
	public void AnOldMidRaidSaveMarksEverythingCarriedOnMigration()
	{
		var root = JsonNode.Parse(File.ReadAllText(Path.Combine(AppContext.BaseDirectory, "fixtures", "save_v10.json")))!.AsObject();
		root["raidInProgress"] = true;
		var migrated = SaveMigrator.Default.Migrate(root.ToJsonString());
		var items = CountItems(migrated["character"], marked: false);
		Assert.True(items > 1);
		Assert.Equal(items, CountItems(migrated["character"], marked: true));
		Assert.DoesNotContain("broughtIn", migrated["stash"]!.ToJsonString());
		Assert.Equal(SaveSerializer.CurrentVersion, (int)migrated["version"]!);
	}

	[Fact]
	public void AnOldCleanSaveGainsNoMarks()
	{
		var json = File.ReadAllText(Path.Combine(AppContext.BaseDirectory, "fixtures", "save_v10.json"));
		Assert.DoesNotContain("broughtIn", SaveMigrator.Default.Migrate(json).ToJsonString());
	}

	/// <summary>Item objects under this node; with <paramref name="marked"/> only those with broughtIn true.</summary>
	private static int CountItems(JsonNode? node, bool marked) => node switch
	{
		JsonObject o => (o.ContainsKey("id") && o.ContainsKey("count") && (!marked || o["broughtIn"]?.GetValue<bool>() == true) ? 1 : 0)
			+ o.Sum(kv => CountItems(kv.Value, marked)),
		JsonArray a => a.Sum(n => CountItems(n, marked)),
		_ => 0,
	};
}
