using System;
using System.Collections.Generic;
using System.Linq;
using Godot;
using Xunit;

namespace ProjectD.Tests;

public class SpringTests
{
	private static float Settle(float stiffness, float ratio, out float peak)
	{
		var s = new SpringDamper();
		s.Impulse(10f);
		peak = 0f;
		var t = 0f;
		var settled = -1f;
		for (; t < 5f; t += 0.005f)
		{
			s.Update(0.005f, stiffness, ratio);
			peak = Math.Max(peak, Math.Abs(s.Value));
			if (settled < 0f && t > 0.05f && Math.Abs(s.Value) < 0.001f && Math.Abs(s.Velocity) < 0.01f)
				settled = t;
		}
		return settled;
	}

	[Fact]
	public void CriticallyDampedNeverOvershoots()
	{
		var s = new SpringDamper();
		s.Impulse(10f);
		var crossed = false;
		for (var i = 0; i < 2000; i++)
		{
			s.Update(0.005f, 200f, 1f);
			if (s.Value < -0.0001f)
				crossed = true;
		}
		Assert.False(crossed);
		Assert.True(Math.Abs(s.Value) < 0.001f);
	}

	[Fact]
	public void UnderDampedBouncesPastZero()
	{
		var s = new SpringDamper();
		s.Impulse(10f);
		var crossed = false;
		for (var i = 0; i < 400; i++)
		{
			s.Update(0.005f, 200f, 0.3f);
			if (s.Value < -0.001f)
				crossed = true;
		}
		Assert.True(crossed);
	}

	[Fact]
	public void StifferSpringsSettleFasterAndKickLess()
	{
		var soft = Settle(60f, 1f, out var softPeak);
		var stiff = Settle(400f, 1f, out var stiffPeak);
		Assert.True(stiff < soft);
		Assert.True(stiffPeak < softPeak);
	}

	[Fact]
	public void ImpulsesAccumulateAtHighFireRates()
	{
		var one = new SpringDamper();
		one.Impulse(5f);
		for (var i = 0; i < 6; i++)
			one.Update(0.01f, 200f, 1f);
		var burst = new SpringDamper();
		for (var shot = 0; shot < 5; shot++)
		{
			burst.Impulse(5f);
			for (var i = 0; i < 6; i++)
				burst.Update(0.01f, 200f, 1f);
		}
		Assert.True(burst.Value > one.Value * 2f);
	}

	[Fact]
	public void SameInputsGiveTheSameResult()
	{
		float Run()
		{
			var s = new Spring3();
			s.Impulse(new Vector3(3f, -2f, 1f));
			for (var i = 0; i < 100; i++)
				s.Update(0.016f, 150f, 0.6f);
			return s.Value.X + s.Value.Y * 10f + s.Value.Z * 100f;
		}
		Assert.Equal(Run(), Run());
	}
}

public class ViewBobTests
{
	private static readonly ViewBobTuning T = ViewBobTuning.Default;

	[Fact]
	public void NoBobStandingStillAndSprintBobsMoreThanWalk()
	{
		Assert.Equal((0f, 0f, 0f), ViewBob.Offset(T, BobMove.Idle, 1f));
		var walk = Enumerable.Range(0, 100).Max(i => Math.Abs(ViewBob.Offset(T, BobMove.Walk, i * 0.0628f).Vertical));
		var sprint = Enumerable.Range(0, 100).Max(i => Math.Abs(ViewBob.Offset(T, BobMove.Sprint, i * 0.0628f).Vertical));
		var crouch = Enumerable.Range(0, 100).Max(i => Math.Abs(ViewBob.Offset(T, BobMove.CrouchWalk, i * 0.0628f).Vertical));
		Assert.True(sprint > walk);
		Assert.Equal(walk * 0.6f, crouch, 4);
	}

	[Fact]
	public void AdsReducesRestRemovesAndSliderScales()
	{
		Assert.Equal(1f, ViewBob.Scale(T, 0f, 0f, 1f), 3);
		Assert.Equal(0.2f, ViewBob.Scale(T, 1f, 0f, 1f), 3);
		Assert.Equal(0f, ViewBob.Scale(T, 0f, 1f, 1f), 3);
		Assert.Equal(0f, ViewBob.Scale(T, 0f, 0f, 0f), 3);
		Assert.Equal(1.5f, ViewBob.Scale(T, 0f, 0f, 9f), 3);
	}

	[Fact]
	public void MovementKindFromState()
	{
		Assert.Equal(BobMove.Idle, ViewBob.MoveOf(true, 0.1f, false, Stance.Stand));
		Assert.Equal(BobMove.Idle, ViewBob.MoveOf(false, 5f, false, Stance.Stand));
		Assert.Equal(BobMove.Sprint, ViewBob.MoveOf(true, 5f, true, Stance.Stand));
		Assert.Equal(BobMove.CrouchWalk, ViewBob.MoveOf(true, 2f, false, Stance.Crouch));
		Assert.Equal(BobMove.Crawl, ViewBob.MoveOf(true, 1f, false, Stance.Prone));
	}

	[Fact]
	public void LandingImpulseIsDownwardAndCapped()
	{
		Assert.True(ViewBob.LandingImpulse(T, 4f) < 0f);
		Assert.Equal(ViewBob.LandingImpulse(T, 50f), ViewBob.LandingImpulse(T, 100f), 4);
	}
}

public class InertiaSwayTests
{
	private static float PeakLag(float weight, float ergo, float arms)
	{
		var s = new InertiaSway();
		s.Update(0.016f, new Vector2(5f, 0f), weight, ergo, arms);
		return Math.Abs(s.Offset.X);
	}

	[Fact]
	public void HeavierClumsierAndTiredLagMore()
	{
		Assert.True(PeakLag(8f, 50f, 1f) > PeakLag(3f, 50f, 1f));
		Assert.True(PeakLag(4f, 20f, 1f) > PeakLag(4f, 80f, 1f));
		Assert.True(PeakLag(4f, 50f, 0.2f) > PeakLag(4f, 50f, 1f));
	}

	[Fact]
	public void LagsAgainstTheTurnThenReturnsToZero()
	{
		var s = new InertiaSway();
		s.Update(0.016f, new Vector2(5f, 0f), 4f, 50f, 1f);
		Assert.True(s.Offset.X < 0f);
		for (var i = 0; i < 300; i++)
			s.Update(0.016f, Vector2.Zero, 4f, 50f, 1f);
		Assert.True(Math.Abs(s.Offset.X) < 0.01f);
	}

	[Fact]
	public void LagIsCapped()
	{
		var s = new InertiaSway();
		s.Update(0.016f, new Vector2(500f, 500f), 10f, 0f, 0f);
		Assert.True(Math.Abs(s.Offset.X) <= s.MaxDeg + 0.01f);
	}
}

public class AdsSolveTests
{
	[Fact]
	public void SocketLandsOnTheViewAxisAtEyeRelief()
	{
		var socket = new Transform3D(Basis.Identity, new Vector3(0.01f, 0.13f, 0.05f));
		var weapon = AdsSolve.WeaponTransform(socket, 0.3f);
		var onScreen = weapon * socket.Origin;
		Assert.True(onScreen.IsEqualApprox(new Vector3(0f, 0f, -0.3f)));
		Assert.True(AdsSolve.WeaponOffset(socket.Origin, 0.3f).IsEqualApprox(weapon.Origin));
	}

	[Fact]
	public void RotatedSocketAxisIsAlignedWithTheView()
	{
		var socket = new Transform3D(Basis.FromEuler(new Vector3(Mathf.DegToRad(5f), 0f, 0f)), new Vector3(0f, 0.1f, 0f));
		var weapon = AdsSolve.WeaponTransform(socket, 0.2f);
		var forward = (weapon.Basis * socket.Basis * Vector3.Forward).Normalized();
		Assert.True(forward.IsEqualApprox(Vector3.Forward));
		Assert.True((weapon * socket.Origin).IsEqualApprox(new Vector3(0f, 0f, -0.2f)));
	}

	[Fact]
	public void AnyOpticHeightGivesTheSameSightPoint()
	{
		foreach (var h in new[] { 0.09f, 0.12f, 0.18f })
		{
			var socket = new Transform3D(Basis.Identity, new Vector3(0f, h, -0.02f));
			Assert.True((AdsSolve.WeaponTransform(socket, 0.25f) * socket.Origin).IsEqualApprox(new Vector3(0f, 0f, -0.25f)));
		}
	}
}

public class SupportGripTests
{
	private static readonly GripCandidate Default = new(99, new Vector3(0f, 0f, -0.3f), "wrap");

	[Fact]
	public void ForegripBeatsHandguardBeatsReceiverBeatsDefault()
	{
		var fore = new GripCandidate(SupportGripResolver.PriorityOf("underbarrel"), new Vector3(0f, -0.05f, -0.4f), "vertical");
		var hand = new GripCandidate(SupportGripResolver.PriorityOf("handguard"), new Vector3(0f, 0f, -0.35f), "wrap");
		var recv = new GripCandidate(SupportGripResolver.PriorityOf("mount"), new Vector3(0f, -0.04f, -0.15f), "magwell");
		Assert.Equal("vertical", SupportGripResolver.Resolve(new[] { recv, hand, fore }, Default).Pose);
		Assert.Equal("wrap", SupportGripResolver.Resolve(new[] { recv, hand }, Default).Pose);
		Assert.Equal("magwell", SupportGripResolver.Resolve(new[] { recv }, Default).Pose);
		Assert.Equal(Default, SupportGripResolver.Resolve(Array.Empty<GripCandidate>(), Default));
	}
}

public class ReadyPoseTests
{
	private static readonly ReadyPoseTuning T = ReadyPoseTuning.Default;

	[Fact]
	public void OverheadObstructionGivesLowReadyOtherwiseHigh()
	{
		Assert.Equal(ReadyPose.High, ReadyPoseModel.Choose(0f, false, T));
		Assert.Equal(ReadyPose.High, ReadyPoseModel.Choose(-0.3f, false, T));
		Assert.Equal(ReadyPose.Low, ReadyPoseModel.Choose(0.3f, false, T));
		Assert.Equal(ReadyPose.Low, ReadyPoseModel.Choose(0f, true, T));
	}

	[Fact]
	public void PoseBlendsInOnlyPastTheStartFraction()
	{
		Assert.Equal(0f, ReadyPoseModel.Amount(0.3f, T), 3);
		Assert.Equal(0f, ReadyPoseModel.Amount(0.5f, T), 3);
		Assert.Equal(0.5f, ReadyPoseModel.Amount(0.75f, T), 3);
		Assert.Equal(1f, ReadyPoseModel.Amount(1f, T), 3);
		Assert.Equal(60f, ReadyPoseModel.PitchDeg(ReadyPose.High, 1f, T), 3);
		Assert.Equal(-50f, ReadyPoseModel.PitchDeg(ReadyPose.Low, 1f, T), 3);
		Assert.Equal(0f, ReadyPoseModel.PitchDeg(ReadyPose.None, 1f, T), 3);
	}
}

public class ReloadSequenceTests
{
	private static readonly AmmoType Ball = new("ball", 50f, 3, 700f);

	private static Magazine Mag(int rounds)
	{
		var m = new Magazine(30);
		for (var i = 0; i < rounds; i++)
			m.Push(Ball);
		return m;
	}

	private static WeaponController Make(int? inMag, bool chambered)
	{
		var state = new WeaponState(new FireControl(new[] { FireMode.Semi }, 600f));
		if (inMag is { } n)
			state.InsertMagazine(Mag(n));
		if (chambered)
			state.SetChamber(Ball);
		return new WeaponController(state, ActionTuning.Default);
	}

	private static void Run(WeaponController c, float seconds)
	{
		for (var t = 0f; t < seconds; t += 0.01f)
			c.Update(0.01f);
	}

	[Theory]
	[InlineData(true, 10, true, ReloadEntry.Full)]
	[InlineData(true, 0, false, ReloadEntry.Full)]
	[InlineData(true, 5, false, ReloadEntry.ResumeRack)]
	[InlineData(false, 0, true, ReloadEntry.ResumeInsert)]
	[InlineData(false, 0, false, ReloadEntry.ResumeEmpty)]
	public void EntryMatchesThePhysicalState(bool hasMag, int rounds, bool chambered, ReloadEntry expected)
		=> Assert.Equal(expected, ReloadSequence.EntryFor(hasMag, rounds, chambered));

	[Fact]
	public void EventsComeInOrderOncePerReload()
	{
		var seq = new ReloadSequence(ActionTuning.Default, false, ReloadEntry.Full, true);
		var events = new List<ReloadEvent>();
		for (var i = 0; i < 1000 && !seq.IsDone; i++)
			events.AddRange(seq.Advance(0.01f));
		Assert.Equal(new[]
		{
			ReloadEvent.MagDetached, ReloadEvent.MagStowed, ReloadEvent.MagFetched,
			ReloadEvent.MagInserted, ReloadEvent.BoltRacked, ReloadEvent.Finished,
		}, events);
	}

	[Fact]
	public void FastReloadSkipsTheStowAndDropsNothingTwice()
	{
		var seq = new ReloadSequence(ActionTuning.Default, true, ReloadEntry.Full, false);
		var events = new List<ReloadEvent>();
		for (var i = 0; i < 1000 && !seq.IsDone; i++)
			events.AddRange(seq.Advance(0.01f));
		Assert.DoesNotContain(ReloadEvent.MagStowed, events);
		Assert.DoesNotContain(ReloadEvent.BoltRacked, events);
		Assert.Equal(ReloadEvent.Finished, events[^1]);
	}

	[Fact]
	public void TimeMultiplierSlowsTheWholeSequence()
	{
		var normal = new ReloadSequence(ActionTuning.Default, false, ReloadEntry.Full, false);
		var slow = new ReloadSequence(ActionTuning.Default, false, ReloadEntry.Full, false, 2f);
		Assert.Equal(normal.Total * 2f, slow.Total, 3);
	}

	[Fact]
	public void InterruptAtEveryMomentThenResumeKeepsEveryRoundAndMagazine()
	{
		for (var ms = 0; ms <= 2800; ms += 40)
		{
			var c = Make(inMag: 7, chambered: true);
			c.Pouch.Add(Mag(30));
			var dropped = new List<Magazine>();
			c.MagazineDropped += dropped.Add;
			var before = c.State.RoundsAvailable + 30;
			Assert.True(c.StartReload(fast: false));
			Run(c, ms / 1000f);
			c.Interrupt();
			Assert.False(c.IsBusy);
			Assert.Equal(before, c.State.RoundsAvailable + c.PouchRounds() + dropped.Sum(m => m.Count));
			// resume (or start again if the reload had already finished)
			if (c.StartReload(fast: false))
				Run(c, 4f);
			Assert.False(c.IsBusy);
			Assert.NotNull(c.State.Magazine);
			Assert.NotNull(c.State.Chamber);
			Assert.Equal(before, c.State.RoundsAvailable + c.PouchRounds() + dropped.Sum(m => m.Count));
		}
	}

	[Fact]
	public void InterruptedAfterDetachLeavesNoMagazineAndResumesWithInsert()
	{
		var c = Make(inMag: 7, chambered: true);
		c.Pouch.Add(Mag(30));
		c.StartReload(false);
		Run(c, 1.2f); // past MagDetached and MagStowed, before MagInserted
		Assert.Null(c.State.Magazine);
		c.Interrupt();
		Assert.Null(c.State.Magazine);
		Assert.NotNull(c.State.Chamber);
		Assert.True(c.StartReload(false));
		Assert.Equal(ReloadPhase.MagFetch, c.Phase);
		Run(c, 3f);
		Assert.Equal(30, c.State.Magazine!.Count);
	}

	[Fact]
	public void MagazineInTheHandGoesBackWhenInterrupted()
	{
		var c = Make(inMag: 7, chambered: true);
		c.Pouch.Add(Mag(30));
		c.StartReload(false);
		Run(c, 1.1f); // detached, not yet stowed
		Assert.Null(c.State.Magazine);
		Assert.Equal(1, c.Pouch.Count);
		c.Interrupt();
		Assert.Equal(2, c.Pouch.Count);
	}

	[Fact]
	public void ChamberEmptyWithRoundsInTheMagazineOnlyRacks()
	{
		var c = Make(inMag: 5, chambered: false);
		Assert.True(c.StartReload(false));
		Assert.Equal(ReloadPhase.BoltRack, c.Phase);
		Run(c, 3f);
		Assert.NotNull(c.State.Chamber);
		Assert.Equal(4, c.State.Magazine!.Count);
		Assert.Equal(0, c.Pouch.Count);
	}

	[Fact]
	public void NoMagazineAndNothingChamberedFetchesInsertsRacks()
	{
		var c = Make(inMag: null, chambered: false);
		c.Pouch.Add(Mag(30));
		Assert.True(c.StartReload(false));
		Assert.Equal(ReloadPhase.MagFetch, c.Phase);
		Run(c, 4f);
		Assert.Equal(29, c.State.Magazine!.Count);
		Assert.NotNull(c.State.Chamber);
	}

	[Fact]
	public void EmptyStoreMidReloadEndsTheSequenceWithoutLosingRounds()
	{
		var c = Make(inMag: 7, chambered: true);
		c.Pouch.Add(Mag(30));
		var interrupted = 0;
		c.ReloadInterrupted += () => interrupted++;
		c.StartReload(true);
		c.Pouch.TakeFullest(); // someone else takes the spare after the reload started
		Run(c, 4f);
		Assert.False(c.IsBusy);
		Assert.Equal(1, interrupted);
		Assert.Null(c.State.Magazine);
	}
}

internal static class ControllerTestExtensions
{
	public static int PouchRounds(this WeaponController c)
	{
		var total = 0;
		var taken = new List<Magazine>();
		while (c.Pouch.Count > 0)
		{
			var m = c.Pouch.TakeFullest()!;
			total += m.Count;
			taken.Add(m);
		}
		foreach (var m in taken)
			c.Pouch.Add(m);
		return total;
	}
}

public class GaitModelTests
{
	private static readonly GaitTuning T = GaitTuning.Default;

	[Fact]
	public void StandingIdleIsStraightLegs()
	{
		var (l, r) = GaitModel.Legs(T, GaitStance.Stand, 0f, Vector2.Zero, 0.3f);
		Assert.Equal(0f, l.ThighDeg, 3);
		Assert.Equal(0f, r.ShinDeg, 3);
		Assert.Equal(0f, l.FootDeg, 3);
	}

	[Fact]
	public void LegsSwingInAntiphaseAndFlipWhenWalkingBackward()
	{
		var (l, r) = GaitModel.Legs(T, GaitStance.Stand, 0.5f, new Vector2(0f, 1f), 0.25f);
		Assert.Equal(-r.ThighDeg, l.ThighDeg, 3);
		Assert.True(Math.Abs(l.ThighDeg) > 10f);
		var (lb, _) = GaitModel.Legs(T, GaitStance.Stand, 0.5f, new Vector2(0f, -1f), 0.25f);
		Assert.Equal(-l.ThighDeg, lb.ThighDeg, 3);
	}

	[Fact]
	public void SprintSwingsWiderThanWalk()
	{
		float Peak(float ring) => Enumerable.Range(0, 32).Max(i => Math.Abs(GaitModel.Legs(T, GaitStance.Stand, ring, new Vector2(0f, 1f), i / 32f).Left.ThighDeg));
		Assert.True(Peak(1f) > Peak(0.5f));
		Assert.True(Peak(0.5f) > Peak(0.1f));
	}

	[Fact]
	public void CrouchHoldsTheBaseFlexionAndKeepsTheSoleFlat()
	{
		var (l, _) = GaitModel.Legs(T, GaitStance.Crouch, 0f, Vector2.Zero, 0f);
		Assert.Equal(T.CrouchBaseThighDeg, l.ThighDeg, 3);
		Assert.Equal(-T.CrouchBaseShinDeg, l.ShinDeg, 3);
		Assert.Equal(0f, l.ThighDeg + l.ShinDeg + l.FootDeg, 3);
	}

	[Fact]
	public void StrafingRollsTheHipsForwardWalkingDoesNot()
	{
		var strafe = Enumerable.Range(0, 32).Max(i => Math.Abs(GaitModel.Legs(T, GaitStance.Stand, 0.5f, new Vector2(1f, 0f), i / 32f).Left.ThighRollDeg));
		var forward = Enumerable.Range(0, 32).Max(i => Math.Abs(GaitModel.Legs(T, GaitStance.Stand, 0.5f, new Vector2(0f, 1f), i / 32f).Left.ThighRollDeg));
		Assert.True(strafe > 3f);
		Assert.Equal(0f, forward, 3);
	}

	[Fact]
	public void TheCycleLoops()
	{
		var a = GaitModel.Legs(T, GaitStance.Stand, 1f, new Vector2(0.6f, 0.8f), 0f);
		var b = GaitModel.Legs(T, GaitStance.Stand, 1f, new Vector2(0.6f, 0.8f), 1f);
		Assert.Equal(a.Left.ThighDeg, b.Left.ThighDeg, 3);
		Assert.Equal(a.Right.ShinDeg, b.Right.ShinDeg, 3);
	}
}

public class LocomotionParamsTests
{
	[Fact]
	public void BlendPositionPointsWhereTheBodyMovesOnTheRightRing()
	{
		Assert.Equal(Vector2.Zero, LocomotionParams.BlendPosition(Vector3.Zero, 2.8f, 5.2f));
		var forwardWalk = LocomotionParams.BlendPosition(new Vector3(0f, 0f, -2.8f), 2.8f, 5.2f);
		Assert.Equal(0f, forwardWalk.X, 3);
		Assert.Equal(0.5f, forwardWalk.Y, 3);
		var sprint = LocomotionParams.BlendPosition(new Vector3(0f, 0f, -5.2f), 2.8f, 5.2f);
		Assert.Equal(1f, sprint.Y, 3);
		var right = LocomotionParams.BlendPosition(new Vector3(2.8f, 0f, 0f), 2.8f, 5.2f);
		Assert.Equal(0.5f, right.X, 3);
		var back = LocomotionParams.BlendPosition(new Vector3(0f, 0f, 2f), 2.8f, 5.2f);
		Assert.True(back.Y < 0f);
	}

	[Fact]
	public void PlayRateGrowsWithSpeedAndIsClamped()
	{
		Assert.Equal(1f, LocomotionParams.PlayRate(0f), 3);
		Assert.True(LocomotionParams.PlayRate(5f) > LocomotionParams.PlayRate(2f));
		Assert.True(LocomotionParams.PlayRate(100f) <= 2.2f);
		Assert.True(LocomotionParams.PlayRate(0.1f) >= 0.35f);
	}

	[Fact]
	public void StanceWeightsBecomeTwoBlendFactors()
	{
		Assert.Equal((0f, 0f), LocomotionParams.StanceFactors((1f, 0f, 0f)));
		Assert.Equal((1f, 0f), LocomotionParams.StanceFactors((0f, 1f, 0f)));
		var mid = LocomotionParams.StanceFactors((0.5f, 0.5f, 0f));
		Assert.Equal(0.5f, mid.CrouchOverStand, 3);
		Assert.Equal(1f, LocomotionParams.StanceFactors((0f, 0f, 1f)).ProneOverRest, 3);
	}
}

public class AimOffsetTests
{
	private static readonly AimOffsetTuning T = AimOffsetTuning.Default;

	[Fact]
	public void TheHeadKeepsFacingTheCamera()
	{
		foreach (var pitch in new[] { -60f, -20f, 0f, 30f, 80f })
		{
			var (spine, chest, head) = AimOffsetSolver.Distribute(T, pitch, 0f);
			Assert.Equal(pitch, spine + chest + head, 3);
		}
	}

	[Fact]
	public void LookingDownBendsTheTorsoLessThanLookingUp()
	{
		var down = AimOffsetSolver.Distribute(T, -60f, 0f);
		var up = AimOffsetSolver.Distribute(T, 60f, 0f);
		Assert.True(Math.Abs(down.Spine + down.Chest) < Math.Abs(up.Spine + up.Chest));
		Assert.True(Math.Abs(down.Spine + down.Chest) <= T.MaxDownDeg + 0.001f);
		Assert.True(up.Spine + up.Chest <= T.MaxBodyDeg + 0.001f);
	}

	[Fact]
	public void PronePitchIsClamped()
	{
		var (spine, chest, head) = AimOffsetSolver.Distribute(T, 80f, 1f);
		Assert.Equal(T.PronePitchMaxDeg, spine + chest + head, 3);
		var (s2, c2, h2) = AimOffsetSolver.Distribute(T, -80f, 1f);
		Assert.Equal(T.PronePitchMinDeg, s2 + c2 + h2, 3);
	}
}

public class RealClipMappingTests
{
	[Fact]
	public void StandAndCrouchMapToPackClipsProneStaysGenerated()
	{
		Assert.Equal("Idle_Loop", LocomotionClips.ClipFor(GaitStance.Stand, 0f));
		Assert.Equal("Walk_Loop", LocomotionClips.ClipFor(GaitStance.Stand, 0.5f));
		Assert.Equal("Sprint_Loop", LocomotionClips.ClipFor(GaitStance.Stand, 1f));
		Assert.Equal("Crouch_Idle_Loop", LocomotionClips.ClipFor(GaitStance.Crouch, 0f));
		Assert.Equal("Crouch_Fwd_Loop", LocomotionClips.ClipFor(GaitStance.Crouch, 1f));
		Assert.Null(LocomotionClips.ClipFor(GaitStance.Prone, 0.5f));
	}

	[Fact]
	public void FrontPlaysForwardBackPlaysReversedSidesStayGenerated()
	{
		foreach (var d in new[] { 0, 1, 7 })
			Assert.Equal((true, false), LocomotionClips.DirectionUse(d));
		foreach (var d in new[] { 3, 4, 5 })
			Assert.Equal((true, true), LocomotionClips.DirectionUse(d));
		foreach (var d in new[] { 2, 6 })
			Assert.False(LocomotionClips.DirectionUse(d).Real);
	}
}

public class BoneFrameTests
{
	private static readonly Quaternion HalfTurnY = new(0f, 1f, 0f, 0f), HalfTurnX = new(1f, 0f, 0f, 0f), HalfTurnZ = new(0f, 0f, 1f, 0f);

	/// <summary>Hips and thigh rests of the two rig kinds; both hang the thigh (its +Y) straight down.</summary>
	public static TheoryData<Quaternion, Quaternion> Rigs => new() { { Quaternion.Identity, HalfTurnX }, { HalfTurnY, HalfTurnZ } };

	private static Quaternion Pitch(float deg) => new(Vector3.Right, Mathf.DegToRad(deg));

	[Theory]
	[MemberData(nameof(Rigs))]
	public void PositivePitchSwingsTheThighForwardAndNegativeShinFoldsTheHeelBack(Quaternion hips, Quaternion thighRest)
	{
		var thigh = hips * BoneFrame.Pose(hips, thighRest, Pitch(80f));
		Assert.True((thigh * Vector3.Up).Z < -0.9f);
		var shin = thigh * BoneFrame.Pose(hips * thighRest, Quaternion.Identity, Pitch(-80f));
		Assert.True((shin * Vector3.Up).IsEqualApprox(Vector3.Down));
	}

	[Theory]
	[MemberData(nameof(Rigs))]
	public void AimingUpLiftsTheChestOnEitherRig(Quaternion hips, Quaternion _)
	{
		var spine = hips * BoneFrame.Pose(hips, Quaternion.Identity, Pitch(10f));
		var chest = spine * BoneFrame.Pose(hips, Quaternion.Identity, Pitch(20f));
		var forward = chest * hips.Inverse() * Vector3.Forward;
		Assert.Equal(30f, Mathf.RadToDeg(MathF.Asin(forward.Y)), 1);
	}

	[Theory]
	[MemberData(nameof(Rigs))]
	public void ForwardFollowsTheHipsNotTheirBoneAxes(Quaternion hips, Quaternion _)
	{
		Assert.True(BoneFrame.Forward(hips, hips).IsEqualApprox(Vector3.Forward));
		var turned = new Quaternion(Vector3.Up, Mathf.DegToRad(90f));
		Assert.True(BoneFrame.Forward(turned * hips, hips).IsEqualApprox(Vector3.Left));
	}
}

public class LegIkTests
{
	[Fact]
	public void TwoBoneKeepsBoneLengthsAndReachesAReachableTarget()
	{
		var hip = new Vector3(0f, 0.9f, 0f);
		var target = new Vector3(0.1f, 0.2f, -0.2f);
		var (knee, ankle) = LegIk.TwoBone(hip, target, 0.45f, 0.45f, Vector3.Forward);
		Assert.Equal(0.45f, hip.DistanceTo(knee), 3);
		Assert.Equal(0.45f, knee.DistanceTo(ankle), 3);
		Assert.True(ankle.IsEqualApprox(target));
	}

	[Fact]
	public void TheKneeBendsTowardThePole()
	{
		var hip = new Vector3(0f, 0.9f, 0f);
		var target = new Vector3(0f, 0.3f, 0f);
		var (front, _) = LegIk.TwoBone(hip, target, 0.45f, 0.45f, Vector3.Forward);
		var (back, _) = LegIk.TwoBone(hip, target, 0.45f, 0.45f, Vector3.Back);
		Assert.True(front.Z < 0f);
		Assert.True(back.Z > 0f);
	}

	[Fact]
	public void AnOutOfReachTargetStopsTheAnkleShortWithTheLegStraight()
	{
		var hip = new Vector3(0f, 0.9f, 0f);
		var (knee, ankle) = LegIk.TwoBone(hip, new Vector3(0f, -1f, 0f), 0.45f, 0.45f, Vector3.Forward);
		Assert.True(hip.DistanceTo(ankle) <= 0.9f);
		Assert.True(hip.DistanceTo(ankle) > 0.89f);
		Assert.Equal(0.45f, hip.DistanceTo(knee), 3);
	}

	[Fact]
	public void SoleHeightPullsSunkAndHoveringFeetToTheGroundButKeepsSwing()
	{
		Assert.Equal(0f, LegIk.SoleHeight(-0.2f, 0.06f), 4);
		Assert.Equal(0f, LegIk.SoleHeight(0f, 0.06f), 4);
		Assert.True(LegIk.SoleHeight(0.02f, 0.06f) < 0.02f);
		Assert.Equal(0.06f, LegIk.SoleHeight(0.06f, 0.06f), 4);
		Assert.Equal(0.3f, LegIk.SoleHeight(0.3f, 0.06f), 4);
		var previous = -1f;
		for (var h = 0f; h <= 0.2f; h += 0.005f)
		{
			var v = LegIk.SoleHeight(h, 0.06f);
			Assert.True(v >= previous - 1e-5f);
			previous = v;
		}
	}

	[Fact]
	public void CrouchTargetMovesTheFootFlatOntoTheGroundUnderTheHips()
	{
		var animated = new Vector3(0.2f, 0.55f, -0.3f);
		var rest = new Vector3(0.11f, 0.105f, 0.02f);
		// not crouched: the animated spot, sole at the given height above the ground
		var free = LegIk.CrouchTarget(animated, rest, 0.1f, 0.4f, 0f);
		Assert.Equal(0.2f, free.X, 4);
		Assert.Equal(-0.3f, free.Z, 4);
		Assert.Equal(0.1f + 0.105f + 0.4f, free.Y, 4);
		// fully crouched: the standing foot position, ankle at foot height above the ground, however high the clip put it
		var crouched = LegIk.CrouchTarget(animated, rest, 0.1f, 0.4f, 1f);
		Assert.Equal(rest.X, crouched.X, 4);
		Assert.Equal(rest.Z, crouched.Z, 4);
		Assert.Equal(0.1f + 0.105f, crouched.Y, 4);
		// halfway is in between, and the weight is clamped
		Assert.Equal((0.2f + 0.11f) / 2f, LegIk.CrouchTarget(animated, rest, 0f, 0f, 0.5f).X, 4);
		Assert.Equal(crouched.Y, LegIk.CrouchTarget(animated, rest, 0.1f, 0.4f, 3f).Y, 4);
	}

	[Fact]
	public void PelvisDropIsClamped()
	{
		Assert.Equal(0f, LegIk.PelvisDrop(-0.1f, 0.25f), 4);
		Assert.Equal(0.1f, LegIk.PelvisDrop(0.1f, 0.25f), 4);
		Assert.Equal(0.25f, LegIk.PelvisDrop(0.9f, 0.25f), 4);
	}

	[Fact]
	public void GroundTiltFollowsTheSlopeUpToTheLimitAndFadesWhenLifted()
	{
		Assert.Equal(Quaternion.Identity, LegIk.GroundTilt(Vector3.Up, 30f, 1f));
		var slope = new Vector3(0f, 1f, -0.4f).Normalized();
		var tilted = LegIk.GroundTilt(slope, 30f, 1f);
		Assert.True((tilted * Vector3.Up).IsEqualApprox(slope));
		var steep = LegIk.GroundTilt(new Vector3(0f, 0.2f, -1f).Normalized(), 30f, 1f);
		Assert.Equal(30f, Mathf.RadToDeg(Vector3.Up.AngleTo(steep * Vector3.Up)), 1);
		var half = LegIk.GroundTilt(slope, 30f, 0.5f);
		Assert.True(Vector3.Up.AngleTo(half * Vector3.Up) < Vector3.Up.AngleTo(tilted * Vector3.Up));
		Assert.Equal(Quaternion.Identity, LegIk.GroundTilt(slope, 30f, 0f));
	}
}

public class ReloadPoseTests
{
	private static readonly ReloadPoseTuning T = ReloadPoseTuning.Default;
	private static readonly Vector3 Grip = new(0f, -0.04f, -0.3f);
	private static readonly Vector3 Well = new(0f, 0.03f, -0.14f);
	private static readonly Vector3 Charge = new(0f, 0.08f, -0.15f);

	private static Vector3 Hand(ActionPose p) => ReloadPose.HandPosition(p, T, Grip, Well, Charge);

	/// <summary>The phases a reload visits, in order, for a variant.</summary>
	private static ReloadPhase[] Phases(bool fast, bool rack)
	{
		var list = new List<ReloadPhase> { ReloadPhase.Enter, ReloadPhase.MagDetach };
		if (!fast)
			list.Add(ReloadPhase.MagStow);
		list.AddRange(new[] { ReloadPhase.MagFetch, ReloadPhase.MagInsert });
		if (rack)
			list.Add(ReloadPhase.BoltRack);
		list.Add(ReloadPhase.Exit);
		return list.ToArray();
	}

	[Theory]
	[InlineData(false, false)]
	[InlineData(false, true)]
	[InlineData(true, false)]
	[InlineData(true, true)]
	public void HandAndTiltAreContinuousAcrossPhaseBoundaries(bool fast, bool rack)
	{
		var phases = Phases(fast, rack);
		for (var i = 0; i + 1 < phases.Length; i++)
		{
			var end = ReloadPose.Evaluate(phases[i], 1f, fast, rack);
			var start = ReloadPose.Evaluate(phases[i + 1], 0f, fast, rack);
			Assert.True(Hand(end).DistanceTo(Hand(start)) < 0.005f, $"{phases[i]} to {phases[i + 1]}");
			Assert.Equal(end.Tilt, start.Tilt, 2);
		}
	}

	[Theory]
	[InlineData(false, true)]
	[InlineData(true, false)]
	public void StartsAndEndsOnTheGripWithTheWeaponLevel(bool fast, bool rack)
	{
		var first = ReloadPose.Evaluate(ReloadPhase.Enter, 0f, fast, rack);
		var last = ReloadPose.Evaluate(ReloadPhase.Exit, 1f, fast, rack);
		Assert.Equal(0f, first.Tilt, 3);
		Assert.True(Hand(first).DistanceTo(Grip) < 0.001f);
		Assert.Equal(0f, last.Tilt, 3);
		Assert.True(Hand(last).DistanceTo(Grip) < 0.001f);
	}

	[Fact]
	public void TheHandVisitsTheMagWellThePouchAndTheChargingHandle()
	{
		Assert.True(Hand(ReloadPose.Evaluate(ReloadPhase.MagDetach, 1f, false, true)).DistanceTo(Well + T.MagHoldOffset) < 0.001f);
		Assert.True(Hand(ReloadPose.Evaluate(ReloadPhase.MagStow, 1f, false, true)).DistanceTo(T.PouchPos) < 0.001f);
		Assert.True(Hand(ReloadPose.Evaluate(ReloadPhase.MagInsert, 1f, false, true)).DistanceTo(Well + T.MagHoldOffset) < 0.001f);
		Assert.True(Hand(ReloadPose.Evaluate(ReloadPhase.BoltRack, 0.5f, false, true)).DistanceTo(Charge) < 0.001f);
	}

	[Fact]
	public void FastReloadGoesStraightFromTheWellToThePouch()
	{
		var fetchStart = ReloadPose.Evaluate(ReloadPhase.MagFetch, 0f, true, false);
		var fetchEnd = ReloadPose.Evaluate(ReloadPhase.MagFetch, 1f, true, false);
		Assert.Equal(HandAnchor.MagWell, fetchStart.From);
		Assert.True(Hand(fetchEnd).DistanceTo(T.PouchPos) < 0.001f);
	}

	[Fact]
	public void NoReloadMeansNoPose()
	{
		var none = ReloadPose.Evaluate(ReloadPhase.None, 0.5f, false, false);
		Assert.Equal(0f, none.Tilt);
		Assert.True(Hand(none).DistanceTo(Grip) < 0.001f);
	}
}

public class ReloadClipWarpTests
{
	private static readonly ActionTuning T = ActionTuning.Default;

	private static (IReadOnlyList<(float, float)> Points, ClipEvents Clip, ReloadSequence Seq) Build(
		ReloadEntry entry, bool fast, bool rack, IReadOnlyDictionary<ReloadEvent, float>? named = null, float length = 3f)
	{
		var seq = new ReloadSequence(T, fast, entry, rack);
		var clip = ReloadClipWarp.WithNominalDefaults(new ClipEvents(length, named ?? new Dictionary<ReloadEvent, float>()), T, fast, rack);
		return (ReloadClipWarp.Points(seq.Timeline, seq.Total, entry, fast, clip), clip, seq);
	}

	[Fact]
	public void NominalEventsFollowTheLogicProportions()
	{
		var clip = ReloadClipWarp.Nominal(T, false, true, 3f);
		var seq = new ReloadSequence(T, false, ReloadEntry.Full, true);
		foreach (var (e, t) in seq.Timeline)
			Assert.Equal(t / seq.Total * 3f, clip.Times[e], 3);
		Assert.Equal(3f, clip.Times[ReloadEvent.Finished], 3);
	}

	[Fact]
	public void EveryEventLandsOnItsMarkWhateverTheLogicTimes()
	{
		var named = new Dictionary<ReloadEvent, float>
		{
			[ReloadEvent.MagDetached] = 0.5f, [ReloadEvent.MagStowed] = 1.1f, [ReloadEvent.MagFetched] = 1.5f,
			[ReloadEvent.MagInserted] = 2.2f, [ReloadEvent.BoltRacked] = 2.7f,
		};
		var (points, clip, seq) = Build(ReloadEntry.Full, false, true, named);
		foreach (var (e, logic) in seq.Timeline)
			Assert.Equal(clip.Times.GetValueOrDefault(e, clip.Length), ReloadClipWarp.ClipTime(points, logic), 3);
		Assert.Equal(0.5f, ReloadClipWarp.ClipTime(points, seq.Timeline.First(x => x.Event == ReloadEvent.MagDetached).Time), 3);
		Assert.Equal(3f, ReloadClipWarp.ClipTime(points, seq.Total), 3);
	}

	[Fact]
	public void SlowerLogicStillMeetsTheEvents()
	{
		var slow = new ReloadSequence(T, false, ReloadEntry.Full, true, 2f);
		var clip = ReloadClipWarp.Nominal(T, false, true, 3f);
		var points = ReloadClipWarp.Points(slow.Timeline, slow.Total, ReloadEntry.Full, false, clip);
		foreach (var (e, logic) in slow.Timeline)
			Assert.Equal(clip.Times[e], ReloadClipWarp.ClipTime(points, logic), 3);
	}

	[Fact]
	public void ClipTimeNeverRunsBackwards()
	{
		var named = new Dictionary<ReloadEvent, float> { [ReloadEvent.MagStowed] = 0.2f, [ReloadEvent.MagDetached] = 1f };
		var (points, _, seq) = Build(ReloadEntry.Full, false, true, named);
		var previous = -1f;
		for (var t = 0f; t <= seq.Total; t += 0.02f)
		{
			var c = ReloadClipWarp.ClipTime(points, t);
			Assert.True(c >= previous - 1e-4f);
			previous = c;
		}
	}

	[Fact]
	public void ResumedReloadsStartTheClipAtTheEventAlreadyPassed()
	{
		var clip = ReloadClipWarp.Nominal(T, false, true, 3f);
		Assert.Equal(0f, ReloadClipWarp.StartTime(ReloadEntry.Full, false, clip));
		Assert.Equal(clip.Times[ReloadEvent.MagInserted], ReloadClipWarp.StartTime(ReloadEntry.ResumeRack, false, clip));
		Assert.Equal(clip.Times[ReloadEvent.MagStowed], ReloadClipWarp.StartTime(ReloadEntry.ResumeInsert, false, clip));
		Assert.Equal(clip.Times[ReloadEvent.MagDetached], ReloadClipWarp.StartTime(ReloadEntry.ResumeEmpty, true, clip));
		var (points, built, seq) = Build(ReloadEntry.ResumeInsert, false, false);
		Assert.Equal(built.Times[ReloadEvent.MagStowed], ReloadClipWarp.ClipTime(points, 0f), 2);
		Assert.Equal(3f, ReloadClipWarp.ClipTime(points, seq.Total), 3);
	}

	[Fact]
	public void FastReloadSkipsTheStowMark()
	{
		var (points, clip, seq) = Build(ReloadEntry.Full, true, false);
		Assert.DoesNotContain(seq.Timeline, e => e.Event == ReloadEvent.MagStowed);
		Assert.Equal(clip.Times[ReloadEvent.MagFetched], ReloadClipWarp.ClipTime(points, seq.Timeline.First(x => x.Event == ReloadEvent.MagFetched).Time), 3);
	}
}

public class DispersionTests
{
	[Fact]
	public void OneMoaIsOneSixtiethOfADegree()
		=> Assert.Equal(1f / 60f, Dispersion.MoaToDeg(1f), 5);

	[Fact]
	public void PartsAndAmmoChangeItByPercentage()
	{
		Assert.Equal(4f, Dispersion.FinalMoa(4f, 0f, 0f), 4);
		Assert.Equal(4.2f, Dispersion.FinalMoa(4f, 0f, 0.05f), 4);      // ammo +5%
		Assert.Equal(3.2f, Dispersion.FinalMoa(4f, -0.25f, 0.05f), 4);  // barrel -25%, ammo +5%
		Assert.True(Dispersion.FinalMoa(4f, -5f, 0f) > 0f);              // never collapses to a laser
	}

	[Fact]
	public void ShotsStayInsideTheGroupAndSpreadOutWithMoa()
	{
		var rng = new Random(7);
		float Worst(float moa)
		{
			var worst = 0f;
			for (var i = 0; i < 2000; i++)
			{
				var dir = Dispersion.Apply(Vector3.Forward, moa, () => (float)rng.NextDouble());
				worst = Math.Max(worst, Mathf.RadToDeg(Vector3.Forward.AngleTo(dir)));
			}
			return worst;
		}
		var tight = Worst(1f);
		var wide = Worst(8f);
		Assert.True(tight <= Dispersion.MoaToDeg(1f) * 0.5f + 1e-4f);
		Assert.True(wide <= Dispersion.MoaToDeg(8f) * 0.5f + 1e-4f);
		Assert.True(wide > tight * 4f);
	}

	[Fact]
	public void ZeroMoaIsStraight()
		=> Assert.True(Dispersion.Apply(Vector3.Forward, 0f, () => 0.7f).IsEqualApprox(Vector3.Forward));

	[Fact]
	public void BarrelPartsTightenTheWeaponMoa()
	{
		var barrel = new ItemSpec("match", "match", ItemCategory.WeaponPart, 3, 1, 1f,
			Part: new PartSpec(new[] { "rifle.muzzle" }, new List<WeaponSlotSpec>(), new List<string>(), MoaPct: -0.25f));
		var rifle = ModItems.NewRifle();
		var bare = WeaponBuild.Stats(rifle).Moa;
		WeaponBuild.Attach(rifle, "muzzle", ItemInstance.Create(barrel));
		Assert.Equal(bare * 0.75f, WeaponBuild.Stats(rifle).Moa, 4);
	}

	[Fact]
	public void AmmoCarriesItsDispersionFraction()
		=> Assert.Equal(0.05f, new AmmoType("ap", 24f, 2, 400f, 0.05f).Dispersion);
}
