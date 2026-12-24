using Godot;
using Xunit;

namespace ProjectD.Tests;

public class AiPoseTests
{
	private static readonly AiPoseTuning T = AiPoseTuning.Default;

	private static AiPose Blend(float alert = 0f, float aim = 0f, float crouch = 0f, float move = 0f, float sprint = 0f, float blind = 0f, float prone = 0f)
		=> AiPoseSolver.Blend(T, new AiPoseWeights(alert, aim, crouch, move, sprint, blind, prone));

	[Fact]
	public void EachSituationTakesItsOwnPose()
	{
		Assert.Equal(T.Patrol, Blend());
		Assert.Equal(T.Ready, Blend(alert: 1f));
		Assert.Equal(T.Aim, Blend(alert: 1f, aim: 1f));
		Assert.Equal(T.Sprint, Blend(alert: 1f, move: 1f, sprint: 1f));
		Assert.Equal(T.Blind, Blend(alert: 1f, aim: 1f, crouch: 1f, blind: 1f));
		Assert.Equal(T.Prone, Blend(alert: 1f, aim: 1f, prone: 1f));
		Assert.Equal(T.Crawl, Blend(alert: 1f, move: 1f, prone: 1f));
	}

	[Fact]
	public void AimingKeepsTheGunUpAtASprint() => Assert.Equal(T.Aim, Blend(alert: 1f, aim: 1f, move: 1f, sprint: 1f));

	[Fact]
	public void MovingCrouchedBendsFurtherThanStandingStillCrouched()
	{
		var still = Blend(alert: 1f, aim: 1f, crouch: 1f).Lean;
		Assert.True(still > T.Aim.Lean);
		Assert.True(Blend(alert: 1f, aim: 1f, crouch: 1f, move: 1f).Lean > still);
	}

	[Fact]
	public void HeelComesUpOnlyWhenCrouched()
	{
		Assert.Equal(0f, AiPoseSolver.Feet(T, 0f).HeelRightDeg);
		Assert.Equal(T.CrouchFeet, AiPoseSolver.Feet(T, 1f));
	}

	[Fact]
	public void SprintWeightIsZeroAtAWalkAndFullAtASprint()
	{
		Assert.Equal(0f, AiPoseSolver.SprintWeight(2.8f, 2.8f, 5.2f));
		Assert.Equal(1f, AiPoseSolver.SprintWeight(5.2f, 2.8f, 5.2f));
	}

	[Fact]
	public void LeanTiltMovesTheHeadTheWholeShift()
	{
		var tilt = AiPoseSolver.LeanTiltDeg(0.27f, 0.7f);
		Assert.Equal(0.27f, 0.7f * Mathf.Sin(Mathf.DegToRad(tilt)), 3);
		Assert.Equal(-tilt, AiPoseSolver.LeanTiltDeg(-0.27f, 0.7f), 3);
	}

	[Theory]
	[InlineData(0.4f, 0f)] // in reach: the hand stays on its grip
	[InlineData(0.7f, 0.2f)] // out of reach: slides back until the arm is just long enough
	[InlineData(2f, 0.25f)] // hopeless: stops at the limit
	public void HandSlidesBackOnlyAsFarAsNeeded(float distance, float expected)
		=> Assert.Equal(expected, AiPoseSolver.ReachSlide(Vector3.Zero, new Vector3(0f, 0f, -distance), Vector3.Back, 0.5f, 0.25f), 3);

	[Fact]
	public void SpreadAndSplayOpenTheLegsAndDefaultToNone()
	{
		var (l, r) = GaitModel.Legs(T.Gait, GaitStance.Prone, 0f, Vector2.Zero, 0f);
		Assert.True(l.ThighRollDeg < 0f && r.ThighRollDeg > 0f);
		var (pl, pr) = GaitModel.Legs(GaitTuning.Default, GaitStance.Prone, 0f, Vector2.Zero, 0f);
		Assert.Equal(0f, pl.ThighRollDeg);
		Assert.Equal(0f, pr.ThighRollDeg);
	}
}
