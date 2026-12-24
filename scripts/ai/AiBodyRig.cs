using Godot;

namespace ProjectD;

/// <summary>
/// The animated body of an AI (AI combat v2 spec s4: bots share the player body rig). Reuses the player's pieces: the
/// locomotion graph for the legs, stance by lowering the hips (prone lies forward), a two-bone IK that puts both hands
/// on the weapon's grips and the hand pose modifier, and foot IK against the ground. The upper body and the gun follow
/// the pose table (the Pose half of this class).
/// </summary>
public partial class AiBodyRig : Node3D
{
	private static readonly PlayerConfig Cfg = new();

	private Skeleton3D _skel = null!;
	private LocomotionLayer? _loco;
	private TwoBoneIK3D? _ik;
	private HandPoseModifier? _hands;
	private Transform3D _palmL = Transform3D.Identity, _palmR = Transform3D.Identity;
	private Quaternion _armDownL, _armDownR;
	private int _hips, _upperArmL, _upperArmR;
	private Vector3 _hipsRest;
	private WeaponNode? _held;
	private FootIkModifier? _footIk;
	private int _spine, _chest, _headBone;
	private float _aimYaw, _aimPitch;
	private BoneAttachment3D? _mount;
	private readonly GearSwing _backpackSwing = new();
	private Node3D? _backpack;
	private Vector3 _lastLocalVelocity;
	private float _reachL;

	/// <summary>Height of the chest above the feet for the current stance, metres.</summary>
	public float HoldHeight { get; private set; } = 1.3f;

	public void SetSkeleton(Skeleton3D skeleton, Transform3D palmL, Transform3D palmR)
	{
		_skel = skeleton;
		_palmL = palmL;
		_palmR = palmR;
	}

	public override void _Ready()
	{
		_skel.ResetBonePoses();
		_hips = _skel.FindBone("Hips");
		_spine = _skel.FindBone("Spine");
		_chest = _skel.FindBone("Chest");
		_headBone = _skel.FindBone("Head");
		_hipsRest = _skel.GetBoneRest(_hips).Origin;
		_upperArmL = _skel.FindBone("Arm_L");
		_upperArmR = _skel.FindBone("Arm_R");
		_armDownL = ArmDown(_upperArmL, _skel.FindBone("Forearm_L"));
		_armDownR = ArmDown(_upperArmR, _skel.FindBone("Forearm_R"));

		_loco = LocomotionLayer.Build(_skel, Poses.Gait);
		_footIk = new FootIkModifier { Name = "FootIK" };
		_skel.AddChild(_footIk);
		_footIk.Setup(_skel, FootIkTuning.Default);

		var elbowL = _skel.FindBone("Forearm_L");
		_reachL = 0.985f * (_skel.GetBoneRest(elbowL).Origin.Length() + _skel.GetBoneRest(_skel.FindBone("Hand_L")).Origin.Length());
		_skel.AddChild(_poleR = new Node3D { Name = "ElbowHintRight" });
		_skel.AddChild(_poleL = new Node3D { Name = "ElbowHintLeft" });
		_ik = new TwoBoneIK3D { Name = "ArmIK", SettingCount = 2, Active = false };
		_skel.AddChild(_ik);
		SetupArm(_ik, 0, "R", _poleR);
		SetupArm(_ik, 1, "L", _poleL);
		_hands = new HandPoseModifier { Name = "HandPose", ForearmTwistShare = Cfg.ForearmTwistShare, PalmLeft = _palmL, PalmRight = _palmR };
		_skel.AddChild(_hands); // after the IK: modifiers run in child order
		_hands.Setup(_skel, null);
	}

	private static void SetupArm(TwoBoneIK3D ik, int index, string side, Node3D pole)
	{
		ik.SetRootBoneName(index, $"Arm_{side}");
		ik.SetMiddleBoneName(index, $"Forearm_{side}");
		ik.SetEndBoneName(index, $"Hand_{side}");
		ik.SetPoleNode(index, ik.GetPathTo(pole));
	}

	/// <summary>Upper-arm rotation that hangs the arm down from the T-pose rest (as the player body does).</summary>
	private Quaternion ArmDown(int upperArm, int forearm)
	{
		var rest = _skel.GetBoneRest(upperArm).Basis;
		var dir = (rest * _skel.GetBoneRest(forearm).Origin).Normalized();
		var side = Mathf.Sign(_skel.GetBoneGlobalRest(upperArm).Origin.X);
		var hang = new Quaternion(Vector3.Back, Mathf.DegToRad(Cfg.ArmHangOutDeg) * side) * Vector3.Down;
		var down = (_skel.GetBoneGlobalRest(_skel.GetBoneParent(upperArm)).Basis.Orthonormalized().Inverse() * hang).Normalized();
		var axis = dir.Cross(down);
		var arc = axis.LengthSquared() < 1e-6f ? Quaternion.Identity : new Quaternion(axis.Normalized(), dir.AngleTo(down));
		return arc * rest.GetRotationQuaternion();
	}

	/// <summary>
	/// Puts the weapon on a mount at the chest (so it follows the torso turn and the stance) and takes both hands to it.
	/// </summary>
	public void Hold(WeaponNode weapon)
	{
		_mount ??= new BoneAttachment3D { Name = "WeaponMount", BoneName = "Chest" };
		if (_mount.GetParent() is null)
			_skel.AddChild(_mount);
		if (_pivot is null)
			_mount.AddChild(_pivot = new Node3D { Name = "HoldPivot" }); // PlaceGun moves it
		weapon.GetParent()?.RemoveChild(weapon);
		_pivot.AddChild(weapon);
		weapon.Transform = Transform3D.Identity;
		_held = weapon;
		// a pistol has both grips in one place
		Poses = weapon.GripLeft.Position.DistanceTo(weapon.GripRight.Position) < 0.12f ? AiPoseTuning.Pistol : AiPoseTuning.Default;
		if (_ik is null || _hands is null)
			return;
		_ik.Active = true;
		_ik.SetTargetNode(0, _ik.GetPathTo(WristTarget(weapon.RightHandAction, _palmR)));
		_ik.SetTargetNode(1, _ik.GetPathTo(WristTarget(weapon.LeftHandAction, _palmL)));
		_hands.TargetRight = weapon.RightHandAction;
		_hands.TargetLeft = weapon.LeftHandAction;
		_hands.PoseRight = "HandGrip_R";
		_hands.PoseLeft = "HandSupport_L";
	}

	private static Node3D WristTarget(Node3D grip, Transform3D palm)
	{
		var wrist = new Node3D { Name = "WristTarget", Transform = palm.AffineInverse() };
		grip.AddChild(wrist);
		return wrist;
	}

	/// <summary>Puts the hitboxes on this body's bones, under <paramref name="root"/>.</summary>
	public void BuildHitboxes(Node3D root, HealthComponent health) => HitboxRig.BuildOnBones(root, health, _skel);

	/// <summary>Dev: thigh pitch in degrees (left, right) after the locomotion graph, and the hips height.</summary>
	public string DebugPose()
	{
		float Pitch(string bone) => Mathf.RadToDeg(_skel.GetBonePoseRotation(_skel.FindBone(bone)).GetEuler().X);
		return $"thighs={Pitch("Thigh_L"):0},{Pitch("Thigh_R"):0} hips={_skel.GetBonePosePosition(_hips).Y:0.00}";
	}

	/// <summary>Dev: one unaware step on the spot (tests/test_ai_body_legs.gd; GDScript cannot pass an <see cref="AiPosture"/>).</summary>
	public void DebugStandStep(float delta, float stanceScale) => Animate(delta, Vector3.Zero, 1.6f, 5f, stanceScale, false, default, 0f, 0f);

	private static Quaternion Pitch(float degrees) => new(Vector3.Right, Mathf.DegToRad(degrees));
	private static Quaternion Yaw(float degrees) => new(Vector3.Up, Mathf.DegToRad(degrees));

	/// <summary>
	/// Foot IK input: probes the ground under each animated foot (skeleton space), as the player body does. Call each
	/// physics frame while the AI is near; <paramref name="planting"/> false lets the feet go free.
	/// </summary>
	public void UpdateFootIk(PhysicsDirectSpaceState3D space, uint mask, Rid exclude, bool planting)
	{
		if (_footIk is null)
			return;
		_footIk.Planting = planting && _weights.Prone < 0.3f;
		if (!_footIk.Planting)
			return;
		var t = _footIk.Tuning;
		var toWorld = _skel.GlobalTransform;
		var toLocal = toWorld.AffineInverse();
		var floor = toWorld.Origin.Y;
		for (var i = 0; i < 2; i++)
		{
			var ankle = toWorld * _footIk.AnkleLocal[i];
			var query = PhysicsRayQueryParameters3D.Create(new Vector3(ankle.X, floor + t.RayUp, ankle.Z),
				new Vector3(ankle.X, floor - t.RayDown, ankle.Z), mask, new Godot.Collections.Array<Rid> { exclude });
			var hit = space.IntersectRay(query);
			_footIk.Probes[i] = hit.Count == 0
				? new FootProbe()
				: new FootProbe
				{
					Hit = true,
					GroundY = (toLocal * hit["position"].AsVector3()).Y,
					Normal = (toLocal.Basis * hit["normal"].AsVector3()).Normalized(),
				};
		}
	}

	private readonly WornGear _wornGear = new();

	/// <summary>Slots whose gear is modelled into the character, so the worn item is not drawn over it.</summary>
	public System.Collections.Generic.IReadOnlyList<EquipSlot> OwnGear { get; set; } = System.Array.Empty<EquipSlot>();

	/// <summary>Shows the helmet and vest the gear has equipped.</summary>
	public void ShowWornGear(CharacterInventory gear) => _wornGear.Show(_skel, gear, OwnGear);

	/// <summary>Shows or hides the placeholder backpack on the back; it swings with the body (animation spec s1.5).</summary>
	public void SetBackpack(bool on)
	{
		on &= !System.Linq.Enumerable.Contains(OwnGear, EquipSlot.Backpack);
		if (on && _backpack is null)
		{
			var mount = new BoneAttachment3D { Name = "BackpackMount", BoneName = "Chest" };
			_skel.AddChild(mount);
			var toBody = _skel.GetBoneGlobalRest(_chest).Basis.Orthonormalized().Inverse();
			var pivot = new Node3D { Name = "BackpackPivot", Basis = toBody, Position = toBody * new Vector3(0f, 0.15f, 0.2f) };
			mount.AddChild(pivot);
			// hangs from the shoulders: the swing pivots at the top of the pack
			_backpack = new Node3D { Name = "BackpackSwing" };
			_backpack.AddChild(new MeshInstance3D
			{
				Mesh = new BoxMesh { Size = new Vector3(0.34f, 0.45f, 0.18f) },
				Position = new Vector3(0f, -0.22f, 0.09f),
				MaterialOverride = new StandardMaterial3D { AlbedoColor = new Color(0.32f, 0.3f, 0.22f) },
			});
			pivot.AddChild(_backpack);
		}
		if (_backpack is not null)
			_backpack.Visible = on;
	}

	/// <summary>A shove on the worn gear (dropping prone shifts the pack up the back), degrees per second.</summary>
	public void BumpGear(Vector3 velocityDegS) => _backpackSwing.Bump(velocityDegS);

	/// <summary>Stops the mixer when the AI is far away (it needs no legs there).</summary>
	public void SetActive(bool on)
	{
		if (_loco is not null && _loco.Tree.Active != on)
			_loco.Tree.Active = on;
	}

	/// <summary>
	/// Feeds the legs from the body's velocity and poses the hips for the stance. <paramref name="stanceScale"/> is 1
	/// standing, about 0.65 crouched and 0.35 prone (the scale the AI already uses for its hitboxes);
	/// <paramref name="posture"/> picks how the torso and the gun are held.
	/// </summary>
	public void Animate(float delta, Vector3 localVelocity, float walkSpeed, float sprintSpeed, float stanceScale, bool airborne,
		AiPosture posture, float aimYawDeg, float aimPitchDeg, float yawRateDegS = 0f)
	{
		if (_loco is null)
			return;
		if (_backpack is { Visible: true } && delta > 0.0001f)
		{
			var accel = -(localVelocity.Z - _lastLocalVelocity.Z) / delta; // forward is -Z
			_backpackSwing.Update(delta, yawRateDegS, Mathf.Clamp(accel, -12f, 12f), 12f);
			_backpack.RotationDegrees = _backpackSwing.RotationDeg;
		}
		_lastLocalVelocity = localVelocity;
		var eyeY = stanceScale >= 0.65f
			? Mathf.Lerp(Cfg.CrouchEyeHeight, Cfg.StandEyeHeight, (stanceScale - 0.65f) / 0.35f)
			: Mathf.Lerp(Cfg.ProneEyeHeight, Cfg.CrouchEyeHeight, Mathf.Clamp((stanceScale - 0.35f) / 0.30f, 0f, 1f));
		var weights = BodyPoseModel.StanceBlend(eyeY, Cfg.StandEyeHeight, Cfg.CrouchEyeHeight, Cfg.ProneEyeHeight);
		_loco.Update(localVelocity, walkSpeed, sprintSpeed, weights, airborne);

		var prone = weights.Prone;
		// each rig stands as tall as it was built: the looter body has longer legs than the box body
		var hipsY = Mathf.Lerp(eyeY - Cfg.StandEyeHeight + _hipsRest.Y, Cfg.ProneHipsHeight, prone);
		var hipsZ = Mathf.Lerp(0f, Cfg.ProneBodyBack, prone);
		UpdateWeights(delta, posture, new Vector2(localVelocity.X, localVelocity.Z).Length(), walkSpeed, sprintSpeed, weights.Crouch, prone);
		PoseBody(delta, hipsY, hipsZ, posture.LeanM, aimYawDeg, aimPitchDeg);
		if (_held is null)
		{
			_skel.SetBonePoseRotation(_upperArmL, _armDownL);
			_skel.SetBonePoseRotation(_upperArmR, _armDownR);
		}
	}
}
