using System;
using System.Collections.Generic;
using System.Linq;
using System.Text.Json;
using System.Text.Json.Nodes;

namespace ProjectD;

/// <summary>The file was written by a newer build than this one understands.</summary>
public sealed class SaveTooNewException(int found, int supported)
	: Exception($"save version {found} is newer than supported {supported}");

/// <summary>
/// Brings an older save up to <see cref="SaveSerializer.CurrentVersion"/> by running one step per
/// version over the raw JSON. Add a step to <see cref="Default"/> whenever the format changes.
/// </summary>
public sealed class SaveMigrator
{
	private readonly int _current;
	private readonly IDictionary<int, Action<JsonObject>> _steps;

	public SaveMigrator(int currentVersion, IDictionary<int, Action<JsonObject>>? steps = null)
	{
		_current = currentVersion;
		_steps = steps ?? new Dictionary<int, Action<JsonObject>>();
	}

	// Each entry N upgrades a version-N object in place to the shape of N+1; the migrator stamps the version.
	public static SaveMigrator Default { get; } = new(SaveSerializer.CurrentVersion, new Dictionary<int, Action<JsonObject>>
	{
		// 12 -> 13: the Plünderer merge (faction looks spec s1). The bandits standing becomes the looters standing, and a
		// bandit nemesis ("bandits" from step 11, or "Bandits" that step 11 could no longer parse) becomes a looter that
		// comes back as a Bandenführer.
		[12] = root =>
		{
			if (root["reputation"] is JsonObject rep && rep["bandits"] is { } standing)
			{
				rep.Remove("bandits");
				rep["looters"] = standing.DeepClone();
			}
			foreach (var n in (root["nemeses"] as JsonArray ?? new JsonArray()).OfType<JsonObject>())
			{
				if (n["faction"] is JsonValue v && v.TryGetValue<string>(out var name) && name is "bandits" or "Bandits")
				{
					n["faction"] = "looters";
					n["actor"] = "bandenfuehrer";
				}
			}
		},
		// 11 -> 12: nemesis factions are faction ids ("Bandits" -> "bandits"); a name no faction has is left for the
		// nemeses part to warn about.
		[11] = root =>
		{
			foreach (var n in (root["nemeses"] as JsonArray ?? new JsonArray()).OfType<JsonObject>())
			{
				if (n["faction"] is JsonValue v && v.TryGetValue<string>(out var name) && Enum.TryParse<Faction>(name, out var f))
					n["faction"] = Factions.Of(f).Id;
			}
		},
		// 10 -> 11: brought-in marks. A save written mid-raid marks everything carried, so a crash recovery cannot flag
		// the player's own secure container contents as found.
		[10] = root =>
		{
			if (root["raidInProgress"] is JsonValue v && v.TryGetValue<bool>(out var inRaid) && inRaid && root["character"] is JsonObject character)
				MarkBroughtIn(character);
		},
		// 1 -> 2: side and stash arrive with the hub; needsKit is retired (extra properties are ignored on read).
		[1] = root =>
		{
			root["side"] = null;
			root["stash"] = new JsonObject
			{
				["width"] = GameProfile.StashWidth,
				["height"] = GameProfile.StashHeight,
				["items"] = new JsonArray(),
			};
			root.Remove("needsKit");
		},
		// 2 -> 3: per-trader level and spent money.
		[2] = root => root["traders"] = new JsonObject(),
		// 3 -> 4: insurance returns queue (item flags default to not insured).
		[3] = root => root["insuranceReturns"] = new JsonArray(),
		// 9 -> 10: knowledge (a missing map means nothing known yet).
		[9] = root => root["knowledge"] = new JsonObject(),
		// 8 -> 9: nemeses (a missing list means none).
		[8] = root => root["nemeses"] = new JsonArray(),
		// 7 -> 8: skill XP (a missing map means no XP yet).
		[7] = root => root["skills"] = new JsonObject(),
		// 6 -> 7: examined parts and saved presets (missing lists mean none).
		[6] = _ => { },
		// 5 -> 6: attached weapon parts (a missing "parts" map means no parts; defaults fill required slots on load).
		[5] = _ => { },
		// 4 -> 5: quests, tracking, unlocked traders, pending rewards (item flag foundInRaid defaults to false).
		[4] = root =>
		{
			root["quests"] = new JsonObject();
			root["tracked"] = null;
			root["unlockedTraders"] = new JsonArray();
			root["pendingRewards"] = new JsonArray();
			root["reputation"] = new JsonObject();
		},
	});

	/// <summary>Sets broughtIn on every item object under this node (slots, pockets, grids, magazines, parts).</summary>
	private static void MarkBroughtIn(JsonNode? node)
	{
		switch (node)
		{
			case JsonObject obj:
				if (obj.ContainsKey("id") && obj.ContainsKey("count"))
					obj["broughtIn"] = true;
				foreach (var (_, child) in obj.ToList())
					MarkBroughtIn(child);
				break;
			case JsonArray arr:
				foreach (var child in arr)
					MarkBroughtIn(child);
				break;
		}
	}

	public JsonObject Migrate(string json)
	{
		if (string.IsNullOrWhiteSpace(json))
			throw new JsonException("save file is empty");
		if (JsonNode.Parse(json) is not JsonObject root)
			throw new JsonException("save is not a JSON object");
		var version = root["version"] is JsonValue v && v.TryGetValue<int>(out var n)
			? n
			: throw new JsonException("save has no version");
		if (version > _current)
			throw new SaveTooNewException(version, _current);
		while (version < _current)
		{
			if (!_steps.TryGetValue(version, out var step))
				throw new JsonException($"no migration from save version {version}");
			step(root);
			version++;
			root["version"] = version;
		}
		return root;
	}
}
