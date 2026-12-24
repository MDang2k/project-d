using Godot;
using ProjectD;
using Xunit;

namespace ProjectD.Tests;

public class GunHoldSolverTests
{
	private static readonly Vector3 Usual = new(0.1f, -0.05f, -0.35f);

	[Fact]
	public void StaysAtTheUsualSpotWhenBothArmsReach()
	{
		var at = GunHoldSolver.Place(Usual, new Vector3(-0.1f, 0.1f, -0.1f), new Vector3(0.2f, 0.1f, 0f), 0.6f);
		Assert.True(at.IsEqualApprox(Usual));
	}

	// the wrists' spheres as measured on the boxy boss body with the rifle and with the long machine gun, chest turned 25 degrees
	[Theory]
	[InlineData(-0.21f, 0.25f, 0.07f, 0.25f, 0.33f, 0.09f)]
	[InlineData(-0.18f, 0.36f, 0.23f, 0.25f, 0.39f, 0.08f)]
	public void DrawsTheGunInUntilBothArmsReach(float lx, float ly, float lz, float rx, float ry, float rz)
	{
		const float reach = 0.48f;
		var (left, right) = (new Vector3(lx, ly, lz), new Vector3(rx, ry, rz));
		Assert.True(Usual.DistanceTo(left) > reach);
		var at = GunHoldSolver.Place(Usual, left, right, reach);
		Assert.InRange(at.DistanceTo(left), 0f, reach + 0.002f);
		Assert.InRange(at.DistanceTo(right), 0f, reach + 0.002f);
		// no further than needed: on the edge of the longer arm's reach
		Assert.InRange(at.DistanceTo(left), reach - 0.002f, reach + 0.002f);
	}

	[Fact]
	public void KeepsTheFiringHandOnAGunTooLongForTheArms()
	{
		var right = new Vector3(0.3f, 0f, 0f);
		var at = GunHoldSolver.Place(Usual, new Vector3(-1.5f, 0f, 0f), right, 0.5f);
		Assert.InRange(at.DistanceTo(right), 0f, 0.501f);
	}
}
