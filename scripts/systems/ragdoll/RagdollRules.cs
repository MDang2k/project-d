using System;
using System.Collections.Generic;
using Godot;

namespace ProjectD;

/// <summary>Numbers of the ragdolls and the bodies on the map (death and ragdoll spec s1, s3). Edited in data/animation/ragdoll.tres.</summary>
public sealed record RagdollTuning
{
	public static readonly RagdollTuning Default = new();

	/// <summary>Impulse of a killing bullet per m/s of its speed, N s.</summary>
	public float BulletFactor { get; init; } = 0.06f;
	/// <summary>The same for a bullet that hits a body still falling.</summary>
	public float BodyHitFactor { get; init; } = 0.02f;
	/// <summary>Impulse of a killing melee blow, N s.</summary>
	public float MeleeImpulse { get; init; } = 35f;
	/// <summary>Fastest a hit may throw the struck part, m/s; the rest of the impulse goes into the chest.</summary>
	public float MaxKick { get; init; } = 5f;

	/// <summary>How hard the knees give way at death, m/s at the knee.</summary>
	public float KneeBuckle { get; init; } = 3.5f;

	/// <summary>How fast the chest tips when no blow pushed the body (it bled out), m/s.</summary>
	public float Topple { get; init; } = 3f;

	public float SettleSpeed { get; init; } = 0.1f;
	public float SettleS { get; init; } = 0.5f;
	public float TimeoutS { get; init; } = 4f;

	/// <summary>A body at rest with its chest or neck higher than this over the ground is propped up and gets a nudge, metres.</summary>
	public float ProppedM { get; init; } = 0.5f;
	/// <summary>How many nudges before it may stay as it is (it leans on something).</summary>
	public int MaxNudges { get; init; } = 2;

	public int MaxBodies { get; init; } = 30;
	public int MaxActive { get; init; } = 6;
	public float FadeS { get; init; } = 0.5f;

	/// <summary>Where the player's death camera goes: this far behind the body and above the ground, metres.</summary>
	public float CamBackM { get; init; } = 3f;
	public float CamUpM { get; init; } = 2f;
	/// <summary>Seconds to get there, then to turn toward where the hit came from, and the length of it all before the fade.</summary>
	public float CamRaiseS { get; init; } = 0.8f;
	public float CamTurnS { get; init; } = 2f;
	public float CamTotalS { get; init; } = 3f;
	public float CamFadeS { get; init; } = 0.6f;
	/// <summary>How far down it still looks after the turn, degrees.</summary>
	public float CamEndPitchDeg { get; init; } = -12f;

	public float HipsKg { get; init; } = 14f;
	public float SpineKg { get; init; } = 10f;
	public float ChestKg { get; init; } = 22f;
	public float HeadKg { get; init; } = 6f;
	public float ArmKg { get; init; } = 2.5f;
	public float ForearmKg { get; init; } = 2f;
	public float ThighKg { get; init; } = 8f;
	public float ShinKg { get; init; } = 5f;

	public float SpineSwingDeg { get; init; } = 22f;
	public float NeckSwingDeg { get; init; } = 40f;
	public float ShoulderSwingDeg { get; init; } = 80f;
	public float HipSwingDeg { get; init; } = 60f;
	public float ElbowDeg { get; init; } = 140f;
	public float KneeDeg { get; init; } = 135f;

	public float AngularDamp { get; init; } = 2.5f;
	public float Friction { get; init; } = 0.6f;
}

/// <summary>The blow a character is taking right now: what killed it, when it dies of it.</summary>
/// <param name="Velocity">Bullet velocity in m/s; for a melee blow only the direction counts.</param>
/// <param name="At">Where it landed, world space.</param>
public readonly record struct HitForce(BodyPart Part, Vector3 Velocity, Vector3 At, bool Melee = false);

/// <summary>The push a killing hit gives the body.</summary>
public static class DeathImpulse
{
	public static Vector3 Of(HitForce hit, RagdollTuning t)
		=> hit.Melee ? hit.Velocity.Normalized() * t.MeleeImpulse : hit.Velocity * t.BulletFactor;

	/// <summary>Shares an impulse between the struck part, up to the fastest kick it may get, and the chest.</summary>
	public static (Vector3 Part, Vector3 Chest) Split(Vector3 impulse, float partKg, float maxKick)
	{
		var part = impulse.LimitLength(partKg * maxKick);
		return (part, impulse - part);
	}
}

/// <summary>Tells when a falling body has come to rest: slow for long enough, or out of time.</summary>
public sealed class SettleDetector
{
	private readonly RagdollTuning _t;
	private float _slowS;

	public SettleDetector(RagdollTuning tuning) => _t = tuning;

	public float ElapsedS { get; private set; }

	/// <param name="fastest">Speed of the fastest part, m/s.</param>
	public bool Update(float delta, float fastest)
	{
		ElapsedS += delta;
		_slowS = fastest < _t.SettleSpeed ? _slowS + delta : 0f;
		return _slowS >= _t.SettleS || ElapsedS >= _t.TimeoutS;
	}
}

/// <summary>Whether a body that came to rest is propped up, half standing or sitting, and should be tipped over.</summary>
public static class ProppedBody
{
	public static bool NeedsNudge(float overGroundM, int nudged, RagdollTuning t) => overGroundM > t.ProppedM && nudged < t.MaxNudges;
}

/// <summary>Which body leaves the map when there are too many (spec s3).</summary>
public static class BodyCap
{
	public readonly record struct Entry(bool Empty, bool InSight);

	/// <summary>
	/// Index of the body to remove: the oldest looted bare and out of sight, else the oldest out of sight. Null when
	/// there is room, or every body is in sight (wait).
	/// </summary>
	public static int? Evict(IReadOnlyList<Entry> oldestFirst, int cap)
	{
		if (oldestFirst.Count <= cap)
			return null;
		int? any = null;
		for (var i = 0; i < oldestFirst.Count; i++)
		{
			if (oldestFirst[i].InSight)
				continue;
			if (oldestFirst[i].Empty)
				return i;
			any ??= i;
		}
		return any;
	}
}

public enum SlumpPose { Back, FaceDown, Side }

/// <summary>The pose a body drops into at once when too many are already falling.</summary>
public static class SlumpPoses
{
	/// <summary>Prone bodies stay on their face, crouched ones roll on their side, standing ones fall away from the shot.</summary>
	/// <param name="push">Direction of the killing push in the body's own frame (forward is -Z); zero for none.</param>
	public static SlumpPose Pick(Stance stance, Vector3 push) => stance switch
	{
		Stance.Prone => SlumpPose.FaceDown,
		Stance.Crouch => SlumpPose.Side,
		_ => push.Z < -0.01f ? SlumpPose.FaceDown : SlumpPose.Back,
	};

	/// <summary>How the whole body lies, as a turn from standing.</summary>
	public static Quaternion Lying(SlumpPose pose) => pose switch
	{
		SlumpPose.Back => new Quaternion(Vector3.Right, Mathf.Pi / 2f),
		SlumpPose.FaceDown => new Quaternion(Vector3.Right, -Mathf.Pi / 2f),
		_ => new Quaternion(Vector3.Back, Mathf.Pi / 2f),
	};

	/// <summary>Bends of single bones from rest, degrees about the standing body's axes, so it does not lie like a plank.</summary>
	public static IReadOnlyDictionary<string, Vector3> Bends(SlumpPose pose) => pose switch
	{
		SlumpPose.Back => new Dictionary<string, Vector3>
		{
			["Head"] = new(0f, 35f, 0f), ["Thigh_L"] = new(12f, 0f, -14f), ["Shin_L"] = new(-25f, 0f, 0f), ["Thigh_R"] = new(0f, 0f, 10f),
		},
		SlumpPose.FaceDown => new Dictionary<string, Vector3>
		{
			["Head"] = new(0f, 60f, 0f), ["Thigh_L"] = new(0f, 0f, -10f), ["Thigh_R"] = new(0f, 0f, 16f),
		},
		_ => new Dictionary<string, Vector3>
		{
			["Spine"] = new(-12f, 0f, 0f), ["Thigh_L"] = new(50f, 0f, 0f), ["Shin_L"] = new(-70f, 0f, 0f),
			["Thigh_R"] = new(25f, 0f, 0f), ["Shin_R"] = new(-40f, 0f, 0f),
		},
	};
}
