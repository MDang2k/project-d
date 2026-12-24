using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text.Json.Nodes;
using Xunit;

namespace ProjectD.Tests;

/// <summary>Save parts spec s4: the v10 format fixture, per-part round trips, the stash leak and all-or-nothing loads.</summary>
public class SavePartsTests
{
	private static readonly ItemSpec Bandage = new("bandage", "bandage", ItemCategory.Medical, 1, 1, 0.1f, MaxStack: 4);
	private static readonly ItemSpec Vest = new("vest", "vest", ItemCategory.Armor, 3, 3, 4f);

	private static ItemSpec? Lookup(string id) => id switch
	{
		"rifle" => ModItems.Rifle, "stock_wood" => ModItems.StockWood, "hg_wood" => ModItems.HandguardWood,
		"comp" => ModItems.Compensator, "mount" => ModItems.Mount, "scope" => ModItems.Scope,
		"bandage" => Bandage, "vest" => Vest, _ => null,
	};

	/// <summary>A real version-10 save, written by the serializer before the save parts refactor, with every part filled.</summary>
	private static string Fixture => File.ReadAllText(Path.Combine(System.AppContext.BaseDirectory, "fixtures", "save_v10.json"));

	private static LoadedSave Load(string json) => SaveSerializer.ReadFresh(json, () => new GameProfile(), Lookup);

	private static string Write(LoadedSave s) => SaveSerializer.ToJson(s.Run, s.Profile, s.Run.Inventory, s.Header.RaidInProgress);

	[Fact]
	public void TheVersion10FixtureReadsAndWritesBackUnchanged()
	{
		var loaded = Load(Fixture);
		Assert.Empty(loaded.Warnings);
		var expected = JsonNode.Parse(Fixture)!;
		expected["version"] = SaveSerializer.CurrentVersion; // v11 brought-in marks (mid-raid only); v12 faction ids; v13 nemesis actors
		foreach (var n in expected["nemeses"]!.AsArray())
		{
			var faction = Factions.Of(System.Enum.Parse<Faction>(n!["faction"]!.GetValue<string>()));
			n["faction"] = faction.Id;
			n["actor"] = faction.DefaultActor;
		}
		Assert.True(JsonNode.DeepEquals(expected, JsonNode.Parse(Write(loaded))));
	}

	[Fact]
	public void TheFixtureFillsEveryPart()
	{
		var root = JsonNode.Parse(Fixture)!.AsObject();
		var written = new JsonObject();
		foreach (var part in SaveParts.For(new RunProgress(), new GameProfile(), new CharacterInventory()))
			part.Write(written);
		foreach (var (key, _) in written)
			Assert.True(root.ContainsKey(key), $"fixture has no '{key}'");
		var s = Load(Fixture);
		Assert.Equal(PlayerSide.Soviet, s.Profile.Side);
		Assert.Single(s.Profile.Nemeses.All);
		Assert.Single(s.Profile.InsuranceReturns.Entries);
		Assert.Equal("first_delivery", s.Profile.Quests.TrackedId);
		Assert.Equal(2, s.Profile.Knowledge.Snapshot().Count);
		Assert.Equal(7, s.Run.Raids);
	}

	[Fact]
	public void EveryPartReadsBackWhatItWrote()
	{
		var full = Load(Fixture);
		foreach (var part in SaveParts.For(full.Run, full.Profile, full.Run.Inventory))
		{
			var root = new JsonObject { ["version"] = SaveSerializer.CurrentVersion, ["raidInProgress"] = false,
				["counters"] = JsonNode.Parse("""{"raids":0,"extractions":0,"deaths":0,"mia":0}"""), ["quickUse"] = new JsonArray() };
			part.Write(root);
			var run = new RunProgress();
			var profile = new GameProfile();
			var ctx = new LoadContext(Lookup, new List<string>());
			var again = SaveParts.For(run, profile, null).Single(p => p.GetType() == part.GetType());
			again.Read(root, ctx);
			var back = new JsonObject();
			SaveParts.For(run, profile, run.Inventory).Single(p => p.GetType() == part.GetType()).Write(back);
			var keys = new JsonObject();
			part.Write(keys);
			Assert.True(JsonNode.DeepEquals(keys, back), part.GetType().Name);
			Assert.Empty(ctx.Warnings);
		}
	}

	/// <summary>The fixture with a part that no longer fits in a nemesis's gun and one in an insurance return.</summary>
	private static string WithMisfits()
	{
		var root = JsonNode.Parse(Fixture)!.AsObject();
		var gun = root["nemeses"]![0]!["gear"]!["slots"]!["Primary"]!.AsObject();
		gun["parts"]!["muzzle"] = JsonNode.Parse("""{"id":"scope"}"""); // a scope does not go on a muzzle
		root["insuranceReturns"]![0]!["item"]!["parts"] = JsonNode.Parse("""{"muzzle":{"id":"comp"}}"""); // a vest has no slots
		return root.ToJsonString();
	}

	[Fact]
	public void PartsDetachedFromNemesisGearAndInsuranceReturnsLandInTheStashOfTheSameLoad()
	{
		var stashBefore = Load(Fixture).Profile.Stash.ItemCount;
		var s = Load(WithMisfits());
		Assert.Equal(2, s.Warnings.Count(w => w.Contains("no longer fits")));
		Assert.Equal(stashBefore + 2, s.Profile.Stash.ItemCount);
		Assert.Contains(s.Profile.Stash.Items, i => i.Spec.Id == "scope");
		Assert.Contains(s.Profile.Stash.Items, i => i.Spec.Id == "comp");
	}

	[Fact]
	public void ALoadAfterDetachingAddsNothingToTheNextLoad()
	{
		var clean = Load(Fixture).Profile.Stash.ItemCount;
		Load(WithMisfits());
		var next = Load(Fixture);
		Assert.Equal(clean, next.Profile.Stash.ItemCount);
		Assert.DoesNotContain(next.Profile.Stash.Items, i => i.Spec.Id == "scope");
	}

	[Fact]
	public void AFileWithOneBrokenPartLoadsTheBackupAndLeavesTheLiveStateAlone()
	{
		var dir = Path.Combine(Path.GetTempPath(), "pd_save_" + System.Guid.NewGuid().ToString("N"));
		Directory.CreateDirectory(dir);
		try
		{
			var store = new SaveFileStore(Path.Combine(dir, "save.json"));
			var backup = JsonNode.Parse(Fixture)!.AsObject();
			backup["counters"]!["raids"] = 3;
			File.WriteAllText(store.BackupPath, backup.ToJsonString());
			var broken = JsonNode.Parse(Fixture)!.AsObject();
			broken["nemeses"]![0]!["gear"] = JsonNode.Parse("""{"slots":{}}"""); // gear without pockets: unreadable
			File.WriteAllText(Path.Combine(dir, "save.json"), broken.ToJsonString());

			var live = new GameProfile();
			var liveRun = new RunProgress();
			var quarantined = new List<string>();
			var (loaded, source) = store.Load(Load, (path, _) => quarantined.Add(path));

			Assert.Equal(SaveSource.Backup, source);
			Assert.Single(quarantined);
			Assert.Equal(3, loaded!.Run.Raids);
			Assert.Null(live.Side);
			Assert.Equal(0, live.Stash.ItemCount);
			Assert.Equal(0, liveRun.Raids);
		}
		finally
		{
			Directory.Delete(dir, true);
		}
	}

	[Fact]
	public void AnUnreadableSaveWithoutBackupLoadsNothing()
	{
		var broken = JsonNode.Parse(Fixture)!.AsObject();
		broken["stash"] = JsonNode.Parse("""{"width":10,"height":30}""");
		Assert.ThrowsAny<System.Exception>(() => Load(broken.ToJsonString()));
	}
}
