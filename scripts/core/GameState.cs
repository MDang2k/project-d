using System.Linq;
using Godot;

namespace ProjectD;

/// <summary>
/// Autoload (CLAUDE.md approved list): holds the long-lived <see cref="GameProfile"/> (side, stash)
/// next to the in-memory run. <see cref="RunState.Current"/> stays the run holder so the player and
/// raid code need no changes. Created before SaveManager so the save can fill it at boot.
/// </summary>
public partial class GameState : Node
{
	public static GameState? Instance { get; private set; }

	public GameProfile Profile { get; private set; } = new();

	/// <summary>Replaces the profile with one read completely from the save (save parts spec s3).</summary>
	public void ReplaceProfile(GameProfile profile) => Profile = profile;

	public RunProgress Run => RunState.Current;

	private const string SkillsDir = "res://data/skills";

	public override void _Ready()
	{
		Instance = this;
		Profile = NewProfile();
		GD.Print($"SKILLS registered {Profile.Skills.Specs.Count()}");
		GD.Print($"KNOWLEDGE registered {Profile.Knowledge.Specs.Count()}");
		// dev: --knowcode=id unlocks knowledge at boot, before any scene reads it (a headless or --shot run never saves)
		if (OS.GetCmdlineUserArgs().FirstOrDefault(a => a.StartsWith("--knowcode="))?["--knowcode=".Length..] is { } know)
			Profile.Knowledge.Unlock(know);
	}

	/// <summary>An empty profile with the skill and knowledge data registered; a save is read into one of these.</summary>
	public GameProfile NewProfile()
	{
		var profile = new GameProfile();
		LoadSkills(profile.Skills);
		foreach (var spec in KnowledgeCatalog.All)
			profile.Knowledge.Register(spec);
		return profile;
	}

	/// <summary>Registers every skill in data/skills with a skill book; bad numbers are skipped with a warning.</summary>
	private static void LoadSkills(SkillBook skills)
	{
		using var dir = DirAccess.Open(SkillsDir);
		if (dir is null)
		{
			GD.PushWarning($"[Skills] {SkillsDir} not found");
			return;
		}
		dir.ListDirBegin();
		for (var name = dir.GetNext(); name != ""; name = dir.GetNext())
		{
			var file = name.EndsWith(".remap") ? name[..^".remap".Length] : name;
			if (dir.CurrentIsDir() || !file.EndsWith(".tres") || GD.Load<SkillData>($"{SkillsDir}/{file}") is not { } data)
				continue;
			var spec = data.ToSpec();
			if (spec.Problems() is { Count: > 0 } problems)
				GD.PushWarning($"[Skills] {file}: {string.Join("; ", problems)}");
			else
				skills.Register(spec);
		}
		dir.ListDirEnd();
	}
}
