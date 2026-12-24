using System;
using Godot;

namespace ProjectD;

/// <summary>
/// How an AI body holds itself in one situation (matched to the designer's pose references). Vectors are in metres
/// in the facing frame: x right, y up, -z toward the aim. Angles are degrees.
/// </summary>
public sealed record AiPose(
	/// <summary>The firing-hand grip of the gun, measured from the right shoulder joint.</summary>
	Vector3 Grip,
	/// <summary>The gun turned away from the aim: positive pitch lifts the muzzle, positive yaw swings it left.</summary>
	float GunPitch = 0f, float GunYaw = 0f, float GunRoll = 0f,
	/// <summary>How much of the aim's pitch the gun follows (a carried gun ignores it).</summary>
	float AimFollow = 1f,
	/// <summary>Torso bent forward (negative arches it back), and turned right so the left shoulder leads.</summary>
	float Lean = 0f, float Blade = 0f,
	float HeadPitch = 0f, float HeadRoll = 0f,
	float HipsBack = 0f, float HipsDrop = 0f,
	/// <summary>Where the elbows point, from each shoulder joint.</summary>
	Vector3 ElbowR = default, Vector3 ElbowL = default,
	/// <summary>1 takes the support hand off the gun and puts it on the ground ahead (crawling).</summary>
	float FreeLeft = 0f)
{
	public static AiPose Lerp(AiPose a, AiPose b, float t)
	{
		if (t <= 0f)
			return a;
		if (t >= 1f)
			return b;
		float F(float x, float y) => Mathf.Lerp(x, y, t);
		return new AiPose(a.Grip.Lerp(b.Grip, t), F(a.GunPitch, b.GunPitch), F(a.GunYaw, b.GunYaw), F(a.GunRoll, b.GunRoll),
			F(a.AimFollow, b.AimFollow), F(a.Lean, b.Lean), F(a.Blade, b.Blade), F(a.HeadPitch, b.HeadPitch), F(a.HeadRoll, b.HeadRoll),
			F(a.HipsBack, b.HipsBack), F(a.HipsDrop, b.HipsDrop), a.ElbowR.Lerp(b.ElbowR, t), a.ElbowL.Lerp(b.ElbowL, t),
			F(a.FreeLeft, b.FreeLeft));
	}
}

/// <summary>Where the feet stand while not walking: offsets of each ankle from its rest spot, and how far the heel is up.</summary>
public sealed record AiFeet(Vector3 Left, Vector3 Right, float HeelRightDeg = 0f);

/// <summary>What the AI is doing, each 0 to 1 and already smoothed.</summary>
public readonly record struct AiPoseWeights(float Alert, float Aim, float Crouch, float Move, float Sprint, float Blind, float Prone);

/// <summary>The pose table (numbers from the pose references, tune).</summary>
public sealed record AiPoseTuning
{
	private static readonly Vector3 ElbowDownR = new(0.25f, -0.6f, 0.05f), ElbowDownL = new(-0.2f, -0.6f, -0.15f);

	/// <summary>Reference 18: unaware, rifle lowered across the body.</summary>
	public AiPose Patrol { get; init; } = new(new(-0.1f, -0.3f, -0.2f), GunPitch: -35f, GunYaw: 48f, AimFollow: 0f, Blade: 5f,
		ElbowR: ElbowDownR, ElbowL: ElbowDownL);
	/// <summary>References 3, 8 and 9: alert, rifle at the chest, muzzle a little down.</summary>
	public AiPose Ready { get; init; } = new(new(-0.06f, -0.17f, -0.24f), GunPitch: -8f, Lean: 5f, Blade: 25f, HipsDrop: 0.03f,
		ElbowR: ElbowDownR, ElbowL: ElbowDownL);
	/// <summary>References 4 to 7 and 12: cheek on the gun.</summary>
	public AiPose Aim { get; init; } = new(new(-0.09f, 0.03f, -0.27f), Lean: 8f, Blade: 30f, HeadPitch: -4f, HeadRoll: -8f, HipsDrop: 0.03f,
		ElbowR: new(0.4f, -0.45f, 0.05f), ElbowL: ElbowDownL);
	/// <summary>References 10 and 11: sprinting, rifle carried across the chest.</summary>
	public AiPose Sprint { get; init; } = new(new(-0.08f, -0.22f, -0.2f), GunPitch: -22f, GunYaw: 20f, AimFollow: 0f, Lean: 22f, Blade: 15f,
		HipsBack: 0.12f, HipsDrop: 0.06f, ElbowR: ElbowDownR, ElbowL: ElbowDownL);
	/// <summary>Reference 17: the gun held over low cover, head below the edge.</summary>
	public AiPose Blind { get; init; } = new(new(-0.17f, 0.43f, -0.12f), Lean: 34f, Blade: 0f, HeadPitch: -38f, HipsBack: 0.14f, HipsDrop: 0.1f,
		ElbowR: new(0.5f, 0.1f, -0.3f), ElbowL: new(-0.5f, 0.1f, -0.3f));
	/// <summary>References 1 and 2: on the elbows, chest off the ground.</summary>
	public AiPose Prone { get; init; } = new(new(-0.1f, 0.02f, -0.3f), Lean: -18f, Blade: 8f,
		ElbowR: new(0.25f, -0.6f, -0.1f), ElbowL: new(-0.2f, -0.6f, -0.2f));
	/// <summary>Reference 14: crawling, gun in the right hand, left hand on the ground.</summary>
	public AiPose Crawl { get; init; } = new(new(0.08f, -0.05f, -0.42f), AimFollow: 0f, Lean: -14f,
		ElbowR: new(0.35f, -0.5f, -0.1f), ElbowL: new(-0.5f, -0.3f, -0.1f), FreeLeft: 1f);

	/// <summary>Extra forward bend crouched still (reference 5) and crouched moving (reference 13).</summary>
	public float CrouchLean { get; init; } = 6f;
	public float CrouchMoveLean { get; init; } = 20f;

	public AiFeet StandFeet { get; init; } = new(new(-0.11f, 0f, -0.16f), new(0.12f, 0f, 0.14f));
	public AiFeet CrouchFeet { get; init; } = new(new(-0.07f, 0f, -0.2f), new(0.1f, 0.08f, 0.1f), HeelRightDeg: 42f);

	/// <summary>Leaning round cover: how much of the sideways shift the hips take; the torso tilts for the rest.</summary>
	public float LeanHipsShare { get; init; } = 0.4f;

	/// <summary>Unlike the player, whose camera must not be covered, an AI bends down as far as it bends up.</summary>
	public AimOffsetTuning AimOffset { get; init; } = new(DownShare: 0.5f, MaxDownDeg: 35f);

	public GaitTuning Gait { get; init; } = GaitTuning.Default with { StrafeRollDeg = 12f, StrafeSpreadDeg = 16f, ProneSwingDeg = 4f, ProneSplayDeg = 13f,
		WalkReachDeg = 11f, SprintReachDeg = 16f };

	/// <summary>How fast the weights move, per second.</summary>
	public float BlendSpeed { get; init; } = 5f;
	/// <summary>How far the support hand may slide back along the gun when its grip is out of reach, metres.</summary>
	public float MaxReachSlide { get; init; } = 0.32f;

	public static AiPoseTuning Default { get; } = new();

	/// <summary>Both hands on a pistol: arms out in front when aiming, the gun held low when not.</summary>
	public static AiPoseTuning Pistol { get; } = new()
	{
		Patrol = Default.Patrol with { Grip = new(-0.12f, -0.4f, -0.22f), GunPitch = -50f, GunYaw = 0f },
		Ready = Default.Ready with { Grip = new(-0.15f, -0.24f, -0.34f), GunPitch = -25f, Blade = 8f },
		Aim = Default.Aim with { Grip = new(-0.17f, 0.06f, -0.48f), Blade = 8f, HeadRoll = 0f, ElbowR = new(0.35f, -0.5f, -0.1f) },
		Sprint = Default.Sprint with { Grip = new(-0.12f, -0.3f, -0.26f), GunPitch = -35f, GunYaw = 0f, Blade = 5f },
		Prone = Default.Prone with { Grip = new(-0.17f, 0.02f, -0.46f), Blade = 0f },
	};
}

public static class AiPoseSolver
{
	/// <summary>The pose for the weights: unaware, alert and aiming first, then what overrides them.</summary>
	public static AiPose Blend(AiPoseTuning t, AiPoseWeights w)
	{
		var pose = AiPose.Lerp(AiPose.Lerp(t.Patrol, t.Ready, w.Alert), t.Aim, w.Aim);
		pose = pose with { Lean = pose.Lean + w.Crouch * Mathf.Lerp(t.CrouchLean, t.CrouchMoveLean, w.Move) };
		pose = AiPose.Lerp(pose, t.Sprint, w.Sprint * (1f - w.Aim) * (1f - w.Crouch)); // a firing gun stays up
		pose = AiPose.Lerp(pose, t.Blind, w.Blind);
		return AiPose.Lerp(pose, AiPose.Lerp(t.Prone, t.Crawl, w.Move * (1f - w.Aim)), w.Prone);
	}

	public static AiFeet Feet(AiPoseTuning t, float crouch) => new(t.StandFeet.Left.Lerp(t.CrouchFeet.Left, crouch),
		t.StandFeet.Right.Lerp(t.CrouchFeet.Right, crouch), Mathf.Lerp(t.StandFeet.HeelRightDeg, t.CrouchFeet.HeelRightDeg, crouch));

	/// <summary>0 at a walk, 1 at a sprint.</summary>
	public static float SprintWeight(float speed, float walk, float sprint)
		=> Mathf.SmoothStep(0f, 1f, Math.Clamp((speed - walk * 1.15f) / Math.Max(0.01f, sprint * 0.9f - walk * 1.15f), 0f, 1f));

	/// <summary>Torso tilt in degrees that carries the head the part of a sideways lean the hips do not take.</summary>
	public static float LeanTiltDeg(float shift, float torso)
		=> Mathf.RadToDeg(MathF.Asin(Math.Clamp(shift / Math.Max(0.01f, torso), -0.7f, 0.7f)));

	/// <summary>
	/// How far a hand slides from <paramref name="target"/> along <paramref name="back"/> (unit length) to come within
	/// <paramref name="reach"/> of its shoulder; past <paramref name="max"/> it stops (animation spec s2.2).
	/// </summary>
	public static float ReachSlide(Vector3 shoulder, Vector3 target, Vector3 back, float reach, float max)
	{
		var d = target - shoulder;
		var over = d.LengthSquared() - reach * reach;
		if (over <= 0f)
			return 0f;
		var b = d.Dot(back);
		var root = b * b - over;
		var slide = root >= 0f ? -b - MathF.Sqrt(root) : -b; // never in reach: the nearest point of the line
		return Math.Clamp(slide, 0f, max);
	}
}
