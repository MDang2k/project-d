using Godot;

namespace ProjectD;

/// <summary>Ragdoll and body tuning (death and ragdoll spec s4), saved as data/animation/ragdoll.tres.</summary>
[GlobalClass]
public partial class RagdollConfig : Resource
{
	private static readonly RagdollTuning D = RagdollTuning.Default;
	private static RagdollTuning? _loaded;

	[ExportGroup("Push")]
	[Export] public float BulletFactor { get; set; } = D.BulletFactor;
	[Export] public float BodyHitFactor { get; set; } = D.BodyHitFactor;
	[Export] public float MeleeImpulse { get; set; } = D.MeleeImpulse;
	[Export] public float MaxKick { get; set; } = D.MaxKick;

	/// <summary>How hard the knees give way at death, m/s at the knee.</summary>
	[Export] public float KneeBuckle { get; set; } = D.KneeBuckle;
	/// <summary>How fast the chest tips when no blow pushed the body (it bled out), m/s.</summary>
	[Export] public float Topple { get; set; } = D.Topple;

	[ExportGroup("Settling")]
	[Export] public float SettleSpeed { get; set; } = D.SettleSpeed;
	[Export] public float SettleS { get; set; } = D.SettleS;
	[Export] public float TimeoutS { get; set; } = D.TimeoutS;
	/// <summary>A body at rest with its chest or neck higher than this over the ground gets a nudge, metres.</summary>
	[Export] public float ProppedM { get; set; } = D.ProppedM;
	[Export] public int MaxNudges { get; set; } = D.MaxNudges;

	[ExportGroup("Limits on the map")]
	[Export] public int MaxBodies { get; set; } = D.MaxBodies;
	[Export] public int MaxActive { get; set; } = D.MaxActive;
	[Export] public float FadeS { get; set; } = D.FadeS;

	[ExportGroup("Death camera")]
	[Export] public float CamBackM { get; set; } = D.CamBackM;
	[Export] public float CamUpM { get; set; } = D.CamUpM;
	[Export] public float CamRaiseS { get; set; } = D.CamRaiseS;
	[Export] public float CamTurnS { get; set; } = D.CamTurnS;
	[Export] public float CamTotalS { get; set; } = D.CamTotalS;
	[Export] public float CamFadeS { get; set; } = D.CamFadeS;
	[Export] public float CamEndPitchDeg { get; set; } = D.CamEndPitchDeg;

	[ExportGroup("Mass")]
	[Export] public float HipsKg { get; set; } = D.HipsKg;
	[Export] public float SpineKg { get; set; } = D.SpineKg;
	[Export] public float ChestKg { get; set; } = D.ChestKg;
	[Export] public float HeadKg { get; set; } = D.HeadKg;
	[Export] public float ArmKg { get; set; } = D.ArmKg;
	[Export] public float ForearmKg { get; set; } = D.ForearmKg;
	[Export] public float ThighKg { get; set; } = D.ThighKg;
	[Export] public float ShinKg { get; set; } = D.ShinKg;

	[ExportGroup("Joints")]
	[Export] public float SpineSwingDeg { get; set; } = D.SpineSwingDeg;
	[Export] public float NeckSwingDeg { get; set; } = D.NeckSwingDeg;
	[Export] public float ShoulderSwingDeg { get; set; } = D.ShoulderSwingDeg;
	[Export] public float HipSwingDeg { get; set; } = D.HipSwingDeg;
	[Export] public float ElbowDeg { get; set; } = D.ElbowDeg;
	[Export] public float KneeDeg { get; set; } = D.KneeDeg;
	[Export] public float AngularDamp { get; set; } = D.AngularDamp;
	[Export] public float Friction { get; set; } = D.Friction;

	/// <summary>The project's tuning, loaded once.</summary>
	public static RagdollTuning Tuning => _loaded ??= (GD.Load<RagdollConfig>("res://data/animation/ragdoll.tres") ?? new RagdollConfig()).ToTuning();

	public RagdollTuning ToTuning() => new()
	{
		BulletFactor = BulletFactor, BodyHitFactor = BodyHitFactor, MeleeImpulse = MeleeImpulse, MaxKick = MaxKick, KneeBuckle = KneeBuckle, Topple = Topple,
		SettleSpeed = SettleSpeed, SettleS = SettleS, TimeoutS = TimeoutS, ProppedM = ProppedM, MaxNudges = MaxNudges,
		MaxBodies = MaxBodies, MaxActive = MaxActive, FadeS = FadeS,
		CamBackM = CamBackM, CamUpM = CamUpM, CamRaiseS = CamRaiseS, CamTurnS = CamTurnS, CamTotalS = CamTotalS, CamFadeS = CamFadeS, CamEndPitchDeg = CamEndPitchDeg,
		HipsKg = HipsKg, SpineKg = SpineKg, ChestKg = ChestKg, HeadKg = HeadKg,
		ArmKg = ArmKg, ForearmKg = ForearmKg, ThighKg = ThighKg, ShinKg = ShinKg,
		SpineSwingDeg = SpineSwingDeg, NeckSwingDeg = NeckSwingDeg, ShoulderSwingDeg = ShoulderSwingDeg, HipSwingDeg = HipSwingDeg,
		ElbowDeg = ElbowDeg, KneeDeg = KneeDeg, AngularDamp = AngularDamp, Friction = Friction,
	};
}
