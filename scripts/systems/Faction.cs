using System;
using System.Collections.Generic;
using System.Linq;

namespace ProjectD;

/// <summary>Human factions of the slice (GDD s3). Looters are the Plünderer; their leaders, the Bandenführer, are the
/// same faction and told apart by actor id (faction looks spec s1).</summary>
public enum Faction { Looters, AlliedPmc, SovietPmc, Deserters }

/// <summary>
/// Everything fixed about one faction (faction rules spec s1). <see cref="Id"/> is the one lowercase id used in saves,
/// text keys, reputation and name lists.
/// </summary>
/// <param name="ReputationId">The reputation target, or null for a faction whose standing is not tracked.</param>
/// <param name="NameListKey">Its lists in <c>data/ai/nemesis_names.json</c>.</param>
/// <param name="DefaultActor">The actor that plays a member (a nemesis of this faction, until it saves its own actor).</param>
public sealed record FactionInfo(Faction Faction, string Id, string? ReputationId, string NameListKey, string DefaultActor)
{
	public string TextKey => "faction." + Id;

	/// <summary>Hostility by default (GDD s16): everyone is hostile to everyone else, a faction is friendly to its own.
	/// In-raid hostility (reputation, nemeses) is added on top by <c>AiHuman.HostileTo</c>.</summary>
	public bool HostileByDefault(Faction other) => other != Faction;
}

/// <summary>The faction table: every caller asks here instead of mapping factions by hand.</summary>
public static class Factions
{
	public static readonly IReadOnlyList<FactionInfo> All = new FactionInfo[]
	{
		// Order: the reputation screen lists the tracked ones in this order.
		new(Faction.AlliedPmc, "allied_pmc", "allied_pmc", "allied_pmc", "allied_pmc"),
		new(Faction.SovietPmc, "soviet_pmc", "soviet_pmc", "soviet_pmc", "soviet_pmc"),
		new(Faction.Looters, "looters", "looters", "looters", "looter"),
		new(Faction.Deserters, "deserters", null, "deserters", "harker_squad"),
	};

	private static readonly Dictionary<Faction, FactionInfo> ByFaction = All.ToDictionary(f => f.Faction);
	private static readonly Dictionary<string, FactionInfo> ByIdMap = All.ToDictionary(f => f.Id, StringComparer.Ordinal);

	public static FactionInfo Of(Faction faction) => ByFaction[faction];

	/// <summary>The faction with this id, or null for an unknown id.</summary>
	public static FactionInfo? ById(string id) => ByIdMap.GetValueOrDefault(id);

	/// <summary>Factions whose reputation is tracked, in table order.</summary>
	public static IEnumerable<FactionInfo> WithReputation => All.Where(f => f.ReputationId is not null);

	public static bool IsHostileByDefault(Faction a, Faction b) => Of(a).HostileByDefault(b);
}
