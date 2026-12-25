using System;
using System.Collections.Generic;
using System.Linq;
using Godot;

namespace ProjectD;

public enum RagdollJoint { None, Cone, Hinge }

/// <summary>One rigid piece of a ragdoll: the bone that drives it, what it hangs from and how far it may turn.</summary>
/// <param name="Bones">The bone, or the first of these the skeleton has (the older bodies have no neck).</param>
/// <param name="Parent">First bone name of the piece it hangs from, empty for the hips.</param>
/// <param name="Centre">Middle of a cone joint for the left side, in the standing body's frame; zero keeps the rest direction.</param>
/// <param name="Bend">Which way a hinge closes, in the standing body's frame.</param>
public sealed record RagdollPiece(string[] Bones, string Parent, BodyPart Part, float MassKg, RagdollJoint Joint,
	float SwingDeg = 0f, float TwistDeg = 0f, Vector3 Centre = default, Vector3 Bend = default)
{
	public string Name => Bones[0];
}

/// <summary>
/// The pieces of a human ragdoll on the shared rig (death and ragdoll spec s1). Hands, feet and shoulders are part of
/// the piece above them. Pure data; <see cref="RagdollBody"/> builds the physics from it.
/// </summary>
public static class RagdollPlan
{
	/// <summary>Parents always come before their children.</summary>
	public static IReadOnlyList<RagdollPiece> Pieces(RagdollTuning t)
	{
		var list = new List<RagdollPiece>
		{
			new(new[] { "Hips" }, "", BodyPart.Stomach, t.HipsKg, RagdollJoint.None),
			new(new[] { "Spine" }, "Hips", BodyPart.Stomach, t.SpineKg, RagdollJoint.Cone, t.SpineSwingDeg, 15f),
			new(new[] { "Chest" }, "Spine", BodyPart.Thorax, t.ChestKg, RagdollJoint.Cone, t.SpineSwingDeg, 20f),
			new(new[] { "Neck", "Head" }, "Chest", BodyPart.Head, t.HeadKg, RagdollJoint.Cone, t.NeckSwingDeg, 45f),
		};
		foreach (var (s, x, arm, leg) in new[] { ("L", -1f, BodyPart.LeftArm, BodyPart.LeftLeg), ("R", 1f, BodyPart.RightArm, BodyPart.RightLeg) })
		{
			list.Add(new(new[] { $"Arm_{s}" }, "Chest", arm, t.ArmKg, RagdollJoint.Cone, t.ShoulderSwingDeg, 50f, new Vector3(0.6f * x, -0.6f, -0.5f)));
			list.Add(new(new[] { $"Forearm_{s}" }, $"Arm_{s}", arm, t.ForearmKg, RagdollJoint.Hinge, t.ElbowDeg, Bend: Vector3.Forward));
			list.Add(new(new[] { $"Thigh_{s}" }, "Hips", leg, t.ThighKg, RagdollJoint.Cone, t.HipSwingDeg, 25f, new Vector3(0.12f * x, -0.8f, -0.55f)));
			list.Add(new(new[] { $"Shin_{s}" }, $"Thigh_{s}", leg, t.ShinKg, RagdollJoint.Hinge, t.KneeDeg, Bend: Vector3.Back));
		}
		return list;
	}

	/// <summary>Axis a hinge turns about so a positive angle closes it: from the limb's direction towards <paramref name="bend"/>.</summary>
	public static Vector3 HingeAxis(Vector3 limb, Vector3 bend) => limb.Cross(bend).Normalized();

	/// <summary>A right-handed frame with the given X axis (the twist axis of a cone joint).</summary>
	public static Basis FrameX(Vector3 x)
	{
		x = x.Normalized();
		var side = Math.Abs(x.Y) > 0.9f ? Vector3.Right : Vector3.Up;
		var z = x.Cross(side).Normalized();
		return new Basis(x, z.Cross(x), z);
	}

	/// <summary>A right-handed frame with the given Z axis (the axis of a hinge).</summary>
	public static Basis FrameZ(Vector3 z)
	{
		var f = FrameX(z);
		return new Basis(f.Y, f.Z, f.X);
	}

	/// <summary>Shortest turn from one direction to another.</summary>
	public static Quaternion Between(Vector3 from, Vector3 to) => new(from.Normalized(), to.Normalized());
}
