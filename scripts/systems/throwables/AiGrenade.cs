using System;
using System.Collections.Generic;
using System.Linq;
using Godot;

namespace ProjectD;

/// <summary>What an AI knows when it considers throwing a grenade (throwables spec s6).</summary>
public sealed record AiGrenadeInputs(
	bool HasGrenade,
	/// <summary>Seconds since the target was last seen or strongly cued; the AI needs it within 8.</summary>
	float SecondsSinceTargetKnown,
	float DistanceM,
	/// <summary>How long the AI has had no line of fire to the target.</summary>
	float NoLineOfFireS,
	bool ArcClear,
	bool SquadmateNearLanding,
	float CooldownLeftS,
	string Archetype,
	/// <summary>Hurt, pinned or out of options: a Rat throws only then.</summary>
	bool Cornered = false);

/// <summary>When and how an AI throws (throwables spec s6). Pure logic.</summary>
public static class AiGrenadeDecision
{
	public const float MinRangeM = 8f;
	public const float MaxRangeM = 35f;
	public const float KnownWithinS = 8f;
	public const float NoLineOfFireNeedS = 3f;
	public const float CooldownS = 15f;

	/// <summary>Chance per check that this archetype throws once all the conditions hold. Infiltrators throw often, conscripts rarely, rats almost never.</summary>
	public static float Appetite(string archetype, bool cornered) => archetype switch
	{
		"infiltrator" => 0.5f,
		"operator" => 0.3f,
		"conscript" => 0.1f,
		"rat" => cornered ? 0.5f : 0.01f,
		_ => 0.2f,
	};

	/// <summary>Whether the hard conditions of the spec hold (known target, 8 to 35 m, no line of fire for 3 s, clear arc, no squadmate near the landing, off cooldown).</summary>
	public static bool Eligible(AiGrenadeInputs i)
		=> i.HasGrenade
			&& i.CooldownLeftS <= 0f
			&& i.SecondsSinceTargetKnown <= KnownWithinS
			&& i.DistanceM is >= MinRangeM and <= MaxRangeM
			&& i.NoLineOfFireS >= NoLineOfFireNeedS
			&& i.ArcClear
			&& !i.SquadmateNearLanding;

	public static bool ShouldThrow(AiGrenadeInputs i, Random rng)
		=> Eligible(i) && rng.NextDouble() < Appetite(i.Archetype, i.Cornered);

	/// <summary>Seconds the AI cooks the grenade before throwing: infiltrators 1 s, conscripts sometimes forget, the rest hold it only to throw.</summary>
	public static float CookS(string archetype, Random rng) => archetype switch
	{
		"infiltrator" => 1f,
		"conscript" => 0f,
		_ => rng.NextDouble() < 0.25 ? 0.5f : 0f,
	};

	/// <summary>Radius of the error of the throw around the target: good throwers land close, conscripts wide.</summary>
	public static float ErrorRadiusM(string archetype) => archetype switch
	{
		"infiltrator" => 0.8f,
		"operator" => 1.5f,
		"conscript" => 4.5f,
		"rat" => 3f,
		_ => 2.2f,
	};

	/// <summary>Operators throw smoke when they retreat, to break the line; nobody else does in this pass.</summary>
	public static bool ShouldSmoke(string archetype, bool retreating, bool hasSmoke, float cooldownLeftS)
		=> hasSmoke && retreating && cooldownLeftS <= 0f && archetype == "operator";

	// ---- dodging

	/// <summary>
	/// Whether a bot reacts to a grenade: it sees one land within 10 m or hears the clink within 8 m. Grenades it threw
	/// itself are ignored (it knows where they are).
	/// </summary>
	public static bool ShouldDodge(float distanceM, bool seesIt, bool heardClink, bool ownGrenade)
		=> !ownGrenade && ((seesIt && distanceM <= 10f) || (heardClink && distanceM <= 8f));

	/// <summary>An AI that hears a grenade pin pulled near it: an infiltrator rushes the thrower, everyone else gets away from it.</summary>
	public static bool PinSendsBotToCover(string archetype) => archetype != "infiltrator";
}

/// <summary>Where a thrown grenade goes (throwables spec s6): the launch velocity that lands it on a point. Pure logic.</summary>
public static class ThrowSolver
{
	/// <summary>The low-arc launch velocity at a given speed that reaches the target, or null when it is out of range.</summary>
	public static Vector3? Velocity(Vector3 from, Vector3 to, float speed, float gravity = 9.8f)
	{
		var flat = new Vector3(to.X - from.X, 0f, to.Z - from.Z);
		var d = flat.Length();
		if (d < 0.01f)
			return Vector3.Up * speed;
		var dy = to.Y - from.Y;
		var v2 = speed * speed;
		var disc = v2 * v2 - gravity * (gravity * d * d + 2f * dy * v2);
		if (disc < 0f)
			return null;
		var tan = (v2 - MathF.Sqrt(disc)) / (gravity * d);
		var angle = MathF.Atan(tan);
		return flat / d * (speed * MathF.Cos(angle)) + Vector3.Up * (speed * MathF.Sin(angle));
	}

	/// <summary>Points along the flight, for checking that nothing is in the way.</summary>
	public static List<Vector3> Arc(Vector3 from, Vector3 velocity, float gravity = 9.8f, float stepS = 0.1f, float maxS = 3f)
	{
		var list = new List<Vector3> { from };
		for (var t = stepS; t <= maxS; t += stepS)
		{
			var p = from + velocity * t + Vector3.Down * (0.5f * gravity * t * t);
			list.Add(p);
			if (p.Y < from.Y - 3f)
				break;
		}
		return list;
	}
}

/// <summary>
/// Which grenades an AI carries (throwables spec s6), from its actor's <c>grenade_table</c> cell (faction rules spec s3).
/// A cell is independent rolls separated by <c>;</c>. Each roll is <c>items:chance</c>; items are one id, or several
/// joined by <c>|</c> of which one is picked when the roll succeeds; <c>id*7</c> gives that id a weight of 7 in the
/// pick. Pure logic.
/// </summary>
public sealed class GrenadeTable
{
	public sealed record Roll(IReadOnlyList<(string Item, int Weight)> Items, double Chance);

	public static readonly GrenadeTable Empty = new(Array.Empty<Roll>());

	private GrenadeTable(IReadOnlyList<Roll> rolls) => Rolls = rolls;

	public IReadOnlyList<Roll> Rolls { get; }

	/// <summary>Parses a cell; a blank cell carries nothing. Throws <see cref="FormatException"/> on a malformed roll.</summary>
	public static GrenadeTable Parse(string? cell)
	{
		var rolls = new List<Roll>();
		foreach (var part in (cell ?? "").Split(';', StringSplitOptions.RemoveEmptyEntries | StringSplitOptions.TrimEntries))
		{
			var colon = part.LastIndexOf(':');
			if (colon <= 0 || !double.TryParse(part[(colon + 1)..], System.Globalization.NumberStyles.Float,
				System.Globalization.CultureInfo.InvariantCulture, out var chance) || chance < 0 || chance > 1)
				throw new FormatException($"grenade roll '{part}' is not items:chance");
			var items = new List<(string, int)>();
			foreach (var option in part[..colon].Split('|', StringSplitOptions.TrimEntries))
			{
				var star = option.IndexOf('*');
				var id = star < 0 ? option : option[..star];
				var weight = star < 0 ? 1 : int.TryParse(option[(star + 1)..], out var w) && w > 0 ? w
					: throw new FormatException($"grenade weight in '{option}' is not a whole number above 0");
				if (id.Length == 0)
					throw new FormatException($"grenade roll '{part}' has an empty item");
				items.Add((id, weight));
			}
			rolls.Add(new Roll(items, chance));
		}
		return new GrenadeTable(rolls);
	}

	/// <summary>The grenades one AI starts with: each roll independently, one weighted pick per roll that succeeds.</summary>
	public List<string> RollItems(Random rng)
	{
		var items = new List<string>();
		foreach (var roll in Rolls)
		{
			if (rng.NextDouble() >= roll.Chance)
				continue;
			var pick = rng.Next(roll.Items.Sum(i => i.Weight));
			foreach (var (item, weight) in roll.Items)
			{
				if ((pick -= weight) < 0)
				{
					items.Add(item);
					break;
				}
			}
		}
		return items;
	}
}
