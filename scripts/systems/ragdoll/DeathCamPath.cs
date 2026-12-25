using System;
using System.Collections.Generic;
using System.Linq;
using Godot;

namespace ProjectD;

/// <summary>Where a camera is and looks, angles in radians (yaw 0 looks along -Z, a negative pitch looks down).</summary>
public readonly record struct CamView(Vector3 At, float Yaw, float Pitch);

/// <summary>
/// The flight of the camera at the player's death (death and ragdoll spec s2): out of the head to a place behind and above
/// the body, then a slow turn toward where the killing hit came from. It never marks or follows the killer.
/// </summary>
public static class DeathCamPath
{
	/// <summary>Turns off "behind the body" to try when a wall is there, degrees.</summary>
	private static readonly float[] Around = { 0f, 50f, -50f, 100f, -100f, 180f };

	/// <summary>Places the camera could go to, best first.</summary>
	/// <param name="feet">Where the player stood.</param>
	/// <param name="yaw">Where the player faced.</param>
	public static IReadOnlyList<Vector3> Places(Vector3 feet, float yaw, RagdollTuning t)
		=> Around.Select(deg => feet + Vector3.Up * t.CamUpM + Vector3.Back.Rotated(Vector3.Up, yaw + Mathf.DegToRad(deg)) * t.CamBackM).ToList();

	/// <summary>Index of the first place the way to is (nearly) clear, else of the one with the longest clear way.</summary>
	/// <param name="clear">Per place, the clear share of the way there, 0 to 1.</param>
	public static int Pick(IReadOnlyList<float> clear)
	{
		var best = 0;
		for (var i = 0; i < clear.Count; i++)
		{
			if (clear[i] >= 0.9f)
				return i;
			if (clear[i] > clear[best])
				best = i;
		}
		return best;
	}

	public static (float Yaw, float Pitch) Angles(Vector3 direction)
		=> (MathF.Atan2(-direction.X, -direction.Z), MathF.Atan2(direction.Y, new Vector2(direction.X, direction.Z).Length()));

	/// <param name="start">The view the player had when they died.</param>
	/// <param name="goal">The chosen place.</param>
	/// <param name="body">The body's chest now.</param>
	/// <param name="sourceYaw">Toward where the hit came from; null (bled out, a mine) keeps looking at the body.</param>
	public static CamView At(float seconds, CamView start, Vector3 goal, Vector3 body, float? sourceYaw, RagdollTuning t)
	{
		var rise = Smooth(seconds / t.CamRaiseS);
		// seen from the goal and not from the way there: straight above the body the direction would spin
		var (bodyYaw, bodyPitch) = Angles(body - goal);
		if (new Vector2(body.X - goal.X, body.Z - goal.Z).Length() < 0.2f)
			bodyYaw = start.Yaw;
		var yaw = Mathf.LerpAngle(start.Yaw, bodyYaw, rise);
		var pitch = Mathf.Lerp(start.Pitch, bodyPitch, rise);
		if (sourceYaw is { } source)
		{
			var turn = Smooth((seconds - t.CamRaiseS) / t.CamTurnS);
			yaw = Mathf.LerpAngle(yaw, source, turn);
			pitch = Mathf.Lerp(pitch, Mathf.DegToRad(t.CamEndPitchDeg), turn);
		}
		return new CamView(start.At.Lerp(goal, rise), yaw, pitch);
	}

	private static float Smooth(float x)
	{
		x = Math.Clamp(x, 0f, 1f);
		return x * x * (3f - 2f * x);
	}
}
