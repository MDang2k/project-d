using System;
using System.IO;
using System.Linq;
using Xunit;

namespace ProjectD.Tests;

/// <summary>The Kreuzdorf layout (data/maps/kreuzdorf.layout.json) against the raid map standard and its spec.</summary>
public class KreuzdorfLayoutTests
{
	private static string RepoFile(string rel)
	{
		var dir = AppContext.BaseDirectory;
		while (dir != null && !File.Exists(Path.Combine(dir, "Project D.csproj")))
			dir = Path.GetDirectoryName(dir);
		return Path.Combine(dir!, rel);
	}

	private static MapLayout Layout() => MapLayout.Parse(File.ReadAllText(RepoFile("data/maps/kreuzdorf.layout.json")));

	[Fact]
	public void TheLayoutParsesAndPassesTheValidator()
	{
		var report = MapValidator.Validate(Layout());
		Assert.True(report.Ok, string.Join("\n", report.Issues.Select(i => $"{i.Rule}: {i.Message}")));
	}

	[Fact]
	public void MatchesTheSpecNumbers()
	{
		var l = Layout();
		Assert.Equal(new[] { 280f, 280f }, l.Size);
		Assert.Equal(25, l.RaidMinutes);
		Assert.Equal(6, l.OfType("playerSpawn").Count());
		Assert.Equal(4, l.OfType("extract").Count());
		Assert.Single(l.OfType("extract").Where(e => e.Prop("kind") == "paid")); // the boat at the mill
		Assert.Equal(new[] { "border_strip", "hochwald" }, l.OfType("transit").Select(t => t.Prop("to")).OrderBy(s => s));
		Assert.Equal(2, l.OfType("arrival").Count());
		Assert.Equal(2, l.OfType("lock").Count());
		Assert.Equal(3, l.OfType("knowledgeSpot").Count());
		Assert.Equal(3, l.OfType("questZone").Count());
		Assert.Empty(l.OfType("deposit")); // no Ewigstein in the outer ring
		Assert.NotEmpty(l.OfType("bossRoute"));
	}

	[Fact]
	public void TheMedicalHubHasThreeDrugStoresAndAHospital()
	{
		var ids = Layout().Buildings.Select(b => b.Id).ToList();
		foreach (var id in new[] { "klinik", "pharmacy", "drogerie", "petrol_shop", "church", "church_tower", "water_mill" })
			Assert.Contains(id, ids);
		Assert.Equal(12, ids.Count(i => i.StartsWith("house_")));
		Assert.True(Layout().Buildings.Where(b => b.Id.StartsWith("house_")).Count(b => b.Enterable) >= 6);
	}

	[Fact]
	public void TheFordIsShallowEnoughToWalkAndTheRestOfTheRiverIsNot()
	{
		var terrain = Layout().Terrain.ToDictionary(t => t.Id);
		Assert.Equal(0.3f, terrain["river_ford"].Height);
		Assert.True(terrain["river_north"].Height > 0.5f && terrain["river_south"].Height > 0.5f);
	}
}
