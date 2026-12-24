using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text.Json.Nodes;
using Xunit;

namespace ProjectD.Tests;

/// <summary>Faction looks spec s1 and s7: looters and bandits are one faction, the Plünderer, led by Bandenführer gangs.</summary>
public class PluendererMergeTests
{
	private static string RepoFile(string rel)
	{
		var dir = AppContext.BaseDirectory;
		while (dir != null && !File.Exists(Path.Combine(dir, "Project D.csproj")))
			dir = Path.GetDirectoryName(dir);
		return Path.Combine(dir!, rel);
	}

	private static readonly Lazy<ActorCatalog> Actors = new(() => ActorCatalog.Parse(File.ReadAllText(RepoFile("data/actors/actors.json"))));

	[Fact]
	public void PluendererAreNeutralToEachOtherAndHostileToEveryoneElse()
	{
		Assert.False(Factions.IsHostileByDefault(Faction.Looters, Faction.Looters));
		foreach (var other in Enum.GetValues<Faction>().Where(f => f != Faction.Looters))
		{
			Assert.True(Factions.IsHostileByDefault(Faction.Looters, other), other.ToString());
			Assert.True(Factions.IsHostileByDefault(other, Faction.Looters), other.ToString());
		}
	}

	[Fact]
	public void TheLeaderIsALooterThatLeadsAGangAndNeverFlees()
	{
		var leader = Actors.Value.Get("bandenfuehrer");
		Assert.Equal(Faction.Looters, ActorTuning.ParseFaction(leader.Faction));
		Assert.Equal(new GangSpec("looter", 1, 3), GangSpec.Parse(leader.Text("gang")));
		Assert.Equal(0f, Actors.Value.Create("bandenfuehrer").Stats.Get(Stats.Squad.FleesOnBreak));
		Assert.Equal(1f, Actors.Value.Create("looter").Stats.Get(Stats.Squad.FleesOnBreak));
		Assert.Null(GangSpec.Parse(Actors.Value.Get("looter").Text("gang")));
	}

	[Fact]
	public void TheOldBanditIdStillResolvesToTheLeader()
	{
		Assert.True(Actors.Value.Has("bandit")); // map layouts and generated scenes still name it
		Assert.Equal("bandenfuehrer", Actors.Value.Create("bandit").Def.Id);
		Assert.Equal("looter", ActorCatalog.Current("looter"));
	}

	[Theory]
	[InlineData("looter:1-3", "looter", 1, 3)]
	[InlineData("looter:2", "looter", 2, 2)]
	[InlineData(" looter : 0-1 ", "looter", 0, 1)]
	public void GangCellsParse(string cell, string follower, int min, int max)
		=> Assert.Equal(new GangSpec(follower, min, max), GangSpec.Parse(cell));

	[Theory]
	[InlineData("looter")]
	[InlineData(":1-3")]
	[InlineData("looter:3-1")]
	[InlineData("looter:x")]
	[InlineData("looter:1-2-3")]
	public void MalformedGangCellsThrow(string cell) => Assert.Throws<FormatException>(() => GangSpec.Parse(cell));

	[Fact]
	public void GangSizesStayInTheRange()
	{
		var spec = new GangSpec("looter", 1, 3);
		var rng = new Random(4);
		var counts = Enumerable.Range(0, 3000).Select(_ => spec.RollCount(rng)).ToList();
		Assert.Equal(new[] { 1, 2, 3 }, counts.Distinct().OrderBy(c => c));
	}

	private static SquadMemberState M(int id) => new(id, true, true, 0.5f, false, false);

	[Fact]
	public void AGangBreaksWhenItsNamedLeaderDies()
	{
		var gang = new SquadCoordinator { Closed = true };
		foreach (var id in new[] { 1, 2, 3, 4 })
			gang.Join(id);
		gang.MakeLeader(3);
		Assert.Equal(3, gang.Leader);
		var broken = 0;
		gang.MoraleBroken += () => broken++;
		gang.Died(1); // a follower first: one of four is not enough
		gang.Update(0.1f, new[] { M(2), M(3), M(4) });
		Assert.Equal(0, broken);
		Assert.False(gang.LeaderDown);
		gang.Died(3);
		gang.Update(0.1f, new[] { M(2), M(4) });
		Assert.Equal(1, broken);
		Assert.True(gang.LeaderDown);
	}

	[Fact]
	public void AGangBreaksAtOnceWhenTheLeaderFallsOutsideAFight()
	{
		var gang = new SquadCoordinator { Closed = true };
		gang.Join(1);
		gang.Join(2);
		gang.MakeLeader(2);
		var broken = 0;
		gang.MoraleBroken += () => broken++;
		gang.Died(2); // no Update: nobody is fighting
		Assert.Equal(1, broken);
	}

	[Fact]
	public void AnOpenSquadIsStillLedByTheFirstToJoin()
	{
		var squad = new SquadCoordinator();
		squad.Join(5);
		squad.Join(6);
		Assert.Equal(5, squad.Leader);
		Assert.False(squad.Closed);
	}

	[Fact]
	public void KillQuestsCanAskForTheLeaderOnly()
	{
		var q = new QuestSpec("gang", "", "", "medic", 1, Array.Empty<string>(), null,
			new[] { new ObjectiveSpec(ObjectiveKind.Eliminate, 2, Faction: Faction.Looters, ActorId: "bandenfuehrer") },
			Array.Empty<RewardSpec>());
		var all = new QuestSpec("any", "", "", "medic", 1, Array.Empty<string>(), null,
			new[] { new ObjectiveSpec(ObjectiveKind.Eliminate, 5, Faction: Faction.Looters) }, Array.Empty<RewardSpec>());
		var log = new QuestLog();
		var cat = new[] { q, all };
		QuestEngine.Refresh(cat, log, new GameProfile { Side = PlayerSide.Allied });
		foreach (var quest in cat)
			QuestEngine.Accept(log, quest);
		QuestEngine.OnEvent(cat, log, new KilledEvent(Faction.Looters, WeaponClass.Primary, "map1", "looter"));
		QuestEngine.OnEvent(cat, log, new KilledEvent(Faction.Looters, WeaponClass.Primary, "map1", "bandenfuehrer"));
		Assert.Equal(1, log.Entry(q).Progress[0]);
		Assert.Equal(2, log.Entry(all).Progress[0]); // q01-style kills count every Plünderer, leaders included
	}

	[Fact]
	public void BreakAGangTargetsTheLeaders()
	{
		var tres = File.ReadAllText(RepoFile("data/quests/q03_bandits.tres"));
		Assert.Contains("FactionName = \"Looters\"", tres);
		Assert.Contains("ActorId = \"bandenfuehrer\"", tres);
		var text = File.ReadAllText(RepoFile("scripts/core/GameText.cs"));
		Assert.Contains("[\"actor.bandenfuehrer\"]", text);
		Assert.Contains("[\"faction.looters\"] = \"Plünderer\"", text);
	}

	[Fact]
	public void ANemesisComesBackAsTheActorThatKilledYou()
	{
		var names = NemesisNames.Parse(File.ReadAllText(RepoFile("data/ai/nemesis_names.json")));
		var roster = new NemesisRoster();
		var made = roster.RegisterKill(null, Faction.Looters, false, new NemesisKill(1, "map1", 0, 0), Array.Empty<LostItem>(), names,
			_ => 0, new Random(1), "bandenfuehrer").Nemesis;
		Assert.Equal("bandenfuehrer", made.ActorId);
		Assert.Contains(made.Name.Split(' ')[0], names.Lists("bandenfuehrer").First);
		var plain = roster.RegisterKill(null, Faction.Looters, false, new NemesisKill(1, "map1", 0, 0), Array.Empty<LostItem>(), names,
			_ => 0, new Random(1)).Nemesis;
		Assert.Equal("looter", plain.ActorId); // no actor known: the faction's default
	}

	private static JsonObject Fixture()
		=> JsonNode.Parse(File.ReadAllText(Path.Combine(AppContext.BaseDirectory, "fixtures", "save_v10.json")))!.AsObject();

	private static LoadedSave Load(JsonObject root) => SaveSerializer.ReadFresh(root.ToJsonString(), () => new GameProfile(), _ => null);

	[Theory]
	[InlineData(10, "Bandits")]
	[InlineData(12, "bandits")]
	public void OldSavesMoveTheBanditStandingAndNemesesToThePluenderer(int version, string faction)
	{
		var root = Fixture();
		root["version"] = version;
		root["reputation"]!["bandits"] = 7;
		root["nemeses"]![0]!["faction"] = faction;
		var loaded = Load(root);
		Assert.Equal(7, loaded.Profile.Reputation.Hundredths("looters"));
		Assert.False(loaded.Profile.Quests.Reputation.ContainsKey("bandits"));
		var nemesis = loaded.Profile.Nemeses.All.Single();
		Assert.Equal(Faction.Looters, nemesis.Faction);
		Assert.Equal("bandenfuehrer", nemesis.ActorId);
		Assert.DoesNotContain(loaded.Warnings, w => w.Contains("faction"));
	}

	[Fact]
	public void AnOldLooterNemesisComesBackAsALooterAndTheActorIsSaved()
	{
		var loaded = Load(Fixture()); // the fixture's nemesis is a Looters one
		Assert.Equal("looter", loaded.Profile.Nemeses.All.Single().ActorId);
		var written = JsonNode.Parse(SaveSerializer.ToJson(loaded.Run, loaded.Profile, loaded.Run.Inventory, false))!;
		Assert.Equal("looter", written["nemeses"]![0]!["actor"]!.GetValue<string>());
	}

	private static OutfitWardrobes Shipped() => OutfitWardrobes.Parse(File.ReadAllText(RepoFile("data/actors/wardrobes.json")));

	[Theory]
	[InlineData("looter", "pluenderer_marker_sack")]
	[InlineData("bandenfuehrer", "bandenfuehrer_marker_neckerchief")]
	public void EveryRolledLookWearsTheMarkerAndOneJacket(string actor, string marker)
	{
		var shipped = Shipped();
		var rng = new Random(2);
		for (var i = 0; i < 300; i++)
		{
			var outfit = shipped.Roll(actor, "conscript", rng)!;
			Assert.Contains(marker, outfit.Pieces);
			Assert.Single(outfit.Pieces, p => p.Contains("_jacket_") || p.Contains("_coat_"));
		}
	}

	[Fact]
	public void PluendererLooksVaryAndTheSameSeedGivesTheSameLook()
	{
		var shipped = Shipped();
		var looks = Enumerable.Range(0, 200).Select(i => string.Join(",", shipped.Roll("looter", "rat", new Random(i))!.Pieces)).ToList();
		Assert.True(looks.Distinct().Count() > 50);
		Assert.Equal(shipped.Roll("looter", "rat", new Random(9))!.Pieces, shipped.Roll("looter", "rat", new Random(9))!.Pieces);
	}

	[Fact]
	public void GasMasksAreRare()
	{
		var shipped = Shipped();
		var rng = new Random(3);
		var masks = Enumerable.Range(0, 5000).Count(_ => shipped.Roll("looter", "conscript", rng)!.Pieces.Contains("pluenderer_face_gasmask"));
		Assert.InRange(masks / 5000f, 0.08f, 0.12f);
	}
}
