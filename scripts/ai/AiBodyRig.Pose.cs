using Godot;

namespace ProjectD;

/// <summary>What the AI is up to, for the pose of its upper body.</summary>
/// <param name="Alert">Knows something is wrong: the rifle comes up from the lowered carry.</param>
/// <param name="Aiming">Has a target or is about to shoot.</param>
/// <param name="BlindFire">Holds the gun over low cover without looking.</param>
/// <param name="LeanM">Sideways shift of the head round cover, metres (right is positive).</param>
public readonly record struct AiPosture(bool Alert, bool Aiming, bool BlindFire = false, float LeanM = 0f);

/// <summary>
/// The upper body half of <see cref="AiBodyRig"/>: torso, head, gun, elbows and standing feet follow the pose table
/// (<see cref="AiPoseTuning"/>, matched to the designer's references). All turns are in the body's frame and go onto the
/// bones through their rests, so every rig takes the same pose. The gun is placed from the right shoulder and rides on
/// the chest; both hands reach for it.
/// </summary>
public partial class AiBodyRig
{
	private AiPoseTuning Poses { get; set; } = AiPoseTuning.Default;

	private AiPoseWeights _weights = new(0f, 0f, 0f, 0f, 0f, 0f, 0f);
	private Node3D _poleR = null!, _poleL = null!;
	private Node3D? _pivot;
	private float _still;

	private static Quaternion Roll(float degrees) => new(Vector3.Back, Mathf.DegToRad(degrees));

	private Vector3 RestAt(int bone) => _skel.GetBoneGlobalRest(bone).Origin;
	private Quaternion RestTurn(int bone) => _skel.GetBoneGlobalRest(bone).Basis.GetRotationQuaternion();

	/// <summary>Poses a bone so its whole turn from rest is <paramref name="turn"/>, its parent's being <paramref name="parentTurn"/>.</summary>
	private void TurnTo(int bone, Quaternion parentTurn, Quaternion turn)
		=> _skel.SetBonePoseRotation(bone, BoneFrame.Pose(RestTurn(_skel.GetBoneParent(bone)),
			_skel.GetBoneRest(bone).Basis.GetRotationQuaternion(), parentTurn.Inverse() * turn));

	private void UpdateWeights(float delta, AiPosture posture, float speed, float walkSpeed, float sprintSpeed, float crouch, float prone)
	{
		var step = Poses.BlendSpeed * delta;
		float To(float from, float to) => Mathf.MoveToward(from, to, step);
		var w = _weights;
		_weights = new AiPoseWeights(To(w.Alert, posture.Alert || posture.Aiming ? 1f : 0f), To(w.Aim, posture.Aiming ? 1f : 0f), crouch,
			To(w.Move, Mathf.Clamp(speed / 0.6f, 0f, 1f)), To(w.Sprint, AiPoseSolver.SprintWeight(speed, walkSpeed, sprintSpeed)),
			To(w.Blind, posture.BlindFire ? 1f : 0f), prone);
		_still = To(_still, speed < 0.2f ? 1f : 0f);
	}

	private void PoseBody(float delta, float hipsY, float hipsZ, float leanM, float yawDeg, float pitchDeg)
	{
		_aimYaw = Mathf.MoveToward(_aimYaw, Mathf.Clamp(yawDeg, -80f, 80f), 420f * delta);
		_aimPitch = Mathf.MoveToward(_aimPitch, pitchDeg, 240f * delta);
		var pose = AiPoseSolver.Blend(Poses, _weights);
		var prone = _weights.Prone;
		var upright = 1f - prone;

		var hipsShift = leanM * Poses.LeanHipsShare * upright;
		var hips = new Vector3(_hipsRest.X + hipsShift, hipsY - pose.HipsDrop * upright, _hipsRest.Z + hipsZ + pose.HipsBack * upright);
		_skel.SetBonePosePosition(_hips, hips);
		PlaceFeet(hips, hipsShift * 0.5f);

		var hipsTurn = Pitch(-90f * prone);
		_skel.SetBonePoseRotation(_hips, hipsTurn * _skel.GetBoneRest(_hips).Basis.GetRotationQuaternion());
		var (spinePitch, chestPitch, headPitch) = AimOffsetSolver.Distribute(Poses.AimOffset, _aimPitch * pose.AimFollow, prone);
		var tilt = AiPoseSolver.LeanTiltDeg(leanM * upright - hipsShift, RestAt(_headBone).Y - RestAt(_hips).Y);
		var chestTurn = Yaw(_aimYaw * upright * 0.65f) * Roll(-tilt) * Pitch(-90f * prone - pose.Lean + spinePitch + chestPitch) * Yaw(-pose.Blade);
		var spineTurn = hipsTurn.Slerp(chestTurn, 0.4f);
		// the head faces the aim whatever the torso does
		var headTurn = Yaw(_aimYaw * upright) * Roll(-tilt * 0.5f + pose.HeadRoll) * Pitch(spinePitch + chestPitch + headPitch + pose.HeadPitch);
		TurnTo(_spine, hipsTurn, spineTurn);
		TurnTo(_chest, spineTurn, chestTurn);
		TurnTo(_headBone, chestTurn, headTurn);

		var chestAt = hips + hipsTurn * (RestAt(_spine) - RestAt(_hips)) + spineTurn * (RestAt(_chest) - RestAt(_spine));
		PlaceGun(pose, chestAt, chestTurn, _aimYaw * upright, (spinePitch + chestPitch + headPitch));
		HoldHeight = chestAt.Y;
	}

	private void PlaceFeet(Vector3 hips, float shift)
	{
		if (_footIk is null)
			return;
		_footIk.HipsBase = hips;
		_footIk.StanceWeight = _still * (1f - _weights.Prone);
		var feet = AiPoseSolver.Feet(Poses, _weights.Crouch);
		_footIk.StanceOffset[0] = feet.Left + new Vector3(shift, 0f, 0f);
		_footIk.StanceOffset[1] = feet.Right + new Vector3(shift, 0f, 0f);
		_footIk.StanceHeelDeg[1] = feet.HeelRightDeg;
	}

	private void PlaceGun(AiPose pose, Vector3 chestAt, Quaternion chestTurn, float aimYaw, float aimPitch)
	{
		if (_held is not { } gun || _pivot is null)
			return;
		var shoulderR = chestAt + chestTurn * (RestAt(_upperArmR) - RestAt(_chest));
		var shoulderL = chestAt + chestTurn * (RestAt(_upperArmL) - RestAt(_chest));
		var facing = Yaw(aimYaw) * Pitch(aimPitch * pose.AimFollow);
		var turn = Yaw(aimYaw + pose.GunYaw) * Pitch(aimPitch * pose.AimFollow + pose.GunPitch) * Roll(pose.GunRoll);
		var at = new Transform3D(new Basis(turn), shoulderR + facing * pose.Grip - turn * gun.GripRight.Position);
		// the mount turns with the chest bone, so take that out again
		var mount = new Transform3D(new Basis(chestTurn * RestTurn(_chest)), chestAt);
		_pivot.Transform = mount.AffineInverse() * at;
		_poleR.Position = shoulderR + Yaw(aimYaw) * pose.ElbowR;
		_poleL.Position = shoulderL + Yaw(aimYaw) * pose.ElbowL;

		var wrist = at * new Transform3D(gun.GripLeft.Basis, gun.GripLeft.Position) * _palmL.AffineInverse();
		var slide = AiPoseSolver.ReachSlide(shoulderL, wrist.Origin, turn * Vector3.Back, _reachL, Poses.MaxReachSlide);
		var support = new Transform3D(gun.GripLeft.Basis, gun.GripLeft.Position + new Vector3(0f, 0f, slide));
		if (pose.FreeLeft > 0f)
		{
			// palm down on the ground ahead of the left shoulder
			var ground = at.AffineInverse() * new Transform3D(new Basis(Yaw(aimYaw)), new Vector3(shoulderL.X - 0.08f, 0.03f, shoulderL.Z - 0.48f));
			support = support.InterpolateWith(ground, pose.FreeLeft);
		}
		gun.LeftHandAction.Transform = support;
	}
}
