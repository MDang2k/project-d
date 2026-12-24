using System;
using System.Collections.Generic;
using System.Linq;
using System.Text.Json;

namespace ProjectD;

/// <summary>One complete look: the outfit pieces (file names after "outfit_") a bot wears over the box body.</summary>
public sealed record Outfit(string Name, float Weight, IReadOnlyList<string> Pieces);

/// <summary>One option of a mixed slot; an empty piece wears nothing there (bare head, bare hands).</summary>
public sealed record MixOption(string Piece, float Weight = 1f);

/// <summary>
/// What each kind of AI body can wear (data/actors/wardrobes.json, faction looks spec sections 2 and 3). A PMC's outfit
/// follows its behaviour type, so a player can read who will flank and who will rush; a ragged faction (Plünderer) rolls
/// one option per slot instead (<c>mixes</c>), so no two match but the marker slot is always worn. Pure logic.
/// </summary>
public sealed class OutfitWardrobes
{
	private const string DefaultArchetype = "operator";

	private sealed record Data(Dictionary<string, string> Textures, List<string> HandCovers,
		Dictionary<string, Dictionary<string, List<Outfit>>> Wardrobes, Dictionary<string, Dictionary<string, List<MixOption>>>? Mixes);

	private readonly Data _data;

	private OutfitWardrobes(Data data) => _data = data;

	public static OutfitWardrobes Parse(string json)
		=> new(JsonSerializer.Deserialize<Data>(json, new JsonSerializerOptions { PropertyNameCaseInsensitive = true })
			?? throw new FormatException("wardrobes: empty file"));

	/// <summary>Material name on a piece to the texture file it shares (the .glb files carry no image).</summary>
	public IReadOnlyDictionary<string, string> Textures => _data.Textures;

	public IEnumerable<string> AllPieces
		=> _data.Wardrobes.Values.SelectMany(w => w.Values).SelectMany(o => o).SelectMany(o => o.Pieces)
			.Concat(Mixes.Values.SelectMany(m => m.Values).SelectMany(o => o).Select(o => o.Piece).Where(p => p != "")).Distinct();

	private Dictionary<string, Dictionary<string, List<MixOption>>> Mixes => _data.Mixes ?? new();

	/// <summary>The mixed slots of an actor (slot to options), empty when it wears whole outfits or nothing.</summary>
	public IReadOnlyDictionary<string, List<MixOption>> MixFor(string actorId)
		=> Mixes.TryGetValue(actorId, out var m) ? m : new Dictionary<string, List<MixOption>>();

	/// <summary>The looks an actor of this archetype can have; empty when the actor has no wardrobe.</summary>
	public IReadOnlyList<Outfit> Options(string actorId, string archetype)
	{
		if (!_data.Wardrobes.TryGetValue(actorId, out var byArchetype))
			return Array.Empty<Outfit>();
		return byArchetype.TryGetValue(archetype, out var options) || byArchetype.TryGetValue(DefaultArchetype, out options)
			? options
			: Array.Empty<Outfit>();
	}

	/// <summary>A weighted pick among the options (or one pick per mixed slot); null when the actor has no wardrobe.</summary>
	public Outfit? Roll(string actorId, string archetype, Random rng)
	{
		if (Mixes.TryGetValue(actorId, out var mix))
		{
			var worn = mix.Values.Select(slot => Pick(slot, o => o.Weight, rng).Piece).Where(p => p != "").ToList();
			return new Outfit("mixed: " + string.Join(", ", worn), 1f, worn);
		}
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

	private static T Pick<T>(IReadOnlyList<T> options, Func<T, float> weight, Random rng)
	{
		var at = rng.NextDouble() * options.Sum(weight);
		foreach (var option in options)
		{
			at -= weight(option);
			if (at < 0)
				return option;
		}
		return options[^1];
	}

	/// <summary>Whether a piece of this outfit replaces the body's own hands (gloves shorter than the hand).</summary>
	public bool HidesHands(Outfit outfit) => outfit.Pieces.Any(_data.HandCovers.Contains);
}
