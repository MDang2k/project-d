using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using ProjectD;
using Xunit;

public class OutfitWardrobesTests
{
	private static string Root()
	{
		var dir = new DirectoryInfo(AppContext.BaseDirectory);
		while (dir is not null && !File.Exists(Path.Combine(dir.FullName, "project.godot")))
			dir = dir.Parent;
		return dir!.FullName;
	}

	private static OutfitWardrobes Shipped()
		=> OutfitWardrobes.Parse(File.ReadAllText(Path.Combine(Root(), "data", "actors", "wardrobes.json")));

	private static Dictionary<string, int> Rolls(string actor, string archetype, int count = 4000)
	{
		var rng = new Random(11);
		var shipped = Shipped();
		return Enumerable.Range(0, count).Select(_ => shipped.Roll(actor, archetype, rng)!.Name)
			.GroupBy(n => n).ToDictionary(g => g.Key, g => g.Count());
	}

	[Theory]
	[InlineData("allied_pmc", "infiltrator", "assault")]
	[InlineData("allied_pmc", "rat", "flanker")]
	[InlineData("soviet_pmc", "infiltrator", "assault")]
	[InlineData("soviet_pmc", "rat", "flanker")]
	[InlineData("bandenfuehrer", "conscript", "leather coat")]
	[InlineData("harker_squad", "infiltrator", "deserter")]
	public void ArchetypePicksTheOutfit(string actor, string archetype, string outfit)
		=> Assert.Equal(new[] { outfit }, Rolls(actor, archetype, 200).Keys);

	[Theory]
	[InlineData("allied_pmc")]
	[InlineData("soviet_pmc")]
	public void OperatorsAreRiflemenAndSometimesMarksmen(string actor)
	{
		var rolls = Rolls(actor, "operator");
		var marksmen = rolls.Where(r => r.Key.StartsWith("marksman")).Sum(r => r.Value);
		Assert.InRange(marksmen / 4000f, 0.17f, 0.23f); // riflemen to marksmen 4 to 1
		Assert.Equal(4000 - marksmen, rolls["rifleman"]);
	}

	[Fact]
	public void PluendererRollThreeLooksAndGasMasksAreRare()
	{
		var rolls = Rolls("looter", "conscript");
		Assert.Equal(3, rolls.Count);
		Assert.InRange(rolls["parka and gas mask"] / 4000f, 0.08f, 0.12f);
	}

	[Fact]
	public void EveryLookHasAModelOfItsOwn()
	{
		var bodies = Shipped().All.Select(o => o.Body).ToList();
		Assert.Equal(bodies.Count, bodies.Distinct().Count());
		foreach (var body in bodies)
			Assert.True(File.Exists(Path.Combine(Root(), "assets", "models", "characters", $"{body}.glb")), body);
	}

	[Fact]
	public void OnlyLooksWithAHelmetAndVestModelledInStandInForTheWornItems()
		=> Assert.Equal(new[] { "soldier_allied_rifleman", "soldier_deserter", "soldier_soviet_rifleman" },
			Shipped().All.Where(o => o.Own is { } own && own.Contains(EquipSlot.Head) && own.Contains(EquipSlot.Vest)).Select(o => o.Body).Order());

	/// <summary>WornGear hides the "_head_" meshes under a worn helmet, so hats and square hair must be a mesh of their own.</summary>
	[Fact]
	public void EveryLookThatCanGetAHelmetCanTakeItsHatOff()
	{
		foreach (var look in Shipped().All.Where(o => o.Own?.Contains(EquipSlot.Head) != true))
			Assert.True(System.Text.Encoding.Latin1.GetString(File.ReadAllBytes(
				Path.Combine(Root(), "assets", "models", "characters", $"{look.Body}.glb"))).Contains("_head_"), look.Body);
	}

	[Fact]
	public void UnknownActorHasNoWardrobeAndUnknownArchetypeDressesAsAnOperator()
	{
		var shipped = Shipped();
		Assert.Null(shipped.Roll("harker", "infiltrator", new Random(1)));
		Assert.Equal(shipped.Options("allied_pmc", "operator"), shipped.Options("allied_pmc", ""));
	}

	[Fact]
	public void TheSameSeedGivesTheSameOutfit()
	{
		var shipped = Shipped();
		Assert.Equal(shipped.Roll("soviet_pmc", "operator", new Random(5)), shipped.Roll("soviet_pmc", "operator", new Random(5)));
	}
}
