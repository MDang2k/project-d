using System;
using System.Linq;
using Godot;

namespace ProjectD;

/// <summary>
/// Runs one raid in a map scene: the timer, extraction zones and the outcome (GDD s15). Thin node
/// around <see cref="RaidSession"/>; the map scene or test range binds the player and listens to
/// <see cref="Ended"/>.
/// </summary>
public partial class RaidManager : Node
{
	[Export] public RaidConfig? Config { get; set; }

	private RaidSession? _session;
	private Player? _player;

	public RaidSession Session => _session ?? throw new InvalidOperationException("Raid not started");
	public bool IsRunning => _session?.IsActive ?? false;

	/// <summary>The raid is over. The gear is untouched: <see cref="RaidEnd"/> settles it (RaidLevel calls it).</summary>
	public event Action<RaidOutcome>? Ended;

	/// <summary>Starts the countdown for this player. Zones are read from the tree at this point.</summary>
	public void Start(Player player)
	{
		_player = player;
		FoundInRaid.OnRaidStart(player.Inventory.Inventory); // before the raid-start save, so a crash still knows
		var cfg = Config ?? new RaidConfig();
		var zones = GetTree().GetNodesInGroup("extraction_zones").OfType<ExtractionZone>().Select(z => z.ToSpec());
		_session = new RaidSession(cfg.DurationS, zones);
		_session.Ended += OnEnded;
		player.Health.Died += OnPlayerDied;
	}

	/// <summary>
	/// The raid ends at the end of this step, not inside the damage: only then is it known who fired (<see cref="ProjectileManager.Hit"/>
	/// comes after the damage) and where the player fell.
	/// </summary>
	private void OnPlayerDied(BodyPart _) => CallDeferred(nameof(EndByDeath));

	private void EndByDeath() => _session?.PlayerDied();

	private void OnEnded(RaidOutcome outcome)
	{
		if (_player is null)
			return;
		_player.Health.Died -= OnPlayerDied;
		Ended?.Invoke(outcome);
	}

	public override void _PhysicsProcess(double delta)
	{
		if (_session is not { IsActive: true } session || _player is null or { IsDead: true })
			return;
		string? zoneId = null;
		var pos = _player.GlobalPosition;
		foreach (var zone in GetTree().GetNodesInGroup("extraction_zones").OfType<ExtractionZone>())
		{
			if (zone.Contains(pos))
			{
				zoneId = zone.ZoneId;
				break;
			}
		}
		var inv = _player.Inventory.Inventory;
		session.Update((float)delta, zoneId, id => inv.AllItems().Any(i => i.Spec.Id == id),
			() => MoneyLedger.Count(inv.StorageGrids),
			id => GetTree().GetNodesInGroup("extraction_zones").OfType<ExtractionZone>().FirstOrDefault(z => z.ZoneId == id)?.Heli.State ?? HeliState.NotCalled);
	}
}
