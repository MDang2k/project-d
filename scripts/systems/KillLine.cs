using System;

namespace ProjectD;

/// <summary>What dealt damage. The last one before the death is what the player died of.</summary>
public enum DamageCause { Hit, Grenade, Mine, Fire, Bleeding, Starvation, Exposure }

/// <summary>
/// The line on the result screen that says what killed the player (death and ragdoll spec s2): "Allied PMC, FAL-type rifle,
/// about 80 m, thorax; bled out". The killer comes from <see cref="KillerInfo"/>, so it is always the one the nemesis is made of.
/// </summary>
public static class KillLine
{
	public static string Of(KillerInfo? killer, DamageCause cause)
	{
		if (killer is null)
			return GameText.KilledAlone(cause);
		var line = Who(killer);
		var weapon = killer.Grenade ? GameText.Get("kill.grenade") : killer.WeaponId is { } id ? GameText.ItemName(id) : null;
		if (weapon is not null)
			line += ", " + weapon;
		if (killer.DistanceM is { } distance)
			line += ", " + Distance(distance);
		if (killer.BodyPart is { } part)
			line += ", " + GameText.BodyPartName(part);
		// the hit alone did not do it
		if (cause is not (DamageCause.Hit or DamageCause.Grenade))
			line += "; " + GameText.KilledAfter(cause);
		return line;
	}

	/// <summary>An actor with a name of its own (a Bandenführer), else one member of the faction.</summary>
	private static string Who(KillerInfo killer)
		=> killer.ActorId is { } actor && GameText.Has(GameText.ActorKey(actor)) ? GameText.ActorName(actor) : GameText.FactionMember(killer.Faction);

	/// <summary>Rough on purpose, in tens of metres.</summary>
	private static string Distance(float metres)
		=> metres < 10f ? GameText.Get("kill.close") : GameText.Get("kill.distance", (int)MathF.Round(metres / 10f) * 10);
}
