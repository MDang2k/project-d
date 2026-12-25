using System;
using System.Collections.Generic;
using System.Linq;

namespace ProjectD;

/// <summary>
/// Who killed the player (raid end spec s2): one record for the nemesis and the kill line, so the two always agree.
/// Null when nobody is to blame (bleed-out with no attributed attacker, MIA, crash recovery).
/// </summary>
/// <param name="NemesisId">The killer's nemesis id when a nemesis killed the player.</param>
/// <param name="Place">The nearest landmark to where the player died, or "".</param>
/// <param name="X">Where the player died (map metres).</param>
/// <param name="BodyPart">Where the killer's last hit landed.</param>
/// <param name="DistanceM">From the killer to the player at that hit.</param>
/// <param name="WeaponId">The weapon the killer held at that hit.</param>
/// <param name="Grenade">That hit was a grenade, not the weapon.</param>
public sealed record KillerInfo(Faction Faction, string? NemesisId, string Place, float X, float Z, BodyPart? BodyPart = null,
	float? DistanceM = null, string? ActorId = null, string? WeaponId = null, bool Grenade = false);

/// <summary>The facts a raid node gathers for <see cref="RaidEnd.Settle"/>; the rules need nothing else.</summary>
/// <param name="Carried">The character's gear at the end; it is changed in place and becomes the run's inventory.</param>
/// <param name="Random">0 to 1; insurance rolls and the nemesis name use it.</param>
/// <param name="TraderLevel">The insurer's current level (return chance).</param>
public sealed record RaidEndInput(RaidOutcome Outcome, CharacterInventory Carried, Func<double> Random,
	Func<string, TraderLevelSpec?> TraderLevel)
{
	public string MapId { get; init; } = "";

	public string? ExtractedZoneId { get; init; }

	/// <summary>A paid extract's cost, taken from carried storage, never the secure container.</summary>
	public int PaidCost { get; init; }

	public KillerInfo? Killer { get; init; }

	/// <summary>The quest catalog (extraction objectives).</summary>
	public IReadOnlyList<QuestSpec> Quests { get; init; } = Array.Empty<QuestSpec>();

	/// <summary>Names for a new nemesis; only read when there is a killer.</summary>
	public NemesisNames? NemesisNames { get; init; }

	public Func<ItemSpec, int> ArmorTier { get; init; } = _ => 0;
}

/// <summary>What the raid end did, for the result screen.</summary>
public sealed record RaidEndSummary(
	RaidOutcome Outcome,
	IReadOnlyList<ItemInstance> Lost,
	IReadOnlyList<ItemInstance> Kept,
	InsuranceRaidResult Insurance,
	NemesisKillResult? Nemesis,
	IReadOnlyList<KnowledgeSpec> KnowledgeUnlocked,
	KnowledgeSpec? KnowledgeTranslated,
	IReadOnlyDictionary<string, float> SkillGains);

/// <summary>
/// Settles every raid end in one written order (raid end spec s1): an extraction, a death, MIA, and a crash found at the
/// next launch. Changes the profile and run in place; saving is the caller's job. Pure logic.
/// </summary>
public static class RaidEnd
{
	public static RaidEndSummary Settle(RaidEndInput input, GameProfile profile, RunProgress run)
	{
		var outcome = input.Outcome;
		var carried = input.Carried;
		var extracted = outcome == RaidOutcome.Extracted;

		// 1. a paid extract takes its cost from carried storage grids (the secure container is not one)
		if (extracted && input.PaidCost > 0)
			MoneyLedger.Remove(carried.StorageGrids.ToList(), input.PaidCost);

		// 2. the slot each item about to be lost was worn in (a nemesis puts it back on)
		var slots = carried.EquippedItems.Where(kv => kv.Key != EquipSlot.SecureContainer).ToDictionary(kv => kv.Value, kv => kv.Key);

		// 3. death and MIA take everything but the secure container
		var lost = RaidOutcomeRules.Apply(outcome, carried);

		// 3b. found in raid: what was not brought in and is kept (inventory transfer spec s1)
		FoundInRaid.OnRaidEnd(outcome, carried, lost);

		// 4. counters and the gear for the next raid
		run.Record(outcome, carried);

		// 5. skill XP is kept whatever the outcome
		profile.Skills.EndRaid();

		// 6. extraction objectives
		if (extracted && input.ExtractedZoneId is { } zoneId)
			QuestEngine.OnEvent(input.Quests, profile.Quests,
				new ExtractedEvent(zoneId, carried.AllItems().Select(i => i.Spec.Id).Distinct().ToList(), input.MapId));

		// 7. insurance rolls for the lost gear and ages the queue; due returns go to the stash
		var insurance = InsuranceService.OnRaidEnd(outcome, lost, profile, carried, input.TraderLevel, input.Random);
		InsuranceService.TryDeliver(profile);

		// 8. the killer becomes (or grows as) a nemesis holding the lost gear minus what insurance sends back
		NemesisKillResult? nemesis = null;
		if (outcome == RaidOutcome.Killed && input.Killer is { } killer)
		{
			var gear = NemesisGear.Salvage(lost.Select(i => new LostItem(i, slots.TryGetValue(i, out var s) ? s : null)), insurance.ReturnedOriginals);
			var friendly = killer.Faction == profile.Side?.ToFaction(); // it was on the player's side: hostile to the player only
			var kill = new NemesisKill(run.Raids, input.MapId, killer.X, killer.Z, killer.Place);
			nemesis = profile.Nemeses.RegisterKill(killer.NemesisId, killer.Faction, friendly, kill, gear,
				input.NemesisNames ?? NemesisNames.Parse("{}"), input.ArmorTier, new Random((int)(input.Random() * int.MaxValue)), killer.ActorId);
		}

		// 9. an extraction unlocks the documents it carried out; a translation counts down on every outcome
		var unlocked = extracted ? KnowledgeRules.OnExtracted(profile.Knowledge, carried) : new List<KnowledgeSpec>();
		var translated = profile.Knowledge.OnRaidEnded();

		return new RaidEndSummary(outcome, lost, carried.AllItems().ToList(), insurance, nemesis, unlocked, translated,
			new Dictionary<string, float>(profile.Skills.RaidGains));
	}
}
