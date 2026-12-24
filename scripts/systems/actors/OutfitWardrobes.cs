using System;
using System.Collections.Generic;
using System.Linq;
using System.Text.Json;
using System.Text.Json.Serialization;

namespace ProjectD;

/// <summary>
/// One complete look: a whole character model (file name in assets/models/characters). <paramref name="Own"/> lists the
/// slots whose gear (helmet, vest, sack on the back) is already part of the model, so the worn item is not drawn a second time over it.
/// </summary>
public sealed record Outfit(string Name, float Weight, string Body, IReadOnlyList<EquipSlot>? Own = null);

/// <summary>
/// What each kind of AI body can look like (data/actors/wardrobes.json, faction looks spec sections 2 and 3). A PMC's
/// look follows its behaviour type, so a player can read who will flank and who will rush; an actor without a list for
/// its type uses the operator one. Pure logic.
/// </summary>
public sealed class OutfitWardrobes
{
	private const string DefaultArchetype = "operator";

	private static readonly JsonSerializerOptions Json = new() { PropertyNameCaseInsensitive = true, Converters = { new JsonStringEnumConverter() } };

	private sealed record Data(Dictionary<string, Dictionary<string, List<Outfit>>> Wardrobes);

	private readonly Data _data;

	private OutfitWardrobes(Data data) => _data = data;

	public static OutfitWardrobes Parse(string json)
		=> new(JsonSerializer.Deserialize<Data>(json, Json) ?? throw new FormatException("wardrobes: empty file"));

	public IEnumerable<Outfit> All => _data.Wardrobes.Values.SelectMany(w => w.Values).SelectMany(o => o);

	/// <summary>The looks an actor of this archetype can have; empty when the actor has no wardrobe.</summary>
	public IReadOnlyList<Outfit> Options(string actorId, string archetype)
	{
		if (!_data.Wardrobes.TryGetValue(actorId, out var byArchetype))
			return Array.Empty<Outfit>();
		return byArchetype.TryGetValue(archetype, out var options) || byArchetype.TryGetValue(DefaultArchetype, out options)
			? options
			: Array.Empty<Outfit>();
	}

	/// <summary>A weighted pick among the options; null when the actor has no wardrobe.</summary>
	public Outfit? Roll(string actorId, string archetype, Random rng)
	{
		var options = Options(actorId, archetype);
		if (options.Count == 0)
			return null;
		var at = rng.NextDouble() * options.Sum(o => o.Weight);
		foreach (var option in options)
		{
			at -= option.Weight;
			if (at < 0)
				return option;
		}
		return options[^1];
	}
}
