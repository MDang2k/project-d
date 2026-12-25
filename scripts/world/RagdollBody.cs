using System.Collections.Generic;
using System.Linq;
using Godot;

namespace ProjectD;

/// <summary>
/// A dead character (death and ragdoll spec s1): a copy of its skeleton and meshes in the pose it died in, falling as
/// rigid boxes on joints. When it comes to rest the physics is removed and only the posed meshes stay. The living
/// character is left alone, so nothing animates the body. A character without a skeleton tips over as one capsule.
/// </summary>
/// <remarks>
/// The boxes are plain rigid bodies with server joints instead of a PhysicalBoneSimulator3D: the joint frames can then
/// be given from the rest pose, so a knee keeps its real limits when the character dies crouched.
/// </remarks>
public partial class RagdollBody : Node3D
{
	/// <summary>Physics layer 7: bodies on the ground. Bullets hit it; living characters, sight rays and grenade shields do not.</summary>
	public const uint Layer = 1u << 6;

	private sealed record Piece(RagdollPiece Spec, int Bone, RigidBody3D Body);

	private readonly List<Piece> _pieces = new();
	private readonly List<Rid> _joints = new();
	private RagdollTuning _t = RagdollTuning.Default;
	private SettleDetector _settle = null!;
	private Skeleton3D? _skel;
	private Transform3D[] _pose = System.Array.Empty<Transform3D>();
	private RigidBody3D? _capsule;
	private RigidBody3D? _weapon;
	private ItemInstance? _weaponItem;
	private Vector3 _velocity;
	private HitForce? _hit;
	private Stance _stance;
	private int _nudged;

	/// <summary>Still falling (physics running).</summary>
	public bool Active { get; private set; }

	/// <summary>Middle of the torso, world space: where the body is searched.</summary>
	public Vector3 Chest { get; private set; }

	/// <summary>Copies what a dying character looks like right now. Add the result to the tree, then call <see cref="Fall"/>.</summary>
	/// <param name="visual">The character's body node: a rig with a skeleton, or placeholder meshes.</param>
	/// <param name="weapon">The held weapon; it drops beside the body. For show: the real one is in the body's inventory.</param>
	/// <param name="hit">The blow it died of; null when it bled out or froze (it just collapses).</param>
	public static RagdollBody Of(Node3D visual, Node3D? weapon, ItemInstance? weaponItem, Vector3 velocity, Stance stance, HitForce? hit)
	{
		var body = new RagdollBody { Name = "Ragdoll", TopLevel = true, _velocity = velocity, _stance = stance, _hit = hit, _weaponItem = weaponItem, _t = RagdollConfig.Tuning };
		if (visual.FindChildren("*", "Skeleton3D", true, false).FirstOrDefault() is Skeleton3D source)
			body.CopySkeleton(source, weapon);
		else
			body.CopyCapsule(visual);
		if (weapon is not null)
			body.CopyWeapon(weapon);
		return body;
	}

	/// <summary>Dev: drops a copy of a body shot in the chest (tests/test_ragdoll.gd; GDScript cannot pass a <see cref="HitForce"/>).</summary>
	public RagdollBody DebugDrop(Node parent, Node3D visual, Vector3 bullet, bool simulate)
	{
		var body = Of(visual, null, null, Vector3.Zero, Stance.Stand,
			bullet == Vector3.Zero ? null : new HitForce(BodyPart.Thorax, bullet, visual.GlobalPosition + Vector3.Up * 1.3f));
		parent.AddChild(body);
		body.Fall(RagdollConfig.Tuning, simulate);
		return body;
	}

	// --- copying the character ---------------------------------------------------------------

	private void CopySkeleton(Skeleton3D source, Node3D? weapon)
	{
		_pose = PoseOnScreen(source);
		_skel = new Skeleton3D { Name = "Skeleton3D", Transform = source.GlobalTransform };
		for (var i = 0; i < source.GetBoneCount(); i++)
		{
			_skel.AddBone(source.GetBoneName(i));
			_skel.SetBoneParent(i, source.GetBoneParent(i));
			_skel.SetBoneRest(i, source.GetBoneRest(i));
		}
		foreach (var child in source.GetChildren())
		{
			if (child is MeshInstance3D { Skin: not null } mesh)
				_skel.AddChild(mesh.Duplicate(0));
			else if (child is BoneAttachment3D mount) // things that hang on a bone, like the placeholder backpack
			{
				var copy = new BoneAttachment3D { BoneName = mount.BoneName };
				_skel.AddChild(copy);
				CopyMeshes(mount, copy, weapon);
			}
		}
		AddChild(_skel);
		ApplyPose();
		Chest = _skel.Transform * _pose[_skel.FindBone("Chest")].Origin;
	}

	/// <summary>
	/// Every bone as last drawn, in the skeleton's frame. The arm and foot IK are only in the bone poses while the skeleton
	/// updates, so an update is run here and read from inside.
	/// </summary>
	private static Transform3D[] PoseOnScreen(Skeleton3D skel)
	{
		var pose = new Transform3D[skel.GetBoneCount()];
		void Read()
		{
			for (var i = 0; i < pose.Length; i++)
				pose[i] = skel.GetBoneGlobalPose(i).Orthonormalized();
		}
		Read();
		skel.SkeletonUpdated += Read;
		skel.Notification((int)Skeleton3D.NotificationUpdateSkeleton);
		skel.SkeletonUpdated -= Read;
		return pose;
	}

	private void CopyCapsule(Node3D visual)
	{
		var height = 1.7f * visual.GlobalBasis.Y.Length(); // the placeholder is squashed when it crouches
		_capsule = NewBody("Capsule", 80f, new Transform3D(visual.GlobalBasis.Orthonormalized(), visual.GlobalPosition + Vector3.Up * height * 0.5f));
		_capsule.AddChild(new CollisionShape3D { Shape = new CapsuleShape3D { Radius = 0.22f, Height = Mathf.Max(height, 0.5f) } });
		CopyMeshes(visual, _capsule, null, new Transform3D(Basis.Identity, Vector3.Down * height * 0.5f).ScaledLocal(visual.GlobalBasis.Scale));
		AddChild(_capsule);
		Chest = _capsule.Position;
	}

	private void CopyWeapon(Node3D weapon)
	{
		_weapon = NewBody("DroppedWeapon", 4f, weapon.GlobalTransform.Orthonormalized());
		if (CopyMeshes(weapon, _weapon, null) is { } bounds)
			_weapon.AddChild(new CollisionShape3D
			{
				Shape = new BoxShape3D { Size = bounds.Size.Max(Vector3.One * 0.04f) },
				Position = bounds.GetCenter(),
			});
		AddChild(_weapon);
	}

	/// <summary>Copies the visible meshes below a node, keeping their places; returns their bounds, null when there are none.</summary>
	private static Aabb? CopyMeshes(Node3D from, Node3D to, Node3D? skip, Transform3D? offset = null)
	{
		Aabb? bounds = null;
		var toLocal = (offset ?? Transform3D.Identity) * from.GlobalTransform.AffineInverse();
		foreach (var node in from.FindChildren("*", "MeshInstance3D", true, false))
		{
			var mesh = (MeshInstance3D)node;
			if (mesh.Mesh is null || !mesh.IsVisibleInTree() || (skip is not null && skip.IsAncestorOf(mesh)))
				continue;
			var copy = new MeshInstance3D
			{
				Mesh = mesh.Mesh, MaterialOverride = mesh.MaterialOverride, CastShadow = mesh.CastShadow,
				Transform = toLocal * mesh.GlobalTransform,
			};
			for (var i = 0; i < mesh.Mesh.GetSurfaceCount(); i++)
				copy.SetSurfaceOverrideMaterial(i, mesh.GetSurfaceOverrideMaterial(i));
			to.AddChild(copy);
			var box = copy.Transform * mesh.GetAabb();
			bounds = bounds?.Merge(box) ?? box;
		}
		return bounds;
	}

	private RigidBody3D NewBody(string name, float mass, Transform3D at) => new()
	{
		Name = name, Mass = mass, Transform = at, CollisionLayer = Layer, CollisionMask = 1u | Layer,
		LinearVelocity = _velocity, AngularDamp = _t.AngularDamp, LinearDamp = 0.1f,
		PhysicsMaterialOverride = new PhysicsMaterial { Friction = _t.Friction },
	};

	// --- falling -----------------------------------------------------------------------------

	/// <summary>Starts the fall, or lies the body down at once when <paramref name="simulate"/> is false.</summary>
	public void Fall(RagdollTuning tuning, bool simulate)
	{
		_t = tuning;
		_settle = new SettleDetector(tuning);
		if (!simulate)
		{
			LieDown();
			Freeze();
			return;
		}
		if (_skel is not null)
		{
			BuildPieces(_skel);
			BuckleKnees(_skel);
		}
		else if (_capsule is not null)
			_capsule.AngularVelocity = new Vector3(GD.Randf() - 0.5f, 0f, GD.Randf() - 0.5f).Normalized() * 1.2f; // or it stands on its end
		Push();
		Active = true;
	}

	private void BuildPieces(Skeleton3D skel)
	{
		var boxes = RagdollShapes.Of(skel);
		var toWorld = skel.GlobalTransform;
		foreach (var spec in RagdollPlan.Pieces(_t))
		{
			var bone = spec.Bones.Select(b => skel.FindBone(b)).FirstOrDefault(b => b >= 0, -1);
			if (bone < 0)
				continue;
			var body = NewBody(spec.Name, spec.MassKg, toWorld * _pose[bone]);
			_pieces.Add(new Piece(spec, bone, body));
		}
		// every bone's box goes to the piece it moves with: a hand to the forearm, the shoulders to the chest
		var rest = Enumerable.Range(0, skel.GetBoneCount()).Select(i => skel.GetBoneGlobalRest(i).Orthonormalized()).ToArray();
		for (var bone = 0; bone < rest.Length; bone++)
		{
			if (!boxes.TryGetValue(skel.GetBoneName(bone), out var box))
				continue;
			var owner = OwnerOf(skel, bone);
			var place = rest[owner.Bone].AffineInverse() * rest[bone];
			owner.Body.AddChild(new CollisionShape3D
			{
				Shape = new BoxShape3D { Size = box.Size.Max(Vector3.One * 0.04f) },
				Transform = place * new Transform3D(Basis.Identity, box.GetCenter()),
			});
		}
		foreach (var piece in _pieces)
		{
			if (piece.Body.GetChildCount() == 0) // a bone no vertex follows
				piece.Body.AddChild(new CollisionShape3D { Shape = new SphereShape3D { Radius = 0.06f } });
			AddChild(piece.Body);
		}
		// ponytail: a body's own pieces pass through each other (their boxes overlap at the joints); the joint limits keep the shape
		for (var a = 0; a < _pieces.Count; a++)
			for (var b = a + 1; b < _pieces.Count; b++)
				_pieces[a].Body.AddCollisionExceptionWith(_pieces[b].Body);
		foreach (var piece in _pieces.Where(p => p.Spec.Joint != RagdollJoint.None))
			Join(_pieces.First(p => p.Spec.Name == piece.Spec.Parent), piece, rest, skel);
	}

	private Piece OwnerOf(Skeleton3D skel, int bone)
	{
		for (var b = bone; b >= 0; b = skel.GetBoneParent(b))
			if (_pieces.FirstOrDefault(p => p.Bone == b) is { } piece)
				return piece;
		return _pieces[0];
	}

	/// <summary>Joins a piece to its parent, with the limits measured from the rest pose and not from the pose it died in.</summary>
	private void Join(Piece parent, Piece child, Transform3D[] rest, Skeleton3D skel)
	{
		var at = rest[child.Bone].Origin;
		var next = Enumerable.Range(0, rest.Length).FirstOrDefault(i => skel.GetBoneParent(i) == child.Bone, -1);
		var limb = next >= 0 && rest[next].Origin.DistanceTo(at) > 0.01f ? (rest[next].Origin - at).Normalized() : rest[child.Bone].Basis.Y;
		var joint = PhysicsServer3D.JointCreate();
		_joints.Add(joint);

		Transform3D Local(Piece piece, Basis frame) => rest[piece.Bone].AffineInverse() * new Transform3D(frame, at);

		if (child.Spec.Joint == RagdollJoint.Hinge)
		{
			var frame = RagdollPlan.FrameZ(RagdollPlan.HingeAxis(limb, child.Spec.Bend));
			PhysicsServer3D.JointMakeHinge(joint, parent.Body.GetRid(), Local(parent, frame), child.Body.GetRid(), Local(child, frame));
			PhysicsServer3D.HingeJointSetFlag(joint, PhysicsServer3D.HingeJointFlag.UseLimit, true);
			PhysicsServer3D.HingeJointSetParam(joint, PhysicsServer3D.HingeJointParam.LimitLower, Mathf.DegToRad(-child.Spec.SwingDeg)); // the server measures parent against child
			PhysicsServer3D.HingeJointSetParam(joint, PhysicsServer3D.HingeJointParam.LimitUpper, Mathf.DegToRad(3f));
		}
		else
		{
			var frame = RagdollPlan.FrameX(limb);
			var centre = child.Spec.Centre == Vector3.Zero ? Quaternion.Identity : RagdollPlan.Between(limb, child.Spec.Centre);
			PhysicsServer3D.JointMakeConeTwist(joint, parent.Body.GetRid(), Local(parent, new Basis(centre) * frame), child.Body.GetRid(), Local(child, frame));
			PhysicsServer3D.ConeTwistJointSetParam(joint, PhysicsServer3D.ConeTwistJointParam.SwingSpan, Mathf.DegToRad(child.Spec.SwingDeg));
			PhysicsServer3D.ConeTwistJointSetParam(joint, PhysicsServer3D.ConeTwistJointParam.TwistSpan, Mathf.DegToRad(child.Spec.TwistDeg));
		}
	}

	/// <summary>The legs give way, one more than the other, so nobody dies standing or folds over straight legs.</summary>
	private void BuckleKnees(Skeleton3D skel)
	{
		var forward = -skel.GlobalBasis.Orthonormalized().Z;
		foreach (var shin in _pieces.Where(p => p.Spec.Name.StartsWith("Shin")))
		{
			var thigh = _pieces.First(p => p.Spec.Name == shin.Spec.Parent);
			var knee = shin.Body.GlobalPosition; // a piece's origin is its upper joint
			var speed = forward * _t.KneeBuckle * (0.5f + GD.Randf());
			shin.Body.ApplyImpulse(speed * shin.Spec.MassKg);
			thigh.Body.ApplyImpulse(speed * thigh.Spec.MassKg, knee - thigh.Body.GlobalPosition);
		}
	}

	private void Push()
	{
		if (_hit is not { } hit)
		{
			Tip(); // nothing pushed it, or it sits down on the spot
			return;
		}
		var impulse = DeathImpulse.Of(hit, _t);
		if (_capsule is not null)
		{
			_capsule.ApplyImpulse(impulse, hit.At - _capsule.GlobalPosition);
			return;
		}
		var struck = _pieces.Where(p => p.Spec.Part == hit.Part || (hit.Part == BodyPart.Thorax && p.Spec.Name == "Chest"))
			.DefaultIfEmpty(_pieces[0]).MinBy(p => p.Body.GlobalPosition.DistanceSquaredTo(hit.At))!;
		var (part, rest) = DeathImpulse.Split(impulse, struck.Spec.MassKg, _t.MaxKick);
		struck.Body.ApplyImpulse(part, hit.At - struck.Body.GlobalPosition);
		_pieces.First(p => p.Spec.Name == "Chest").Body.ApplyCentralImpulse(rest);
	}

	/// <summary>Tips the upper body over some way.</summary>
	private void Tip()
	{
		var tip = Vector3.Back.Rotated(Vector3.Up, GD.Randf() * Mathf.Tau) * _t.Topple;
		foreach (var piece in _pieces.Where(p => p.Spec.Name is "Chest" or "Neck"))
			piece.Body.ApplyCentralImpulse(tip * piece.Spec.MassKg);
	}

	/// <summary>A body that stopped half standing or sitting gets its legs taken away and falls on; true when it did.</summary>
	private bool Nudge()
	{
		if (_skel is null)
			return false;
		var down = GetWorld3D().DirectSpaceState.IntersectRay(PhysicsRayQueryParameters3D.Create(Chest, Chest + Vector3.Down * 3f, 1u));
		var top = _pieces.Where(p => p.Spec.Name is "Chest" or "Neck").Max(p => p.Body.GlobalPosition.Y); // sitting, only the neck is high
		if (down.Count == 0 || !ProppedBody.NeedsNudge(top - down["position"].AsVector3().Y, _nudged, _t))
			return false;
		_nudged++;
		_settle = new SettleDetector(_t);
		BuckleKnees(_skel);
		Tip();
		return true;
	}

	/// <summary>A bullet hit something: if that is a body still falling, it gives it a small push.</summary>
	public static void BulletHit(GodotObject collider, Vector3 velocity, Vector3 at)
	{
		if (collider is RigidBody3D body && body.GetParent() is RagdollBody ragdoll)
			body.ApplyImpulse(DeathImpulse.Split(velocity * ragdoll._t.BodyHitFactor, body.Mass, ragdoll._t.MaxKick).Part, at - body.GlobalPosition);
	}

	public override void _PhysicsProcess(double delta)
	{
		if (!Active)
			return;
		if (_skel is not null)
			FollowPieces(_skel);
		else if (_capsule is not null)
			Chest = _capsule.GlobalPosition;
		var fastest = _capsule?.LinearVelocity.Length() ?? _pieces.Max(p => p.Body.LinearVelocity.Length());
		if (_settle.Update((float)delta, fastest) && !Nudge())
			Freeze();
	}

	/// <summary>Bones from the boxes: turns only (the joints hold the lengths), except the hips, which carry the place.</summary>
	private void FollowPieces(Skeleton3D skel)
	{
		var toSkel = skel.GlobalTransform.AffineInverse();
		var before = _pose;
		_pose = (Transform3D[])before.Clone();
		for (var i = 0; i < _pose.Length; i++) // parents come first in every skeleton
		{
			var parent = skel.GetBoneParent(i);
			var local = parent < 0 ? before[i] : before[parent].AffineInverse() * before[i];
			_pose[i] = parent < 0 ? local : _pose[parent] * local;
			if (_pieces.FirstOrDefault(p => p.Bone == i) is { } piece)
			{
				var moved = (toSkel * piece.Body.GlobalTransform).Orthonormalized();
				_pose[i] = new Transform3D(moved.Basis, parent < 0 ? moved.Origin : _pose[i].Origin);
			}
		}
		ApplyPose();
		Chest = _pieces.First(p => p.Spec.Name == "Chest").Body.GlobalPosition;
	}

	private void ApplyPose()
	{
		for (var i = 0; i < _pose.Length; i++)
		{
			var parent = _skel!.GetBoneParent(i);
			var local = (parent < 0 ? _pose[i] : _pose[parent].AffineInverse() * _pose[i]).Orthonormalized();
			_skel.SetBonePosePosition(i, local.Origin);
			_skel.SetBonePoseRotation(i, local.Basis.GetRotationQuaternion());
		}
	}

	// --- at rest -----------------------------------------------------------------------------

	/// <summary>Puts the body on the ground in a stored pose, without a fall.</summary>
	private void LieDown()
	{
		var from = _skel is { } s ? s.GlobalTransform * _pose[s.FindBone("Hips")].Origin : _capsule!.GlobalPosition;
		var hit = GetWorld3D().DirectSpaceState.IntersectRay(PhysicsRayQueryParameters3D.Create(from, from + Vector3.Down * 20f, 1u));
		var floor = hit.Count > 0 ? hit["position"].AsVector3() : from + Vector3.Down * 0.9f;
		var slope = new Basis(hit.Count > 0 ? RagdollPlan.Between(Vector3.Up, hit["normal"].AsVector3()) : Quaternion.Identity);
		var facing = (_skel ?? (Node3D)_capsule!).GlobalBasis.Orthonormalized();
		var push = _hit is { } h ? facing.Inverse() * DeathImpulse.Of(h, _t) : Vector3.Zero;
		var pose = SlumpPoses.Pick(_stance, push);
		var turn = slope * facing * new Basis(SlumpPoses.Lying(pose));
		var hips = floor + slope.Y * (pose == SlumpPose.Side ? 0.18f : 0.14f);
		if (_skel is null)
		{
			_capsule!.GlobalTransform = new Transform3D(turn, floor + slope.Y * 0.22f);
			Chest = _capsule.GlobalPosition;
			return;
		}
		_skel.GlobalTransform = new Transform3D(turn, hips - turn * _skel.GetBoneGlobalRest(_skel.FindBone("Hips")).Origin);
		var bends = SlumpPoses.Bends(pose);
		for (var i = 0; i < _pose.Length; i++)
		{
			var parent = _skel.GetBoneParent(i);
			var rest = _skel.GetBoneRest(i).Orthonormalized();
			if (bends.TryGetValue(_skel.GetBoneName(i), out var deg))
			{
				var parentRest = parent < 0 ? Quaternion.Identity : _skel.GetBoneGlobalRest(parent).Basis.GetRotationQuaternion();
				var bend = Quaternion.FromEuler(new Vector3(Mathf.DegToRad(deg.X), Mathf.DegToRad(deg.Y), Mathf.DegToRad(deg.Z)));
				rest.Basis = new Basis(BoneFrame.Pose(parentRest, rest.Basis.GetRotationQuaternion(), bend));
			}
			_pose[i] = parent < 0 ? rest : _pose[parent] * rest;
		}
		ApplyPose();
		Chest = _skel.GlobalTransform * _pose[_skel.FindBone("Chest")].Origin;
	}

	/// <summary>Ends the physics: the pose stays, the boxes and joints go.</summary>
	private void Freeze()
	{
		Active = false;
		FreeJoints();
		foreach (var piece in _pieces)
			piece.Body.QueueFree();
		_pieces.Clear();
		foreach (var loose in new[] { _capsule, _weapon })
		{
			if (loose is null)
				continue;
			// the weapon of a body that lay down at once still has to reach the ground
			if (loose == _weapon && _settle.ElapsedS <= 0f)
				continue;
			loose.Freeze = true;
			loose.CollisionLayer = 0;
			loose.CollisionMask = 0;
		}
		SetPhysicsProcess(false);
		GD.Print($"BODY at rest after {_settle.ElapsedS:0.0} s at {Chest.X:0.0},{Chest.Y:0.00},{Chest.Z:0.0}");
	}

	/// <summary>The dropped weapon disappears once someone has taken the real one.</summary>
	public void SyncWeapon(CharacterInventory? gear)
	{
		if (_weapon is { Visible: true } && _weaponItem is not null && gear?.AllItems().Contains(_weaponItem) != true)
			_weapon.Visible = false;
	}

	private void FreeJoints()
	{
		foreach (var joint in _joints)
			PhysicsServer3D.FreeRid(joint);
		_joints.Clear();
	}

	public override void _ExitTree() => FreeJoints();
}
