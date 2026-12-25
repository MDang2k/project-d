using System.Linq;
using Godot;
using Xunit;

namespace ProjectD.Tests;

/// <summary>Death and ragdoll spec s1 and s3: the push of the killing hit, settling, the body cap and the joint plan.</summary>
public class RagdollTests
{
	private static readonly RagdollTuning T = RagdollTuning.Default;

	[Fact]
	public void ABulletPushesAlongItsFlight()
	{
		var push = DeathImpulse.Of(new HitForce(BodyPart.Thorax, new Vector3(0f, 0f, -800f), Vector3.Zero), T);
		Assert.Equal(-800f * T.BulletFactor, push.Z, 3);
		Assert.Equal(0f, push.X);
	}

	[Fact]
	public void AMeleeBlowPushesTheSameWhateverItsVector()
	{
		var push = DeathImpulse.Of(new HitForce(BodyPart.Thorax, new Vector3(3f, 0f, 0f), Vector3.Zero, Melee: true), T);
		Assert.Equal(T.MeleeImpulse, push.X, 3);
	}

	[Fact]
	public void ALightPartIsNotThrownFasterThanTheKickLimitAndNothingIsLost()
	{
		var impulse = new Vector3(48f, 0f, 0f);
		var (part, chest) = DeathImpulse.Split(impulse, 2f, 5f);
		Assert.Equal(10f, part.X, 3);
		Assert.Equal(38f, chest.X, 3);
		var (all, none) = DeathImpulse.Split(impulse, 22f, 5f);
		Assert.Equal(impulse, all);
		Assert.Equal(Vector3.Zero, none);
	}

	[Fact]
	public void ABodySettlesOnlyAfterStayingSlow()
	{
		var s = new SettleDetector(T);
		Assert.False(s.Update(0.4f, 0.05f));
		Assert.False(s.Update(0.1f, 2f)); // moved again: starts over
		Assert.False(s.Update(0.4f, 0.05f));
		Assert.True(s.Update(0.2f, 0.05f));
	}

	[Fact]
	public void ABodyThatNeverStopsIsFrozenAtTheTimeout()
	{
		var s = new SettleDetector(T);
		Assert.False(s.Update(T.TimeoutS - 0.1f, 3f));
		Assert.True(s.Update(0.2f, 3f));
	}

	[Fact]
	public void AProppedBodyIsNudgedAFewTimesThenLeftAlone()
	{
		Assert.False(ProppedBody.NeedsNudge(0.3f, 0, T)); // lying
		Assert.True(ProppedBody.NeedsNudge(0.9f, 0, T));
		Assert.False(ProppedBody.NeedsNudge(0.9f, T.MaxNudges, T));
	}

	[Fact]
	public void NothingIsRemovedWhileThereIsRoom()
		=> Assert.Null(BodyCap.Evict(new BodyCap.Entry[] { new(true, false), new(true, false) }, 2));

	[Fact]
	public void TheOldestEmptyBodyOutOfSightGoesFirst()
		=> Assert.Equal(2, BodyCap.Evict(new BodyCap.Entry[] { new(false, false), new(true, true), new(true, false), new(true, false) }, 3));

	[Fact]
	public void WithNoEmptyBodyTheOldestOutOfSightGoes()
		=> Assert.Equal(1, BodyCap.Evict(new BodyCap.Entry[] { new(false, true), new(false, false), new(false, false) }, 2));

	[Fact]
	public void WithEveryBodyInSightItWaits()
		=> Assert.Null(BodyCap.Evict(new BodyCap.Entry[] { new(true, true), new(false, true) }, 1));

	[Fact]
	public void EveryPieceHangsFromAnEarlierOneAndAllWeighAPerson()
	{
		var pieces = RagdollPlan.Pieces(T);
		for (var i = 1; i < pieces.Count; i++)
			Assert.Contains(pieces.Take(i), p => p.Name == pieces[i].Parent);
		Assert.Equal("", pieces[0].Parent);
		Assert.InRange(pieces.Sum(p => p.MassKg), 70f, 100f);
	}

	[Fact]
	public void AKneeClosesBackwardsAndAnElbowForwards()
	{
		var shin = new Quaternion(RagdollPlan.HingeAxis(Vector3.Down, Vector3.Back), 1f) * Vector3.Down;
		Assert.True(shin.Z > 0.5f); // forward is -Z
		foreach (var arm in new[] { Vector3.Down, Vector3.Left, Vector3.Right }) // arms down, or a T-pose rest
			Assert.True((new Quaternion(RagdollPlan.HingeAxis(arm, Vector3.Forward), 1f) * arm).Z < -0.5f);
	}

	[Fact]
	public void JointFramesAreRightHandedWithTheAskedAxis()
	{
		foreach (var axis in new[] { Vector3.Up, Vector3.Down, Vector3.Right, new Vector3(0.6f, -0.6f, -0.5f).Normalized() })
		{
			var x = RagdollPlan.FrameX(axis);
			var z = RagdollPlan.FrameZ(axis);
			Assert.True(x.X.IsEqualApprox(axis) && z.Z.IsEqualApprox(axis));
			Assert.Equal(1f, x.Determinant(), 3);
			Assert.Equal(1f, z.Determinant(), 3);
		}
	}

	[Fact]
	public void ASlumpedBodyFallsAwayFromTheShot()
	{
		Assert.Equal(SlumpPose.Back, SlumpPoses.Pick(Stance.Stand, new Vector3(0f, 0f, 30f))); // shot from the front
		Assert.Equal(SlumpPose.FaceDown, SlumpPoses.Pick(Stance.Stand, new Vector3(0f, 0f, -30f)));
		Assert.Equal(SlumpPose.FaceDown, SlumpPoses.Pick(Stance.Prone, new Vector3(0f, 0f, 30f)));
		Assert.Equal(SlumpPose.Side, SlumpPoses.Pick(Stance.Crouch, Vector3.Zero));
		Assert.True((SlumpPoses.Lying(SlumpPose.Back) * Vector3.Forward).IsEqualApprox(Vector3.Up)); // face to the sky
		Assert.True((SlumpPoses.Lying(SlumpPose.FaceDown) * Vector3.Forward).IsEqualApprox(Vector3.Down));
	}
}
