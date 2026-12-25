using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text.RegularExpressions;
using Xunit;

namespace ProjectD.Tests;

/// <summary>
/// A missing text key shows on screen as the key itself and fails nothing (MDang2k/project-d#9). Every key built from an
/// id goes through a named <see cref="GameText"/> method; this feeds every enum value and every data id through them.
/// </summary>
public class TextKeyGuardTests
{
	private static string RepoFile(string rel)
	{
		var dir = AppContext.BaseDirectory;
		while (dir != null && !File.Exists(Path.Combine(dir, "Project D.csproj")))
			dir = Path.GetDirectoryName(dir);
		return Path.Combine(dir!, rel);
	}

	private static IEnumerable<string> Tres(string folder)
		=> Directory.GetFiles(RepoFile(folder), "*.tres", SearchOption.AllDirectories).Select(File.ReadAllText);

	/// <summary>The <c>Id</c> of each resource in a folder (one per file).</summary>
	private static IEnumerable<string> ResourceIds(string folder)
		=> Tres(folder).Select(t => Regex.Match(t, @"(?m)^\[resource\][\s\S]*?^Id = ""([^""]+)""").Groups[1].Value);

	/// <summary>Values of a field in any sub-resource of the quest files (objectives).</summary>
	private static IEnumerable<string> QuestField(string field)
		=> Tres("data/quests").SelectMany(t => Regex.Matches(t, $@"(?m)^{field} = ""([^""]+)""").Select(m => m.Groups[1].Value)).Distinct();

	/// <summary>Slot ids: the <c>Id</c> of every WeaponSlotData sub-resource in weapons and parts.</summary>
	private static IEnumerable<string> SlotIds()
	{
		foreach (var text in Tres("data"))
		{
			var script = Regex.Match(text, @"path=""res://scripts/weapons/WeaponSlotData\.cs"" id=""([^""]+)""");
			if (!script.Success)
				continue;
			foreach (var block in Regex.Split(text, @"(?m)^(?=\[)").Where(b => b.Contains($"script = ExtResource(\"{script.Groups[1].Value}\")")))
				if (Regex.Match(block, @"(?m)^Id = ""([^""]+)""") is { Success: true } id)
					yield return id.Groups[1].Value;
		}
	}

	private static void AllResolve(IEnumerable<string> keys)
	{
		var list = keys.ToList();
		Assert.NotEmpty(list);
		var missing = list.Where(k => !GameText.Has(k)).Distinct().ToList();
		Assert.True(missing.Count == 0, "missing text keys: " + string.Join(", ", missing));
	}

	[Fact]
	public void EveryFactionHasAName() => AllResolve(Enum.GetValues<Faction>().Select(GameText.FactionKey));

	[Fact]
	public void EveryPartOfTheKillLineHasText()
		=> AllResolve(Enum.GetValues<Faction>().Select(GameText.FactionMemberKey)
			.Concat(Enum.GetValues<BodyPart>().Select(GameText.BodyPartKey))
			.Concat(Enum.GetValues<DamageCause>().SelectMany(c => new[] { GameText.KilledAloneKey(c), GameText.KilledAfterKey(c) })));

	[Fact]
	public void EveryActorAQuestNamesHasAName() => AllResolve(QuestField("ActorId").Select(GameText.ActorKey));

	[Fact]
	public void EveryQuestZoneHasAName() => AllResolve(QuestField("ZoneId").Select(GameText.ZoneKey));

	[Fact]
	public void EveryTraderHasAName() => AllResolve(ResourceIds("data/traders").Select(GameText.TraderKey));

	[Fact]
	public void EveryReputationTargetHasAName()
		=> AllResolve(ReputationSummary.Traders.Select(GameText.TraderKey).Concat(Factions.WithReputation.Select(f => f.TextKey)));

	[Fact]
	public void EveryWeaponSlotHasAName()
	{
		var slots = SlotIds().Distinct().ToList();
		Assert.Contains("barrel", slots); // the scan found the slot trees
		AllResolve(slots.Select(GameText.SlotKey));
	}

	[Fact]
	public void EverySkillHasAName() => AllResolve(ResourceIds("data/skills").Select(GameText.SkillKey));

	[Fact]
	public void EveryKnowledgeEntryHasATitle() => AllResolve(ResourceIds("data/knowledge").Select(GameText.KnowledgeTitleKey));

	[Fact]
	public void EveryJournalKindHasAHeading() => AllResolve(Enum.GetValues<KnowledgeKind>().Select(GameText.JournalKindKey));

	[Fact]
	public void EveryKillObjectiveWeaponClassHasText()
		=> AllResolve(Enum.GetValues<WeaponClass>().Where(w => w != WeaponClass.None).Select(GameText.WeaponClassWithKey));

	[Fact]
	public void EveryQuestTitleAndDescriptionExists()
		=> AllResolve(Tres("data/quests").SelectMany(t => Regex.Matches(t, @"(?m)^(?:TitleKey|DescriptionKey) = ""([^""]+)""").Select(m => m.Groups[1].Value)));

	[Fact]
	public void KeysAreBuiltOnlyInsideGameText()
	{
		var built = new Regex(@"GameText\.Get\(\s*""[a-z_.]+\.""\s*\+");
		var offenders = Directory.GetFiles(RepoFile("scripts"), "*.cs", SearchOption.AllDirectories)
			.Where(f => !f.EndsWith("GameText.cs") && built.IsMatch(File.ReadAllText(f)))
			.Select(Path.GetFileName).ToList();
		Assert.True(offenders.Count == 0, "build the key in a GameText method: " + string.Join(", ", offenders));
	}
}
