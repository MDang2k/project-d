using System.Collections.Generic;
using System.Linq;
using Godot;

namespace ProjectD;

/// <summary>The player's own death: the body falls as a ragdoll like any other and a <see cref="DeathCam"/> shows it.</summary>
public partial class Player
{
	private DeathCam? _deathCam;
	private RagdollBody? _deadBody;
	private List<CanvasLayer> _hiddenUi = new();

	/// <summary>The death camera is still running; the result screen waits for it.</summary>
	public bool ShowingDeath => _deathCam is { Done: false };

	/// <summary>Runs inside the killing damage, before the raid takes the gear: the body keeps what was worn and held.</summary>
	private void OnDied()
	{
		IsSprinting = false;
		_screen.CloseAll();
		DebugView = DebugCameraView.FirstPerson;
		if (Weapon is { } held)
		{
			held.CanFire = false;
			held.TriggerHeld = false;
		}
		_body.ShowHead(true); // hidden from the player's own camera while alive
		_deadBody = RagdollBody.Of(_body, Weapon, null, Velocity, Stance, Health.Incoming);
		SetPresent(false);
		GetParent().AddChild(_deadBody);
		_deadBody.Fall(RagdollConfig.Tuning, true); // the player's body does not count toward the limits of the map
		var hit = Health.Cause is DamageCause.Hit or DamageCause.Grenade ? Health.LastHit : null;
		_deathCam = DeathCam.Play(this, _camera, GlobalPosition, GlobalRotation.Y, _deadBody, hit?.Velocity);
		ScreenEffects.Get(this)?.SetGas(0f);
		ScreenEffects.Get(this)?.SetBurn(0f);
	}

	/// <summary>Healed by a test range: back into the head.</summary>
	private void Revive()
	{
		_deathCam?.QueueFree();
		_deathCam = null;
		if (IsInstanceValid(_deadBody))
			_deadBody?.QueueFree();
		_deadBody = null;
		SetPresent(true);
		_body.ShowHead(false);
		_camera.Current = true;
		ScreenEffects.Get(this)?.StopDeafness();
	}

	/// <summary>Takes the living player out of the world while the body lies there, or puts them back.</summary>
	private void SetPresent(bool present)
	{
		_body.Visible = present;
		if (Weapon is not null)
			Weapon.Visible = present;
		_collision.SetDeferred(CollisionShape3D.PropertyName.Disabled, !present || _noclip);
		CollisionLayer = present ? 1u : 0u; // at once, or the ragdoll starts inside the capsule
		SetHitboxes(present && !_noclip);
		if (!present)
			_hiddenUi = GetChildren().OfType<CanvasLayer>().Where(l => l.Visible).ToList();
		foreach (var layer in _hiddenUi)
			layer.Visible = present;
	}

	private void SetHitboxes(bool on)
	{
		foreach (var area in _hitboxRoot.GetChildren().OfType<HitboxArea>())
			area.CollisionLayer = on ? 1u << 4 : 0u;
	}

	/// <summary>Dev: a deadly bullet to the head from this side, through the same path as a real one.</summary>
	public void DebugDie(Vector3 from, Rid shooter)
	{
		if (GetTree().GetFirstNodeInGroup("projectiles") is not ProjectileManager projectiles)
			return;
		var head = _hitboxRoot.GetChildren().OfType<HitboxArea>().First(a => a.Part == BodyPart.Head).GlobalPosition;
		var way = (head - from).Normalized();
		projectiles.Spawn(new AmmoType("dev", 9999f, 6, 800f), head - way * 0.6f, way, shooter, new Godot.Collections.Array<Rid> { shooter, GetRid() });
	}
}
