using System;

namespace ProjectD;

/// <summary>
/// Quitting or crashing mid-raid counts as death on next launch (GDD s15). The save written at raid start carries the
/// at-risk loadout and <c>raidInProgress</c>; the death goes through <see cref="RaidEnd"/> like any other (no killer).
/// </summary>
public static class RaidRecovery
{
	/// <returns>The settled raid when a death was recorded, null for a clean save.</returns>
	public static RaidEndSummary? Apply(bool raidInProgress, RunProgress run, GameProfile profile,
		Func<string, TraderLevelSpec?> traderLevel, Func<double> random)
	{
		if (!raidInProgress)
			return null;
		var input = new RaidEndInput(RaidOutcome.Killed, run.Inventory ?? new CharacterInventory(), random, traderLevel);
		return RaidEnd.Settle(input, profile, run);
	}
}
