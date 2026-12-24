using System;
using System.Collections.Generic;
using System.Linq;
using System.Text.Json;
using System.Text.Json.Nodes;

namespace ProjectD;

/// <summary>The save parts of the run and the profile, in load order (save parts spec s1).</summary>
public static class SaveParts
{
	/// <param name="character">The character to write (the loadout carried into a raid, or the run's); ignored when reading.</param>
	public static IReadOnlyList<ISavePart> For(RunProgress run, GameProfile profile, CharacterInventory? character) => new ISavePart[]
	{
		new CountersPart(run),
		new CharacterPart(run, character),
		new SidePart(profile),
		new StashPart(profile),
		new TradersPart(profile),
		new QuestsPart(profile),
		new ExaminedPart(profile),
		new PresetsPart(profile),
		new SkillsPart(profile),
		new KnowledgePart(profile),
		new NemesesPart(profile),
		new InsuranceReturnsPart(profile),
		new QuickUsePart(run),
	};
}

public sealed record CountersSave(int Raids, int Extractions, int Deaths, int Mia);

public sealed class CountersPart(RunProgress run) : ISavePart
{
	public void Write(JsonObject root) => SaveJson.Put(root, "counters", new CountersSave(run.Raids, run.Extractions, run.Deaths, run.Mia));

	public void Read(JsonObject root, LoadContext ctx)
	{
		var c = SaveJson.Get<CountersSave>(root, "counters") ?? throw new JsonException("save is missing counters");
		run.Restore(run.Inventory, c.Raids, c.Extractions, c.Deaths, c.Mia);
	}
}

public sealed class CharacterPart(RunProgress run, CharacterInventory? character) : ISavePart
{
	public void Write(JsonObject root) => SaveJson.Put(root, "character", character is null ? null : ItemSaves.ToSave(character));

	public void Read(JsonObject root, LoadContext ctx)
	{
		var save = SaveJson.Get<CharacterSave>(root, "character");
		run.Restore(save is null ? null : ctx.Character(save), run.Raids, run.Extractions, run.Deaths, run.Mia);
	}
}

/// <summary>"Allied", "Soviet" or absent until chosen (v2).</summary>
public sealed class SidePart(GameProfile profile) : ISavePart
{
	public void Write(JsonObject root) => SaveJson.Put(root, "side", profile.Side?.ToString());

	public void Read(JsonObject root, LoadContext ctx)
		=> profile.Side = Enum.TryParse<PlayerSide>(SaveJson.Get<string>(root, "side"), out var side) ? side : null;
}

public sealed class StashPart(GameProfile profile) : ISavePart
{
	public void Write(JsonObject root) => SaveJson.Put(root, "stash", ItemSaves.ToSave(profile.Stash));

	public void Read(JsonObject root, LoadContext ctx)
	{
		var stash = new InventoryGrid(GameProfile.StashWidth, GameProfile.StashHeight);
		if (SaveJson.Get<GridSave>(root, "stash") is { } save)
			ctx.PlaceAll(stash, save);
		profile.ReplaceStash(stash);
	}
}

/// <summary>Per-trader progress (v3).</summary>
public sealed record TraderSave(int Level = 1, long Spent = 0);

/// <summary>Trader levels and money spent, and the traders opened by quests.</summary>
public sealed class TradersPart(GameProfile profile) : ISavePart
{
	public void Write(JsonObject root)
	{
		SaveJson.Put(root, "traders", profile.Traders.ToDictionary(kv => kv.Key, kv => new TraderSave(kv.Value.Level, kv.Value.Spent)));
		SaveJson.Put(root, "unlockedTraders", profile.UnlockedTraders.ToList());
	}

	public void Read(JsonObject root, LoadContext ctx)
	{
		foreach (var id in SaveJson.Get<List<string>>(root, "unlockedTraders") ?? new List<string>())
			profile.UnlockTrader(id);
		profile.ReplaceTraders((SaveJson.Get<Dictionary<string, TraderSave>>(root, "traders") ?? new Dictionary<string, TraderSave>())
			.Select(kv => new KeyValuePair<string, TraderState>(kv.Key,
				new TraderState { Level = Math.Clamp(kv.Value.Level, 1, TraderSpec.MaxLevel), Spent = Math.Max(0, kv.Value.Spent) })));
	}
}

/// <summary>Quest state by name and per-objective progress (v5).</summary>
public sealed record QuestSave(string State, List<int> Progress);

/// <summary>A reward waiting for stash space (v5).</summary>
public sealed record PendingRewardSave(string ItemId, int Count);

/// <summary>Quests, the tracked quest, pending rewards and reputation (reputation lives in the quest log).</summary>
public sealed class QuestsPart(GameProfile profile) : ISavePart
{
	public void Write(JsonObject root)
	{
		var log = profile.Quests;
		SaveJson.Put(root, "quests", log.Entries.ToDictionary(kv => kv.Key, kv => new QuestSave(kv.Value.State.ToString(), kv.Value.Progress.ToList())));
		SaveJson.Put(root, "tracked", log.TrackedId);
		SaveJson.Put(root, "pendingRewards", log.Pending.Select(p => new PendingRewardSave(p.ItemId, p.Count)).ToList());
		SaveJson.Put(root, "reputation", log.Reputation.ToDictionary(kv => kv.Key, kv => kv.Value));
	}

	public void Read(JsonObject root, LoadContext ctx)
	{
		var log = profile.Quests;
		log.Clear();
		foreach (var (id, q) in SaveJson.Get<Dictionary<string, QuestSave>>(root, "quests") ?? new Dictionary<string, QuestSave>())
		{
			var state = Enum.TryParse<QuestState>(q.State, out var parsed) ? parsed : QuestState.Locked;
			log.SetEntry(id, new QuestEntry(q.Progress?.Count ?? 0) { State = state, Progress = q.Progress?.ToArray() ?? Array.Empty<int>() });
		}
		log.TrackedId = SaveJson.Get<string>(root, "tracked");
		foreach (var pending in SaveJson.Get<List<PendingRewardSave>>(root, "pendingRewards") ?? new List<PendingRewardSave>())
			log.AddPending(new PendingReward(pending.ItemId, pending.Count));
		foreach (var (target, value) in SaveJson.Get<Dictionary<string, int>>(root, "reputation") ?? new Dictionary<string, int>())
			log.SetReputation(target, value);
	}
}

/// <summary>Part ids the player has owned or seen (the workshop sandbox).</summary>
public sealed class ExaminedPart(GameProfile profile) : ISavePart
{
	public void Write(JsonObject root) => SaveJson.Put(root, "examined", profile.ExaminedParts.ToList());

	public void Read(JsonObject root, LoadContext ctx)
	{
		profile.ExaminedParts.Clear();
		foreach (var id in SaveJson.Get<List<string>>(root, "examined") ?? new List<string>())
			profile.ExaminedParts.Add(id);
	}
}

public sealed record PresetSave(string Name, string WeaponId, Dictionary<string, string> Parts);

public sealed class PresetsPart(GameProfile profile) : ISavePart
{
	public void Write(JsonObject root)
		=> SaveJson.Put(root, "presets", profile.Presets.Select(p => new PresetSave(p.Name, p.WeaponId, p.Parts.ToDictionary(kv => kv.Key, kv => kv.Value))).ToList());

	public void Read(JsonObject root, LoadContext ctx)
	{
		profile.Presets.Clear();
		foreach (var preset in SaveJson.Get<List<PresetSave>>(root, "presets") ?? new List<PresetSave>())
			profile.Presets.Add(new PartPreset(preset.Name, preset.WeaponId, preset.Parts));
	}
}

/// <summary>Total XP per skill; levels come from the skill data (v8).</summary>
public sealed class SkillsPart(GameProfile profile) : ISavePart
{
	public void Write(JsonObject root) => SaveJson.Put(root, "skills", profile.Skills.Snapshot());

	public void Read(JsonObject root, LoadContext ctx)
		=> profile.Skills.Load(SaveJson.Get<Dictionary<string, float>>(root, "skills") ?? new Dictionary<string, float>());
}

/// <summary>The state of one piece of knowledge (v10): unlocked, translating or translated, and the raids a translation has left.</summary>
public sealed record KnowledgeSave(string State, int RaidsLeft);

public sealed class KnowledgePart(GameProfile profile) : ISavePart
{
	public void Write(JsonObject root)
		=> SaveJson.Put(root, "knowledge", profile.Knowledge.Snapshot().ToDictionary(kv => kv.Key, kv => new KnowledgeSave(kv.Value.State.ToString(), kv.Value.RaidsLeft)));

	public void Read(JsonObject root, LoadContext ctx)
		=> profile.Knowledge.Load((SaveJson.Get<Dictionary<string, KnowledgeSave>>(root, "knowledge") ?? new Dictionary<string, KnowledgeSave>())
			.Select(kv => new KeyValuePair<string, KnowledgeEntry>(kv.Key, new KnowledgeEntry(
				Enum.TryParse<KnowledgeState>(kv.Value.State, out var ks) ? ks : KnowledgeState.Unlocked, Math.Max(0, kv.Value.RaidsLeft)))));
}

/// <summary>One nemesis kill in a nemesis's record (v9).</summary>
public sealed record NemesisKillSave(int Raid, string MapId, float X, float Z, string? Place = null);

/// <summary>A nemesis (v9): who it is, where it waits and the gear it carries, stored like a character. Faction is the faction id (v12); Actor the actor it comes back as (v13).</summary>
public sealed record NemesisSave(
	string Id, string Name, string Nickname, string Faction, string MapId, float X, float Z, int Rank, int RaidCreated,
	bool FriendlyOrigin, List<NemesisKillSave> Kills, CharacterSave Gear, string? Actor = null);

public sealed class NemesesPart(GameProfile profile) : ISavePart
{
	public void Write(JsonObject root) => SaveJson.Put(root, "nemeses", profile.Nemeses.All.Select(n => new NemesisSave(
		n.Id, n.Name, n.Nickname, Factions.Of(n.Faction).Id, n.MapId, n.X, n.Z, n.Rank, n.RaidCreated, n.FriendlyOrigin,
		n.Kills.Select(k => new NemesisKillSave(k.Raid, k.MapId, k.X, k.Z, k.Place)).ToList(), ItemSaves.ToSave(n.Gear), n.ActorId)).ToList());

	public void Read(JsonObject root, LoadContext ctx)
	{
		var roster = profile.Nemeses;
		roster.Clear();
		foreach (var n in SaveJson.Get<List<NemesisSave>>(root, "nemeses") ?? new List<NemesisSave>())
		{
			if (Factions.ById(n.Faction)?.Faction is not { } faction)
			{
				ctx.Warnings.Add($"nemesis '{n.Name}' has an unknown faction '{n.Faction}' and became a looter");
				faction = Faction.Looters;
			}
			var nemesis = new Nemesis(n.Id, n.Name, n.Nickname, faction, n.MapId, n.X, n.Z, n.RaidCreated, n.FriendlyOrigin,
				ctx.Character(n.Gear), n.Actor) { Rank = Math.Clamp(n.Rank, 1, roster.Tuning.MaxRank) };
			nemesis.Kills.AddRange((n.Kills ?? new List<NemesisKillSave>()).Select(k => new NemesisKill(k.Raid, k.MapId, k.X, k.Z, k.Place ?? "")));
			roster.Add(nemesis);
		}
	}
}

/// <summary>An insured item waiting for delivery (v4).</summary>
public sealed record InsuranceReturnSave(ItemSave Item, int RaidsRemaining);

public sealed class InsuranceReturnsPart(GameProfile profile) : ISavePart
{
	public void Write(JsonObject root)
		=> SaveJson.Put(root, "insuranceReturns", profile.InsuranceReturns.Entries.Select(e => new InsuranceReturnSave(ItemSaves.ToSave(e.Item), e.RaidsRemaining)).ToList());

	public void Read(JsonObject root, LoadContext ctx)
	{
		profile.InsuranceReturns.Clear();
		foreach (var ret in SaveJson.Get<List<InsuranceReturnSave>>(root, "insuranceReturns") ?? new List<InsuranceReturnSave>())
		{
			if (ctx.Item(ret?.Item) is { } returned)
				profile.InsuranceReturns.Add(new PendingReturn(returned, Math.Max(0, ret!.RaidsRemaining)));
		}
	}
}

public sealed class QuickUsePart(RunProgress run) : ISavePart
{
	public void Write(JsonObject root) => SaveJson.Put(root, "quickUse", Enumerable.Range(0, QuickUseBar.SlotCount).Select(run.QuickUse.IdAt).ToList());

	public void Read(JsonObject root, LoadContext ctx)
	{
		var ids = SaveJson.Get<List<string?>>(root, "quickUse") ?? throw new JsonException("save is missing quickUse");
		for (var i = 0; i < QuickUseBar.SlotCount; i++)
		{
			var id = i < ids.Count ? ids[i] : null;
			if (id is null)
				run.QuickUse.Clear(i);
			else
				run.QuickUse.Bind(i, id);
		}
	}
}
