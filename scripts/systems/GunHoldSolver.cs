using Godot;

namespace ProjectD;

/// <summary>
/// Finds where a bot holds its gun: as near as possible to the usual spot before the chest, but close enough that both
/// wrists get to the grips. Bodies differ in arm length and shoulder width, guns in the distance to the front grip.
/// </summary>
public static class GunHoldSolver
{
	private const int Rounds = 200;

	/// <summary>
	/// The gun position nearest to <paramref name="usual"/> within <paramref name="reach"/> of both centres. A centre is
	/// the shoulder minus the wrist's offset from the gun, so the gun being in reach of it means the hand is on the grip.
	/// A gun too long for both arms stays in the right (firing) hand.
	/// </summary>
	public static Vector3 Place(Vector3 usual, Vector3 centreLeft, Vector3 centreRight, float reach)
	{
		// Dykstra's projection onto the two reach spheres: ends at the common point nearest to the start
		var at = usual;
		var (carryL, carryR) = (Vector3.Zero, Vector3.Zero);
		for (var i = 0; i < Rounds; i++)
		{
			var left = Into(at + carryL, centreLeft, reach);
			carryL = at + carryL - left;
			at = Into(left + carryR, centreRight, reach);
			carryR = left + carryR - at;
		}
		return at;
	}

	private static Vector3 Into(Vector3 point, Vector3 centre, float reach) => centre + (point - centre).LimitLength(reach);
}
