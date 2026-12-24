using System;
using System.Collections.Generic;
using System.Linq;
using Xunit;

namespace ProjectD.Tests;

/// <summary>Raid end spec s4: one scenario per way a raid ends, each checking the order-dependent rules.</summary>
public class RaidEndTests
{
	private static readonly ItemSpec Rifle = new("ak", "ak", ItemCategory.Weapon, 5, 2, 3.6f, WeaponClass: WeaponClass.Primary, BaseValue: 600);
	private static readonly ItemSpec Vest = new("vest", "vest", ItemCategory.Armor, 3, 3, 4f, BaseValue: 1000);
	private static readonly ItemSpec Rig = new("rig", "rig", ItemCategory.Rig, 3, 2, 1f, Grids: new[] { new GridSize(4, 3) });
	private static readonly ItemSpec Secure = new("secure", "secure", ItemCategory.SecureContainer, 2, 2, 0.5f,
		Grids: new[] { new GridSize(2, 2) }, Insurable: false);
	private static readonly ItemSpec Money = new(MoneyLedger.MoneyId, "money", ItemCategory.Misc, 1, 1, 0f, 50000, BaseValue: 1, Insurable: false);
	private static readonly ItemSpec NoteItem = new("note_item", "note", ItemCategory.Knowledge, 1, 1, 0.05f);
	private static readonly ItemSpec Bandage = new("bandage", "bandage", ItemCategory.Medical, 1, 1, 0.1f, 5);

	private static readonly KnowledgeSpec Note = new("note", KnowledgeKind.LabNote, "t", "x", "note_item", 0, Array.Empty<string>());
	private static readonly KnowledgeSpec Translating = new("old_note", KnowledgeKind.LabNote, "t", "x", "old_note_item", 3, Array.Empty<string>());

	private static readonly TraderSpec Qm = new("qm", "qm", TraderUnlock.Always, null, new[]
	{
		new TraderLevelSpec(new List<ListingSpec>(), new HashSet<ItemCategory>(), 1f, 0.5f, new List<BarterSpec>(), new InsuranceTerms(0.1f, 0.5f)),
	});

	private static readonly QuestSpec ExtractQuest = new("q_extract", "t", "d", "qm", 1, Array.Empty<string>(), null,
		new[] { new ObjectiveSpec(ObjectiveKind.Extract, ZoneId: "gate") }, Array.Empty<RewardSpec>());

	private static readonly SkillSpec Endurance = new("endurance", new[] { 0f, 100f, 250f, 450f, 700f, 1000f, 1400f, 1900f, 2500f, 3200f },
		new Dictionary<string, float> { ["sprint"] = 10f });

	private static TraderLevelSpec? LevelOf(string id) => id == "qm" ? Qm.Levels[0] : null;

	/// <summary>A profile with a translation running, an accepted extraction quest and a skill; a character with a rifle (insured),
	/// a vest, a rig with money and a document, and a secure container with money in it.</summary>
	private static (GameProfile Profile, RunProgress Run, CharacterInventory Carried) Setup()
	{
		var profile = new GameProfile { Side = PlayerSide.Allied };
		profile.Knowledge.Register(Note);
		profile.Knowledge.Register(Translating);
		profile.Knowledge.Unlock("old_note");
		Assert.True(profile.Knowledge.StartTranslation("old_note"));
		var quests = new[] { ExtractQuest };
		QuestEngine.Refresh(quests, profile.Quests, profile);
		Assert.True(QuestEngine.Accept(profile.Quests, ExtractQuest));
		profile.Skills.Register(Endurance);
		profile.Skills.BeginRaid();
		profile.Skills.Report("endurance", "sprint");

		var carried = new CharacterInventory();
		var rifle = ItemInstance.Create(Rifle);
		rifle.Insured = true;
		rifle.InsuredWith = "qm";
		carried.TryEquip(rifle, EquipSlot.Primary);
		carried.TryEquip(ItemInstance.Create(Vest), EquipSlot.Vest);
		var rig = ItemInstance.Create(Rig);
		carried.TryEquip(rig, EquipSlot.Rig);
		Assert.True(rig.Grids[0].TryPlaceAnywhere(ItemInstance.Create(Money, 500)));
		Assert.True(rig.Grids[0].TryPlaceAnywhere(ItemInstance.Create(NoteItem)));
		var secure = ItemInstance.Create(Secure);
		carried.TryEquip(secure, EquipSlot.SecureContainer);
		Assert.True(secure.Grids[0].TryPlaceAnywhere(ItemInstance.Create(Money, 1000)));
		Assert.True(secure.Grids[0].TryPlaceAnywhere(ItemInstance.Create(Bandage, 2)));
		var run = new RunProgress();
		run.Restore(carried, 2, 1, 1, 0);
		return (profile, run, carried);
	}

	private static RaidEndInput Input(RaidOutcome outcome, CharacterInventory carried) => new(outcome, carried, () => 0.0, LevelOf)
	{
		MapId = "map1",
		Quests = new[] { ExtractQuest },
	};

	private static int SecureMoney(CharacterInventory c) => MoneyLedger.Count(c.InSlot(EquipSlot.SecureContainer)!.Grids);

	private static void SecureKept(RunProgress run)
	{
		var secure = run.Inventory!.InSlot(EquipSlot.SecureContainer);
		Assert.NotNull(secure);
		Assert.Equal(1000, SecureMoney(run.Inventory));
		Assert.Contains(secure!.Grids[0].Items, i => i.Spec.Id == "bandage");
	}

	private static void CommonRules(RaidEndSummary end, GameProfile profile, RunProgress run)
	{
		SecureKept(run);
		Assert.Equal(10f, profile.Skills.Xp("endurance")); // XP is kept whatever the outcome
		Assert.False(profile.Skills.InRaid);
		Assert.Equal(2, profile.Knowledge.RaidsLeft("old_note")); // a translation counts down on every outcome
		Assert.Equal(3, run.Raids);
	}

	[Fact]
	public void ExtractedFreeKeepsEverythingUnlocksDocumentsAndAdvancesExtractionQuests()
	{
		var (profile, run, carried) = Setup();
		var end = RaidEnd.Settle(Input(RaidOutcome.Extracted, carried) with { ExtractedZoneId = "gate" }, profile, run);

		CommonRules(end, profile, run);
		Assert.Empty(end.Lost);
		Assert.Equal(2, run.Extractions);
		Assert.Same(carried, run.Inventory);
		Assert.Equal(1500, MoneyLedger.Count(carried.AllItems().SelectMany(i => i.Grids)));
		Assert.True(profile.Knowledge.IsUnlocked("note"));
		Assert.Equal(new[] { "note" }, end.KnowledgeUnlocked.Select(k => k.Id));
		Assert.NotEqual(QuestState.Active, profile.Quests.StateOf(ExtractQuest));
		Assert.Null(end.Nemesis);
		Assert.Empty(end.Insurance.Returned);
		Assert.False(carried.InSlot(EquipSlot.Primary)!.Insured); // unused insurance is wasted
	}

	[Fact]
	public void ExtractedPaidTakesTheCostFromCarriedStorageNeverTheSecureContainer()
	{
		var (profile, run, carried) = Setup();
		var end = RaidEnd.Settle(Input(RaidOutcome.Extracted, carried) with { ExtractedZoneId = "gate", PaidCost = 300 }, profile, run);

		CommonRules(end, profile, run);
		Assert.Equal(200, MoneyLedger.Count(carried.InSlot(EquipSlot.Rig)!.Grids));
	}

	[Fact]
	public void APaidExtractCostingMoreThanTheCarriedStorageHoldsLeavesTheSecureContainerAlone()
	{
		var (profile, run, carried) = Setup();
		RaidEnd.Settle(Input(RaidOutcome.Extracted, carried) with { ExtractedZoneId = "gate", PaidCost = 800 }, profile, run);
		Assert.Equal(1000, SecureMoney(carried));
	}

	[Fact]
	public void KilledByAnAiMakesANemesisThatHoldsTheLostGearMinusInsuranceReturns()
	{
		var (profile, run, carried) = Setup();
		var killer = new KillerInfo(Faction.Looters, null, "the signals hill", 12f, -40f, BodyPart.Head, 35f);
		var end = RaidEnd.Settle(Input(RaidOutcome.Killed, carried) with { Killer = killer }, profile, run);

		CommonRules(end, profile, run);
		Assert.Equal(2, run.Deaths);
		Assert.Contains(end.Lost, i => i.Spec.Id == "ak");
		Assert.Single(end.Insurance.Returned); // the insured rifle comes back (roll 0.0 under the 50% chance)
		var nemesis = Assert.Single(profile.Nemeses.All);
		Assert.Same(nemesis, end.Nemesis!.Nemesis);
		var gear = nemesis.Gear.AllItems().ToList();
		Assert.DoesNotContain(gear, i => end.Insurance.ReturnedOriginals.Contains(i));
		Assert.DoesNotContain(gear, i => i.Spec.Id == "ak");
		Assert.Equal("vest", nemesis.Gear.InSlot(EquipSlot.Vest)?.Spec.Id); // worn where the player wore it
		Assert.Equal(3, nemesis.Kills[0].Raid);
		Assert.Equal("the signals hill", nemesis.Kills[0].Place);
		Assert.False(profile.Knowledge.IsUnlocked("note")); // documents unlock only on extraction
		Assert.Equal(QuestState.Active, profile.Quests.StateOf(ExtractQuest));
	}

	[Fact]
	public void KilledByBleedingWithNoKillerMakesNoNemesis()
	{
		var (profile, run, carried) = Setup();
		var end = RaidEnd.Settle(Input(RaidOutcome.Killed, carried), profile, run);

		CommonRules(end, profile, run);
		Assert.Null(end.Nemesis);
		Assert.Empty(profile.Nemeses.All);
		Assert.Single(profile.InsuranceReturns.Entries);
		Assert.Null(run.Inventory!.InSlot(EquipSlot.Vest));
	}

	[Fact]
	public void MiaLosesTheGearAndMakesNoNemesisEvenWithAKiller()
	{
		var (profile, run, carried) = Setup();
		var killer = new KillerInfo(Faction.Looters, null, "", 0f, 0f);
		var end = RaidEnd.Settle(Input(RaidOutcome.Mia, carried) with { Killer = killer, ExtractedZoneId = "gate" }, profile, run);

		CommonRules(end, profile, run);
		Assert.Equal(1, run.Mia);
		Assert.Contains(end.Lost, i => i.Spec.Id == "vest");
		Assert.Empty(profile.Nemeses.All);
		Assert.False(profile.Knowledge.IsUnlocked("note"));
		Assert.Equal(QuestState.Active, profile.Quests.StateOf(ExtractQuest));
	}

	[Fact]
	public void CrashRecoveryCountsAsADeathAndEndsTheRaidLikeOne()
	{
		var (profile, run, _) = Setup();
		var end = RaidRecovery.Apply(true, run, profile, LevelOf, () => 0.0);

		Assert.NotNull(end);
		CommonRules(end!, profile, run);
		Assert.Equal(2, run.Deaths);
		Assert.Empty(profile.Nemeses.All);
		Assert.Single(profile.InsuranceReturns.Entries);
	}

	[Fact]
	public void CrashRecoveryAndADeathWithNoKillerGiveTheSameProfile()
	{
		var (crashedProfile, crashedRun, _) = Setup();
		RaidRecovery.Apply(true, crashedRun, crashedProfile, LevelOf, () => 0.0);
		var (diedProfile, diedRun, carried) = Setup();
		RaidEnd.Settle(Input(RaidOutcome.Killed, carried), diedProfile, diedRun);

		Assert.Equal(SaveSerializer.ToJson(diedRun, diedProfile, diedRun.Inventory, false),
			SaveSerializer.ToJson(crashedRun, crashedProfile, crashedRun.Inventory, false));
	}

	[Fact]
	public void ACleanSaveIsLeftAlone()
	{
		var (profile, run, _) = Setup();
		Assert.Null(RaidRecovery.Apply(false, run, profile, LevelOf, () => 0.0));
		Assert.Equal(2, run.Raids);
		Assert.True(profile.Skills.InRaid);
	}
}
