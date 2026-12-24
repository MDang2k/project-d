using System;
using System.Globalization;

namespace ProjectD;

/// <summary>
/// The followers a gang leader spawns with (faction looks spec s1), from the leader actor's <c>gang</c> cell:
/// <c>looter:1-3</c> is 1 to 3 <c>looter</c> followers, <c>looter:2</c> exactly 2. Pure logic.
/// </summary>
public sealed record GangSpec(string Follower, int Min, int Max)
{
	/// <summary>Null for a blank cell (the actor leads no gang). Throws <see cref="FormatException"/> on a malformed one.</summary>
	public static GangSpec? Parse(string? cell)
	{
		if (string.IsNullOrWhiteSpace(cell))
			return null;
		var parts = cell.Split(':', StringSplitOptions.TrimEntries);
		if (parts.Length != 2 || parts[0] == "")
			throw new FormatException($"gang '{cell}' is not follower:min-max");
		var range = parts[1].Split('-', StringSplitOptions.TrimEntries);
		int N(string s) => int.TryParse(s, NumberStyles.None, CultureInfo.InvariantCulture, out var n)
			? n : throw new FormatException($"gang '{cell}' has a bad count");
		var min = N(range[0]);
		var max = range.Length == 2 ? N(range[1]) : range.Length == 1 ? min : throw new FormatException($"gang '{cell}' has a bad count");
		if (min > max)
			throw new FormatException($"gang '{cell}' has min above max");
		return new GangSpec(parts[0], min, max);
	}

	public int RollCount(Random rng) => rng.Next(Min, Max + 1);
}
