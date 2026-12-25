using System;
using Godot;
using Xunit;

namespace ProjectD.Tests;

public class DeathCamTests
{
	private static readonly RagdollTuning T = RagdollTuning.Default;
	private static readonly CamView Start = new(new Vector3(0f, 1.65f, 0f), 0.3f, 0.1f);
	private static readonly Vector3 Body = new(0f, 0.2f, -0.5f);
	private static readonly Vector3 Goal = DeathCamPath.Places(Vector3.Zero, 0f, T)[0];

	private static float Apart(float a, float b) => MathF.Abs(Mathf.AngleDifference(a, b));

	[Fact]
	public void TheFirstPlaceIsBehindAndAboveTheBody()
	{
		Assert.Equal(0f, Goal.X, 3);
		Assert.Equal(T.CamUpM, Goal.Y, 3);
		Assert.Equal(T.CamBackM, Goal.Z, 3); // yaw 0 faces -Z
	}

	[Fact]
	public void ItStartsInTheHeadAndThenLooksDownAtTheBody()
	{
		var first = DeathCamPath.At(0f, Start, Goal, Body, 1f, T);
		Assert.True(first.At.IsEqualApprox(Start.At));
		Assert.True(Apart(first.Yaw, Start.Yaw) < 0.001f);
		var up = DeathCamPath.At(T.CamRaiseS, Start, Goal, Body, 1f, T);
		Assert.True(up.At.IsEqualApprox(Goal));
		Assert.True(Apart(up.Yaw, 0f) < 0.001f);
		Assert.InRange(up.Pitch, -0.8f, -0.3f);
	}

	[Theory]
	[InlineData(0f, 0f, 800f, 0f)] // a bullet flying toward +Z came from the north, which is yaw 0
	[InlineData(0f, 0f, -800f, MathF.PI)]
	[InlineData(800f, 0f, 0f, MathF.PI / 2f)]
	public void ItEndsTurnedTowardWhereTheHitCameFrom(float x, float y, float z, float yaw)
	{
		var source = DeathCamPath.Angles(-new Vector3(x, y, z)).Yaw;
		Assert.True(Apart(source, yaw) < 0.001f);
		var end = DeathCamPath.At(T.CamTotalS, Start, Goal, Body, source, T);
		Assert.True(Apart(end.Yaw, source) < 0.001f);
		Assert.True(end.At.IsEqualApprox(Goal)); // it turns, it does not fly to the killer
	}

	[Fact]
	public void WithNoHitItKeepsLookingAtTheBody()
	{
		var end = DeathCamPath.At(T.CamTotalS, Start, Goal, Body, null, T);
		Assert.True(Apart(end.Yaw, 0f) < 0.001f);
		Assert.InRange(end.Pitch, -0.8f, -0.3f);
	}

	[Fact]
	public void AWallBehindSendsItToTheNextClearSide()
	{
		Assert.Equal(0, DeathCamPath.Pick(new[] { 1f, 1f, 1f }));
		Assert.Equal(1, DeathCamPath.Pick(new[] { 0.3f, 0.95f, 1f }));
		Assert.Equal(2, DeathCamPath.Pick(new[] { 0.3f, 0.2f, 0.6f })); // nowhere clear: the longest way
	}
}

public class KillLineTests
{
	private static readonly KillerInfo Rifleman = new(Faction.AlliedPmc, null, "", 0f, 0f, BodyPart.Thorax, 78f, "allied_pmc", "fal_type");

	[Fact]
	public void NamesTheKillerWeaponDistanceAndPart()
		=> Assert.Equal("Allied PMC, FAL-type rifle, about 80 m, thorax", KillLine.Of(Rifleman, DamageCause.Hit));

	[Fact]
	public void SaysWhatFinishedThePlayerWhenTheHitDidNot()
		=> Assert.Equal("Allied PMC, FAL-type rifle, about 80 m, thorax; bled out", KillLine.Of(Rifleman, DamageCause.Bleeding));

	[Fact]
	public void AGrenadeReplacesTheWeaponAndAnActorItsFaction()
		=> Assert.Equal("Bandenführer, grenade, under 10 m, left leg",
			KillLine.Of(new KillerInfo(Faction.Looters, null, "", 0f, 0f, BodyPart.LeftLeg, 6f, "bandenfuehrer", "ak_type", Grenade: true), DamageCause.Grenade));

	[Theory]
	[InlineData(DamageCause.Mine, "Killed by a mine")]
	[InlineData(DamageCause.Bleeding, "Bled out")]
	[InlineData(DamageCause.Exposure, "Died of exposure to Ewigstein")]
	public void WithNobodyToBlameItNamesTheCause(DamageCause cause, string line) => Assert.Equal(line, KillLine.Of(null, cause));
}
