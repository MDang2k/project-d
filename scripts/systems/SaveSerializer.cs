using System;
using System.Collections.Generic;
using System.Text.Json.Nodes;

namespace ProjectD;

/// <summary>What a save says about itself besides the parts.</summary>
public sealed record SaveHeader(int Version, bool RaidInProgress);

/// <summary>A save read completely into its own run and profile, ready to replace the live ones.</summary>
public sealed record LoadedSave(SaveHeader Header, RunProgress Run, GameProfile Profile, List<string> Warnings);

/// <summary>
/// Converts run state and the profile to and from the save format (GDD s15) by looping over the save parts
/// (<see cref="SaveParts.For"/>). Pure logic: item specs are supplied through a lookup so nothing here needs the engine.
/// </summary>
public static class SaveSerializer
{
	/// <summary>Bump with a <see cref="SaveMigrator"/> step when the shape changes.</summary>
	public const int CurrentVersion = 13;

	public static string ToJson(RunProgress run, GameProfile profile, CharacterInventory? character, bool raidInProgress)
	{
		var root = new JsonObject { ["version"] = CurrentVersion, ["raidInProgress"] = raidInProgress };
		foreach (var part in SaveParts.For(run, profile, character))
			part.Write(root);
		return root.ToJsonString(SaveJson.Options);
	}

	/// <summary>Reads a save into a new run and a profile from <paramref name="newProfile"/>; throws when any part is unusable.</summary>
	public static LoadedSave ReadFresh(string json, Func<GameProfile> newProfile, Func<string, ItemSpec?> lookup)
	{
		var run = new RunProgress();
		var profile = newProfile();
		var warnings = new List<string>();
		return new LoadedSave(Read(json, run, profile, lookup, warnings), run, profile, warnings);
	}

	/// <summary>
	/// Reads a save into <paramref name="run"/> and <paramref name="profile"/>, which must be fresh: a part that throws
	/// leaves them half-filled, so the caller swaps them in only when this returns.
	/// </summary>
	public static SaveHeader Read(string json, RunProgress run, GameProfile profile, Func<string, ItemSpec?> lookup,
		List<string> warnings, SaveMigrator? migrator = null)
	{
		var root = (migrator ?? SaveMigrator.Default).Migrate(json);
		var ctx = new LoadContext(lookup, warnings);
		foreach (var part in SaveParts.For(run, profile, null))
			part.Read(root, ctx);
		// Parts orphaned by spec drift go to the stash, or are dropped with a warning when it is full.
		foreach (var orphan in ctx.Detached)
		{
			if (!profile.Stash.TryPlaceAnywhere(orphan))
				warnings.Add($"stash full: detached part '{orphan.Spec.Id}' was dropped");
		}
		return new SaveHeader(SaveJson.Get<int>(root, "version"), SaveJson.Get<bool>(root, "raidInProgress"));
	}
}
