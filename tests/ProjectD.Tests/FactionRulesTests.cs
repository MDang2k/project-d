using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text.Json.Nodes;
using Xunit;

namespace ProjectD.Tests;

/// <summary>Faction rules spec s6: the faction table ties every id together, rank rules are actor data, grenade tables parse.</summary>
public class FactionRulesTests
{
	private static string RepoFile(string rel)
	{
		var dir = AppContext.BaseDirectory;
		while (dir != null && !File.Exists(Path.Combine(dir, "Project D.csproj")))
			dir = Path.GetDirectoryName(dir);
		return Path.Combine(dir!, rel);
	}

	private static readonly Lazy<ActorCatalog> Actors = new(() => ActorCatalog.Parse(File.ReadAllText(RepoFile("data/actors/actors.json"))));

	public static IEnumerable<object[]> EveryFaction => Enum.GetValues<Faction>().Select(f => new object[] { f });

	[Theory]
	[MemberData(nameof(EveryFaction))]
	public void EveryFactionHasOneRowAndEveryIdResolves(Faction faction)
	{
		var info = Factions.Of(faction);
		Assert.Equal(faction, info.Faction);
		Assert.Same(info, Factions.ById(info.Id));
		Assert.Equal("faction." + info.Id, info.TextKey);
		Assert.Contains($"[\"{info.TextKey}\"]", File.ReadAllText(RepoFile("scripts/core/GameText.cs")));
		Assert.NotNull(NemesisNames.Parse(File.ReadAllText(RepoFile("data/ai/nemesis_names.json"))).Lists(info.NameListKey));
		Assert.Equal(faction, ActorTuning.ParseFaction(Actors.Value.Get(info.DefaultActor).Faction));
		Assert.Equal(info.ReputationId, ReputationBook.FactionId(faction));
	}

	[Fact]
	public void ReputationIsTrackedForBothPmcSidesAndThePluenderer()
	{
		Assert.Equal(new[] { "allied_pmc", "soviet_pmc", "looters" }, ReputationSummary.Factions);
		Assert.Null(Factions.Of(Faction.Deserters).ReputationId);
	}

	[Fact]
	public void TheOldDuplicateTextKeysAreGone()
	{
		var text = File.ReadAllText(RepoFile("scripts/core/GameText.cs"));
		Assert.DoesNotContain("\"faction.alliedpmc\"", text);
		Assert.DoesNotContain("\"faction.sovietpmc\"", text);
	}

	[Fact]
	public void UnknownIdsResolveToNothing() => Assert.Null(Factions.ById("Bandits"));

	[Fact]
	public void HostileByDefaultCellByCell()
	{
		var all = Enum.GetValues<Faction>();
		foreach (var a in all)
		{
			foreach (var b in all)
				Assert.Equal(a != b, Factions.IsHostileByDefault(a, b));
		}
	}

	[Theory]
	[InlineData("looter", true, true)]
	[InlineData("bandenfuehrer", false, true)] // the gang leader holds (faction looks spec s1)
	[InlineData("allied_pmc", false, false)]
	[InlineData("soviet_pmc", false, false)]
	[InlineData("harker_squad", false, false)]
	public void RankRulesComeFromTheActorRow(string actor, bool flees, bool shouts)
	{
		var stats = Actors.Value.Create(actor).Stats;
		Assert.Equal(flees, stats.Get(Stats.Squad.FleesOnBreak) >= 0.5f);
		Assert.Equal(shouts, stats.Get(Stats.Throw.Shouts) >= 0.5f);
	}

	[Fact]
	public void ATierOneSpawnFlees()
	{
		Assert.True(Actors.Value.Create("allied_pmc", tier: 1, act: null).Stats.Get(Stats.Squad.FleesOnBreak) >= 0.5f);
		Assert.False(Actors.Value.Create("allied_pmc", tier: 2, act: null).Stats.Get(Stats.Squad.FleesOnBreak) >= 0.5f);
	}

	[Fact]
	public void GrenadeTableParsesRollsPicksAndWeights()
	{
		var t = GrenadeTable.Parse("a:0.6; b|c:0.25; d*7|e*3:1");
		Assert.Equal(3, t.Rolls.Count);
		Assert.Equal(0.6, t.Rolls[0].Chance);
		Assert.Equal(new[] { ("b", 1), ("c", 1) }, t.Rolls[1].Items);
		Assert.Equal(new[] { ("d", 7), ("e", 3) }, t.Rolls[2].Items);
		Assert.Empty(GrenadeTable.Parse("").Rolls);
		Assert.Empty(GrenadeTable.Parse(null).Rolls);
	}

	[Theory]
	[InlineData("frag_grenade")]
	[InlineData("frag_grenade:2")]
	[InlineData("frag_grenade:x")]
	[InlineData(":0.5")]
	[InlineData("a*0:0.5")]
	public void MalformedGrenadeRollsThrow(string cell) => Assert.Throws<FormatException>(() => GrenadeTable.Parse(cell));

	[Fact]
	public void RollsOverManySeedsMatchTheChances()
	{
		var t = GrenadeTable.Parse("a:0.6; a:0.15; s:0.2; x*7|y*3:1");
		var rng = new Random(11);
		const int n = 20000;
		var rolls = Enumerable.Range(0, n).Select(_ => t.RollItems(rng)).ToList();
		Assert.InRange(rolls.Sum(r => r.Count(i => i == "a")) / (double)n, 0.73, 0.77); // 0.6 + 0.15
		Assert.InRange(rolls.Count(r => r.Contains("s")) / (double)n, 0.18, 0.22);
		Assert.InRange(rolls.Count(r => r.Contains("x")) / (double)n, 0.68, 0.72); // weight 7 of 10
		Assert.All(rolls, r => Assert.Single(r, i => i is "x" or "y"));
	}

	[Fact]
	public void EveryShippedGrenadeTableParsesAndNamesRealGrenades()
	{
		var grenades = File.ReadAllLines(RepoFile("docs/design/catalog/grenades.csv")).Skip(1).Select(l => l.Split(',')[0]).ToHashSet();
		foreach (var id in new[] { "looter", "bandit", "allied_pmc", "soviet_pmc", "harker", "harker_squad" })
		{
			var table = GrenadeTable.Parse(Actors.Value.Get(id).Text("grenade_table"));
			Assert.NotEmpty(table.Rolls);
			Assert.All(table.Rolls.SelectMany(r => r.Items), i => Assert.True(grenades.Contains(i.Item) || File.Exists(RepoFile($"data/items/defs/{i.Item}.tres")), $"{id}: {i.Item}"));
		}
	}

	[Fact]
	public void ShippedTablesKeepTheOldAverages()
	{
		var rng = new Random(5);
		double Mean(string actor, string item)
		{
			var t = GrenadeTable.Parse(Actors.Value.Get(actor).Text("grenade_table"));
			return Enumerable.Range(0, 20000).Sum(_ => t.RollItems(rng).Count(i => i == item)) / 20000.0;
		}
		Assert.InRange(Mean("allied_pmc", "frag_grenade"), 0.73, 0.77); // 0.6 + 0.6 * 0.25
		Assert.InRange(Mean("soviet_pmc", "offensive_frag_grenade"), 0.55, 0.59); // 0.6 * 0.7 + 0.15
		Assert.InRange(Mean("soviet_pmc", "defensive_frag_grenade"), 0.16, 0.20); // 0.6 * 0.3
		Assert.InRange(Mean("looter", "stick_grenade"), 0.08, 0.12);
		Assert.All(Enumerable.Range(0, 200), _ => Assert.NotEmpty(GrenadeTable.Parse(Actors.Value.Get("harker_squad").Text("grenade_table")).RollItems(rng)));
	}

	private static string NemesisJson(string faction)
	{
		var root = JsonNode.Parse(File.ReadAllText(Path.Combine(AppContext.BaseDirectory, "fixtures", "save_v10.json")))!.AsObject();
		root["nemeses"]![0]!["faction"] = faction;
		return root.ToJsonString();
	}

	private static LoadedSave Load(string json) => SaveSerializer.ReadFresh(json, () => new GameProfile(), _ => null);

	[Fact]
	public void AVersion10EnumNameLoadsAsItsFaction()
	{
		var loaded = Load(NemesisJson("SovietPmc"));
		Assert.Equal(Faction.SovietPmc, loaded.Profile.Nemeses.All.Single().Faction);
		Assert.DoesNotContain(loaded.Warnings, w => w.Contains("faction"));
	}

	[Fact]
	public void SavesWriteFactionIds()
	{
		var loaded = Load(NemesisJson("AlliedPmc"));
		var written = JsonNode.Parse(SaveSerializer.ToJson(loaded.Run, loaded.Profile, loaded.Run.Inventory, false))!;
		Assert.Equal("allied_pmc", written["nemeses"]![0]!["faction"]!.GetValue<string>());
		Assert.Equal(SaveSerializer.CurrentVersion, written["version"]!.GetValue<int>());
	}

	[Fact]
	public void AnUnknownFactionWarnsAndBecomesALooterInsteadOfBeingDropped()
	{
		var loaded = Load(NemesisJson("Troika"));
		Assert.Equal(Faction.Looters, loaded.Profile.Nemeses.All.Single().Faction);
		Assert.Contains(loaded.Warnings, w => w.Contains("Troika"));
	}
}
