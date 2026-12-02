using Godot;

namespace ProjectD;

/// <summary>
/// Tuning for player movement (GDD s6). Numbers are placeholders to tune in playtest.
/// Per-tier arrays are indexed by <see cref="WeightTier"/>: Light, Moderate, Heavy, Overloaded.
/// </summary>
[GlobalClass]
public partial class PlayerConfig : Resource
{
	[ExportGroup("Speeds (m/s)")]
	[Export] public float WalkSpeed { get; set; } = 2.8f;
	[Export] public float SprintSpeed { get; set; } = 5.2f;
	[Export] public float CrouchSpeed { get; set; } = 1.6f;
	[Export] public float CrouchSprintSpeed { get; set; } = 3.0f;
	[Export] public float ProneSpeed { get; set; } = 0.7f;

	[ExportGroup("Inertia (m/s^2)")]
	[Export] public float Acceleration { get; set; } = 10f;
	[Export] public float Deceleration { get; set; } = 14f;
	/// <summary>Fraction of acceleration available while airborne.</summary>
	[Export] public float AirControl { get; set; } = 0.2f;

	[ExportGroup("Jump")]
	[Export] public float JumpVelocity { get; set; } = 4.2f;
	[Export] public float JumpStaminaCost { get; set; } = 12f;

	[ExportGroup("Weapon ergonomics")]
	/// <summary>How much low or high ergonomics (around 50) changes handling; 0.3 means +-30% at the extremes.</summary>
	[Export] public float ErgoAdsTimeSwing { get; set; } = 0.3f;
	[Export] public float ErgoSwaySwing { get; set; } = 0.2f;
	[Export] public float ErgoStaminaSwing { get; set; } = 0.3f;

	public ErgonomicsTuning ToErgonomicsTuning() => new(ErgoAdsTimeSwing, ErgoSwaySwing, ErgoStaminaSwing);

	[ExportGroup("Noise and faction")]
	/// <summary>Which side the player is on (decides who is hostile); the story picks it later.</summary>
	[Export] public Faction PlayerFaction { get; set; } = Faction.AlliedPmc;
	/// <summary>How far footsteps carry, metres, by movement.</summary>
	[Export] public float FootstepWalkRadius { get; set; } = 7f;
	[Export] public float FootstepSprintRadius { get; set; } = 16f;
	[Export] public float FootstepCrouchRadius { get; set; } = 2.5f;
	[Export] public float FootstepProneRadius { get; set; } = 1f;
	[Export] public float StepIntervalWalkS { get; set; } = 0.55f;
	[Export] public float StepIntervalSprintS { get; set; } = 0.33f;

	[ExportGroup("Stances")]
	[Export] public float StandHeight { get; set; } = 1.8f;
	[Export] public float CrouchHeight { get; set; } = 1.4f;
	[Export] public float ProneHeight { get; set; } = 0.6f;
	[Export] public float CapsuleRadius { get; set; } = 0.3f;
	[Export] public float StandEyeHeight { get; set; } = 1.65f;
	[Export] public float CrouchEyeHeight { get; set; } = 1.25f;
	[Export] public float ProneEyeHeight { get; set; } = 0.4f;
	/// <summary>Eye height change speed in m/s.</summary>
	[Export] public float EyeHeightSpeed { get; set; } = 4f;

	[ExportGroup("Weight tiers")]
	/// <summary>Carried kg at which Moderate, Heavy, Overloaded begin.</summary>
	[Export] public float[] TierThresholdsKg { get; set; } = WeightTuning.Default.ThresholdsKg;
	[Export] public float[] TierSpeedMult { get; set; } = WeightTuning.Default.SpeedMult;
	[Export] public float[] TierAccelMult { get; set; } = WeightTuning.Default.AccelMult;
	[Export] public float[] TierTurnMult { get; set; } = WeightTuning.Default.TurnMult;
	[Export] public float[] TierStaminaDrainMult { get; set; } = WeightTuning.Default.StaminaDrainMult;
	[Export] public float[] TierStaminaRecoveryMult { get; set; } = WeightTuning.Default.StaminaRecoveryMult;
	/// <summary>Highest tier index that may still sprint (1 = Moderate).</summary>
	[Export] public int SprintMaxTier { get; set; } = 1;

	[ExportGroup("Stamina")]
	[Export] public float LegsMax { get; set; } = 100f;
	[Export] public float ArmsMax { get; set; } = 100f;
	[Export] public float SprintDrainPerS { get; set; } = 9f;
	[Export] public float RecoveryPerS { get; set; } = 8f;
	[Export] public float RecoveryDelayS { get; set; } = 1f;
	/// <summary>After running out, the pool must refill to this value before use resumes.</summary>
	[Export] public float ResumeThreshold { get; set; } = 20f;

	[ExportGroup("Lean")]
	/// <summary>Sideways head shift in metres at full lean.</summary>
	[Export] public float LeanDistance { get; set; } = 0.4f;
	[Export] public float LeanRollDeg { get; set; } = 12f;
	/// <summary>Lean units per second (full lean takes 1 / speed s).</summary>
	[Export] public float LeanSpeed { get; set; } = 6f;
	/// <summary>Roll pivot height as a fraction of eye height (waist).</summary>
	[Export] public float LeanPivotFraction { get; set; } = 0.55f;
	/// <summary>Clearance kept between head and wall when leaning.</summary>
	[Export] public float LeanWallMargin { get; set; } = 0.2f;

	[ExportGroup("Free look")]
	[Export] public float FreeLookYawDeg { get; set; } = 110f;
	[Export] public float FreeLookPitchDeg { get; set; } = 60f;
	[Export] public float FreeLookReturnDegS { get; set; } = 360f;

	[ExportGroup("Mantle")]
	/// <summary>Steps and curbs up to this height are walked over instead of stopping the body (stairs are 0.18 m).</summary>
	[Export] public float StepHeight { get; set; } = 0.3f;
	/// <summary>Seconds the camera takes to catch up after the body steps up or down a stair (smooths the climb).</summary>
	[Export] public float StepSmoothS { get; set; } = 0.2f;
	[Export] public float MantleMinHeight { get; set; } = 0.3f;
	[Export] public float MantleMaxHeight { get; set; } = 1.3f;
	[Export] public float MantleReach { get; set; } = 0.8f;
	/// <summary>How far past the ledge edge the player lands.</summary>
	[Export] public float MantleTopDepth { get; set; } = 0.4f;
	[Export] public float MantleDurationS { get; set; } = 0.7f;
	[Export] public float MantleStaminaCost { get; set; } = 15f;

	[ExportGroup("Body (placeholder)")]
	/// <summary>Hips-to-eye distance when upright; keeps the head under the camera and the feet on the floor
	/// (the smooth Allied rig: hips rest 0.80 m, eyes 1.65 m).</summary>
	[Export] public float TorsoToEyeHeight { get; set; } = 0.85f;
	[Export] public float UpperArmLength { get; set; } = 0.32f;
	[Export] public float ForearmLength { get; set; } = 0.30f;
	[Export] public float ProneHipsHeight { get; set; } = 0.15f;
	/// <summary>How far behind the camera the hips sit when prone (body lies forward).</summary>
	[Export] public float ProneBodyBack { get; set; } = 0.7f;
	[Export] public float CrouchThighDeg { get; set; } = 80f;
	[Export] public float CrouchShinDeg { get; set; } = 100f;
	/// <summary>Chest yaw to the right while holding a weapon (bladed stance) so the left hand reaches GripLeft.</summary>
	[Export] public float HoldChestTwistDeg { get; set; } = 25f;
	/// <summary>How far the whole body (hips and up) sits behind the camera when not prone.</summary>
	[Export] public float BodyBack { get; set; } = 0.1f;
	/// <summary>Share of the wrist roll the ForearmTwist bones take while holding a weapon (0 = all in the wrist).</summary>
	[Export] public float ForearmTwistShare { get; set; } = 0.5f;
	/// <summary>Share of the wrist roll the whole forearm takes first (rigs with twist bones only).</summary>
	[Export] public float ForearmRollShare { get; set; } = 0.333f;
	/// <summary>How far the hanging arms (no weapon) tilt out from the body so they clear the torso, degrees.</summary>
	[Export] public float ArmHangOutDeg { get; set; } = 10f;
	/// <summary>Held item position relative to the head (camera pitch node).</summary>
	[Export] public Vector3 HeldItemOffset { get; set; } = new(0.111f, -0.22f, -0.177f);
	[Export] public Vector3 GripRightOffset { get; set; } = new(0f, -0.04f, 0.12f);
	[Export] public Vector3 GripLeftOffset { get; set; } = new(0f, -0.03f, -0.15f);
	[Export] public Vector3 ElbowHintRight { get; set; } = new(0.45f, -0.55f, 0.05f);
	[Export] public Vector3 ElbowHintLeft { get; set; } = new(-0.4417f, -0.9547f, -0.2009f);
	/// <summary>Left elbow hint while aiming, blended in with the sights (designer pose 2026-11-29).</summary>
	[Export] public Vector3 AdsElbowHintLeft { get; set; } = new(-1.1179f, -0.3535f, -0.2699f);
	/// <summary>How the support hand moves off the weapon's grip marker while aiming, weapon space.</summary>
	[Export] public Vector3 AdsSupportHandOffset { get; set; } = new(0.0228f, -0.0107f, 0.0055f);
	/// <summary>How the support hand turns from the grip marker's rotation while aiming, weapon space.</summary>
	[Export] public Quaternion AdsSupportHandTurn { get; set; } = new(0.1275f, 0.1061f, -0.0856f, 0.9824f);
	/// <summary>How the firing hand turns from the grip marker's rotation while aiming, weapon space.</summary>
	[Export] public Quaternion AdsGripHandTurn { get; set; } = new(0.0583f, -0.0181f, 0.0819f, 0.9948f);

	[ExportGroup("Handling")]
	[Export] public float HipFovDeg { get; set; } = 75f;
	[Export] public float AdsFovDeg { get; set; } = 58f;
	/// <summary>Zoom while aiming a weapon without a magnifying optic (iron sights, red dot): the aim FOV is
	/// AdsFovDeg / this. Makes up for the sights sitting further from the eye.</summary>
	[Export] public float AdsIronZoom { get; set; } = 1.2f;
	/// <summary>Mouse sensitivity multiplier at full ADS.</summary>
	[Export] public float AdsSensitivityMult { get; set; } = 0.55f;
	/// <summary>Distance of the rear sight from the eye at full ADS, metres.</summary>
	[Export] public float AdsEyeRelief { get; set; } = 0.394f;
	/// <summary>Eye relief for optics without their own value (animation spec s2.3, tune).</summary>
	[Export] public float AdsEyeReliefOptic { get; set; } = 0.22f;
	/// <summary>Camera view bob: 0 off, 1 default, up to 1.5 (animation spec s4.6).</summary>
	[Export] public float ViewBobScale { get; set; } = 1f;
	/// <summary>How far the gun lags behind a turn of the view, before weight and ergonomics (animation spec s4.2).</summary>
	[Export] public float InertiaLag { get; set; } = 0.35f;
	[Export] public float BreathHoldDrainPerS { get; set; } = 12f;
	[Export] public float CrouchSwayMult { get; set; } = 0.75f;
	[Export] public float ProneSwayMult { get; set; } = 0.5f;
	[Export] public float ExhaustionSwayGain { get; set; } = 1.5f;
	[Export] public float MoveSwayGain { get; set; } = 1.2f;
	[Export] public float AdsSwayMult { get; set; } = 0.6f;
	[Export] public float BreathHoldSwayMult { get; set; } = 0.1f;
	[Export] public float WeightSwayPerKg { get; set; } = 0.04f;
	[Export] public float CrouchRecoilMult { get; set; } = 0.85f;
	[Export] public float ProneRecoilMult { get; set; } = 0.65f;
	[Export] public float AdsRecoilMult { get; set; } = 0.8f;
	/// <summary>Hip-fire cone (degrees) of a weapon with hip stability 50; scaled by the rating, closed by aiming.</summary>
	[Export] public float HipSpreadDeg { get; set; } = 2.5f;

	[ExportGroup("Support (rest and bipod)")]
	[Export] public float RestMinHeight { get; set; } = 0.45f;
	[Export] public float RestMaxHeight { get; set; } = 1.5f;
	[Export] public float RestSurfaceMinNormalY { get; set; } = 0.7f;
	/// <summary>How far below the weapon a surface may be to rest on it, metres.</summary>
	[Export] public float RestReach { get; set; } = 0.5f;
	/// <summary>How far above the weapon a surface may be (weapon pushed into a low wall), metres.</summary>
	[Export] public float RestUpReach { get; set; } = 0.25f;
	/// <summary>Largest visual shift when the weapon settles onto a surface, metres.</summary>
	[Export] public float RestSnapMax { get; set; } = 0.25f;
	/// <summary>How fast the weapon eases onto or off a rest surface, metres per second.</summary>
	[Export] public float RestSnapSpeed { get; set; } = 1.2f;
	/// <summary>Looking down further than this releases the rest so the weapon can pull back from the surface.</summary>
	[Export] public float RestMaxPitchDownDeg { get; set; } = 28f;
	/// <summary>Extra degrees of look-down tolerated once resting (stops flicker at the limit).</summary>
	[Export] public float RestPitchHysteresisDeg { get; set; } = 5f;
	[Export] public float RestBlendTimeS { get; set; } = 0.25f;
	[Export] public float SupportMoveSpeedLimit { get; set; } = 0.6f;
	[Export] public float BipodYawLimitDeg { get; set; } = 30f;
	[Export] public float RestedSwayMult { get; set; } = 0.15f;
	[Export] public float BipodSwayMult { get; set; } = 0.05f;
	[Export] public float RestedRecoilMult { get; set; } = 0.5f;
	[Export] public float BipodRecoilMult { get; set; } = 0.3f;

	[ExportGroup("Variable height (hold C + wheel)")]
	/// <summary>Height change per wheel notch, as a fraction of the stand-to-crouch range.</summary>
	[Export] public float HeightWheelStep { get; set; } = 0.1f;

	[ExportGroup("Weapon clearance (spring arm)")]
	[Export] public float ClearanceRadius { get; set; } = 0.07f;
	[Export] public float ClearanceMargin { get; set; } = 0.04f;
	[Export] public float ClearanceMaxRetract { get; set; } = 0.4f;
	[Export] public float ClearanceMaxTiltDeg { get; set; } = 25f;
	[Export] public float ClearanceInSpeed { get; set; } = 4f;
	[Export] public float ClearanceOutSpeed { get; set; } = 2.5f;
	[Export] public float ClearanceFireBlockFraction { get; set; } = 0.6f;

	[ExportGroup("Magazines")]
	/// <summary>Seconds to load or unload one round from the inventory (GDD s7).</summary>
	[Export] public float MagLoadSecondsPerRound { get; set; } = 0.2f;

	[ExportGroup("Melee")]
	/// <summary>Radius of the swing-assist sphere at the end of reach, metres.</summary>
	[Export] public float MeleeAssistRadius { get; set; } = 0.3f;

	[ExportGroup("Look")]
	[Export] public float MouseSensitivity { get; set; } = 0.0022f;
	[Export] public float SprintTurnMult { get; set; } = 0.6f;
	[Export] public float PitchLimitDeg { get; set; } = 85f;

	public WeightTuning ToWeightTuning() => new(
		TierThresholdsKg, TierSpeedMult, TierAccelMult, TierTurnMult,
		TierStaminaDrainMult, TierStaminaRecoveryMult, SprintMaxTier);

	public HandlingTuning ToHandlingTuning() => new(
		CrouchSwayMult, ProneSwayMult, ExhaustionSwayGain, MoveSwayGain, AdsSwayMult,
		BreathHoldSwayMult, WeightSwayPerKg, CrouchRecoilMult, ProneRecoilMult, AdsRecoilMult,
		RestedSwayMult, BipodSwayMult, RestedRecoilMult, BipodRecoilMult);

	[ExportGroup("Throwing")]
	/// <summary>Overhand throw speeds by stance and the underhand lob, m/s (throwables spec s2).</summary>
	[Export] public float ThrowStandSpeed { get; set; } = 20f;
	[Export] public float ThrowCrouchSpeed { get; set; } = 17f;
	[Export] public float ThrowProneSpeed { get; set; } = 10f;
	[Export] public float ThrowUnderhandSpeed { get; set; } = 6f;
	/// <summary>Seconds of wind-up for a full overhand throw; released at once it gives the minimum share.</summary>
	[Export] public float ThrowWindUpS { get; set; } = 0.5f;
	[Export] public float ThrowMinWindUp { get; set; } = 0.6f;
	[Export] public float ThrowUpBiasDeg { get; set; } = 15f;
	[Export] public float ThrowUnderhandBiasDeg { get; set; } = 2f;
	/// <summary>Seconds to put the pin back.</summary>
	[Export] public float GrenadePinBackS { get; set; } = 1.2f;
	/// <summary>How far AI hear the pin pull and the spoon release, metres.</summary>
	[Export] public float GrenadePinNoiseM { get; set; } = 10f;
	[Export] public float GrenadeSpoonNoiseM { get; set; } = 6f;

	public ThrowTuning ToThrowTuning() => new(ThrowStandSpeed, ThrowCrouchSpeed, ThrowProneSpeed, ThrowUnderhandSpeed,
		ThrowWindUpS, ThrowMinWindUp, ThrowUpBiasDeg, ThrowUnderhandBiasDeg, GrenadePinBackS, GrenadePinNoiseM, GrenadeSpoonNoiseM);

	public ClearanceTuning ToClearanceTuning() => new(
		ClearanceMargin, ClearanceMaxRetract, ClearanceMaxTiltDeg, ClearanceInSpeed,
		ClearanceOutSpeed, ClearanceFireBlockFraction);

	public SupportTuning ToSupportTuning() => new(
		RestMinHeight, RestMaxHeight, RestSurfaceMinNormalY, RestBlendTimeS,
		SupportMoveSpeedLimit, BipodYawLimitDeg);

	public MovementTuning ToMovementTuning() => new(
		WalkSpeed, SprintSpeed, CrouchSpeed, CrouchSprintSpeed, ProneSpeed,
		Acceleration, Deceleration, AirControl,
		StandHeight, CrouchHeight, ProneHeight,
		StandEyeHeight, CrouchEyeHeight, ProneEyeHeight);
}
