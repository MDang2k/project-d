using System.Collections.Generic;
using Godot;

namespace ProjectD;

/// <summary>
/// Hitbox for one body region (CLAUDE.md: separate shape per region, shared by player and AI).
/// Bullets raycast against areas; <see cref="ProjectileManager"/> forwards hits here.
/// </summary>
public partial class HitboxArea : Area3D
{
	public BodyPart Part { get; set; }
	public HealthComponent? Health { get; set; }

	public override void _Ready()
	{
		AddToGroup("hitboxes");
	}

	/// <param name="velocity">Bullet velocity at the hit, m/s; it pushes the body when the hit kills.</param>
	public HitResult? ReceiveBullet(AmmoType ammo, Vector3 velocity, Vector3 at)
	{
		if (Health is not { } health)
			return null;
		health.Incoming = new HitForce(Part, velocity, at);
		var result = health.ReceiveHit(Part, ammo);
		health.Incoming = null;
		return result;
	}
}

/// <summary>
/// Builds the humanoid hitbox set: on the bones of an animated body, or as a fixed standing set for a body without a
/// skeleton (the player, the capsule AI and the dummy target).
/// </summary>
public static class HitboxRig
{
	private const float HeadHeight = 1.65f;

	public static void Build(Node3D parent, HealthComponent health)
	{
		Add(parent, health, BodyPart.Head, new SphereShape3D { Radius = 0.12f }, new Vector3(0f, HeadHeight, 0f));
		Add(parent, health, BodyPart.Thorax, new BoxShape3D { Size = new Vector3(0.38f, 0.36f, 0.22f) },
			new Vector3(0f, 1.30f, 0f));
		Add(parent, health, BodyPart.Stomach, new BoxShape3D { Size = new Vector3(0.34f, 0.26f, 0.2f) },
			new Vector3(0f, 1.02f, 0f));
		Add(parent, health, BodyPart.LeftArm, new CapsuleShape3D { Radius = 0.055f, Height = 0.62f },
			new Vector3(-0.27f, 1.28f, 0f));
		Add(parent, health, BodyPart.RightArm, new CapsuleShape3D { Radius = 0.055f, Height = 0.62f },
			new Vector3(0.27f, 1.28f, 0f));
		Add(parent, health, BodyPart.LeftLeg, new CapsuleShape3D { Radius = 0.085f, Height = 0.88f },
			new Vector3(-0.1f, 0.44f, 0f));
		Add(parent, health, BodyPart.RightLeg, new CapsuleShape3D { Radius = 0.085f, Height = 0.88f },
			new Vector3(0.1f, 0.44f, 0f));
	}

	/// <summary>A hitbox on a skeleton: raised above one joint, or stretched between two when there is a lower one.</summary>
	private readonly record struct Piece(HitboxArea Area, int Joint, int LowerJoint, float Raise, Basis RestInverse);

	/// <summary>
	/// Hitboxes that follow the bones, so a shot lands where the body is seen whatever its pose. Arms and legs are two
	/// pieces each, bending at the elbow and knee.
	/// </summary>
	public static void BuildOnBones(Node3D parent, HealthComponent health, Skeleton3D skeleton)
	{
		var pieces = new List<Piece>();

		void Put(BodyPart part, Shape3D shape, string joint, string lowerJoint = "", float raise = 0f, string suffix = "")
		{
			var area = new HitboxArea { Name = $"Hitbox{part}{suffix}", Part = part, Health = health };
			area.AddChild(new CollisionShape3D { Shape = shape });
			parent.AddChild(area);
			var bone = skeleton.FindBone(joint);
			pieces.Add(new Piece(area, bone, lowerJoint == "" ? -1 : skeleton.FindBone(lowerJoint), raise,
				skeleton.GetBoneGlobalRest(bone).Basis.Orthonormalized().Inverse()));
		}

		void Limb(BodyPart part, float radius, string upper, string middle, string end)
		{
			CapsuleShape3D Between(string a, string b) => new()
			{
				Radius = radius,
				Height = 2f * radius + skeleton.GetBoneGlobalRest(skeleton.FindBone(a)).Origin
					.DistanceTo(skeleton.GetBoneGlobalRest(skeleton.FindBone(b)).Origin),
			};
			Put(part, Between(upper, middle), upper, middle);
			Put(part, Between(middle, end), middle, end, suffix: "Lower");
		}

		// the looter body has no neck bone: its head joint sits inside the head instead of under it
		Put(BodyPart.Head, new SphereShape3D { Radius = 0.12f }, "Head", raise: skeleton.FindBone("Neck") < 0 ? 0.06f : 0.15f);
		Put(BodyPart.Thorax, new BoxShape3D { Size = new Vector3(0.38f, 0.36f, 0.22f) }, "Chest", raise: 0.17f);
		Put(BodyPart.Stomach, new BoxShape3D { Size = new Vector3(0.34f, 0.32f, 0.2f) }, "Chest", "Hips");
		Limb(BodyPart.LeftArm, 0.055f, "Arm_L", "Forearm_L", "Hand_L");
		Limb(BodyPart.RightArm, 0.055f, "Arm_R", "Forearm_R", "Hand_R");
		Limb(BodyPart.LeftLeg, 0.085f, "Thigh_L", "Shin_L", "Foot_L");
		Limb(BodyPart.RightLeg, 0.085f, "Thigh_R", "Shin_R", "Foot_R");

		// the arm and foot IK are only in the bone poses while this signal runs
		skeleton.SkeletonUpdated += () => Follow(parent, skeleton, pieces);
	}

	private static void Follow(Node3D parent, Skeleton3D skeleton, List<Piece> pieces)
	{
		var toParent = parent.GlobalTransform.AffineInverse() * skeleton.GlobalTransform;
		foreach (var piece in pieces)
		{
			var joint = skeleton.GetBoneGlobalPose(piece.Joint);
			var turn = joint.Basis.Orthonormalized() * piece.RestInverse; // from the standing body to this pose
			var middle = joint.Origin + turn.Y * piece.Raise;
			if (piece.LowerJoint >= 0)
			{
				var lower = skeleton.GetBoneGlobalPose(piece.LowerJoint).Origin;
				middle = (joint.Origin + lower) * 0.5f;
				turn = new Basis(new Quaternion(turn.Y, (joint.Origin - lower).Normalized())) * turn;
			}
			piece.Area.Transform = toParent * new Transform3D(turn, middle);
		}
	}

	/// <summary>World point in the middle of the hitboxes of one or two body parts.</summary>
	public static Vector3 Middle(HitboxArea[] hitboxes, BodyPart part, BodyPart other)
	{
		var sum = Vector3.Zero;
		var count = 0;
		foreach (var area in hitboxes)
		{
			if (area.Part != part && area.Part != other)
				continue;
			sum += area.GlobalPosition;
			count++;
		}
		return sum / Mathf.Max(1, count);
	}

	/// <summary>
	/// Lowers the hitboxes toward the ground for crouched or prone bodies. Only positions move (Jolt does
	/// not support non-uniform scale on spheres and capsules), so the shapes keep their size.
	/// </summary>
	public static void SetHeightScale(Node3D parent, float scale)
	{
		foreach (var child in parent.GetChildren())
		{
			if (child is not HitboxArea area)
				continue;
			var baseY = area.GetMeta("base_y").AsSingle();
			area.Position = new Vector3(area.Position.X, baseY * scale, area.Position.Z);
		}
	}

	/// <summary>Leans the hitboxes round cover: the head moves the whole way, the legs hardly, as the body does.</summary>
	public static void SetLean(Node3D parent, float headShift)
	{
		foreach (var child in parent.GetChildren())
		{
			if (child is HitboxArea area)
				area.Position = area.Position with { X = area.GetMeta("base_x").AsSingle() + headShift * area.GetMeta("base_y").AsSingle() / HeadHeight };
		}
	}

	private static void Add(Node3D parent, HealthComponent health, BodyPart part, Shape3D shape, Vector3 position)
	{
		var area = new HitboxArea { Name = $"Hitbox{part}", Part = part, Health = health, Position = position };
		area.SetMeta("base_x", position.X);
		area.SetMeta("base_y", position.Y);
		area.AddChild(new CollisionShape3D { Shape = shape });
		parent.AddChild(area);
	}
}
