using System;
using System.Collections.Generic;
using System.Linq;
using System.Text;
using Godot;

namespace ProjectD;

/// <summary>Draws the item being dragged on top of every panel.</summary>
public partial class DragOverlay : Control
{
	public Func<(ItemInstance Item, Vector2 TopLeft)?>? Source { get; set; }

	public DragOverlay()
	{
		MouseFilter = MouseFilterEnum.Ignore;
		SetAnchorsPreset(LayoutPreset.FullRect);
	}

	public override void _Draw()
	{
		if (Source?.Invoke() is not { } held)
			return;
		var size = new Vector2(held.Item.Width * GridView.Cell, held.Item.Height * GridView.Cell);
		ItemIcon.Draw(this, held.Item, new Rect2(held.TopLeft, size), ThemeDB.FallbackFont);
	}
}

/// <summary>
/// Tarkov-style inventory screen (GDD s10, s18): drag and drop between grids and equipment slots,
/// R rotates the held item, double-click uses or equips, tooltips show size, weight and stats.
/// The raid keeps running while it is open. Placeholder UI art.
/// </summary>
public partial class InventoryScreen : CanvasLayer
{
	private Player _player = null!;
	private Control _root = null!;
	private VBoxContainer _content = null!;
	private Label _header = null!;
	private PanelContainer _tooltip = null!;
	private Label _tooltipText = null!;
	private DragOverlay _drag = null!;
	private HealthPanel _health = null!;
	private FieldStripPanel _strip = null!;
	private readonly InventoryPanel _panel = new();

	private LootContainer? _container;
	private ProgressBar? _searchBar;
	private Label? _searchLabel;

	public bool IsOpen => _root.Visible;
	public LootContainer? Container => _container;

	/// <summary>Opens the inventory with a world container beside it and starts searching it.</summary>
	public void OpenWithContainer(LootContainer container)
	{
		if (!IsOpen && !GrenadePutAway())
			return;
		_container?.Model.StopSearch();
		_container = container;
		container.Model.StartSearch();
		if (IsOpen)
			Rebuild();
		else
			Open();
	}

	public void Bind(Player player)
	{
		_player = player;
		_strip = new FieldStripPanel(player, Toggle);
		_root.AddChild(_strip);
		var modify = new Button { Text = "Modify weapon" };
		modify.SetAnchorsPreset(Control.LayoutPreset.TopRight);
		modify.OffsetLeft = -170f;
		modify.OffsetTop = 28f;
		modify.OffsetRight = -28f;
		modify.Pressed += _strip.Toggle;
		_root.AddChild(modify);
		player.Inventory.Changed += () =>
		{
			if (IsOpen)
				Rebuild();
			_strip.Rebuild();
		};
	}

	public override void _Ready()
	{
		Layer = 5;
		_root = new Control { Visible = false, MouseFilter = Control.MouseFilterEnum.Stop };
		_root.SetAnchorsPreset(Control.LayoutPreset.FullRect);
		AddChild(_root);
		var dim = new ColorRect { Color = new Color(0f, 0f, 0f, 0.6f), MouseFilter = Control.MouseFilterEnum.Ignore };
		dim.SetAnchorsPreset(Control.LayoutPreset.FullRect);
		_root.AddChild(dim);

		var margin = new MarginContainer { MouseFilter = Control.MouseFilterEnum.Ignore };
		margin.SetAnchorsPreset(Control.LayoutPreset.FullRect);
		foreach (var side in new[] { "left", "right", "top", "bottom" })
			margin.AddThemeConstantOverride($"margin_{side}", 24);
		_root.AddChild(margin);
		_content = new VBoxContainer { MouseFilter = Control.MouseFilterEnum.Ignore };
		margin.AddChild(_content);

		_tooltipText = new Label();
		_tooltip = new PanelContainer { Visible = false, MouseFilter = Control.MouseFilterEnum.Ignore };
		_tooltip.AddChild(_tooltipText);
		_root.AddChild(_tooltip);

		_drag = new DragOverlay { Source = () => _panel.HeldForDraw(GetViewport().GetMousePosition()) };
		_root.AddChild(_drag);
	}

	public override void _Input(InputEvent @event)
	{
		if (@event.IsActionPressed("inventory") && !@event.IsEcho())
		{
			Toggle();
			GetViewport().SetInputAsHandled();
			return;
		}
		if (!IsOpen)
			return;
		switch (@event)
		{
			case InputEventKey { Pressed: true, PhysicalKeycode: Key.R, Echo: false } when _panel.Held is not null:
				_panel.Rotate();
				_drag.QueueRedraw();
				GetViewport().SetInputAsHandled();
				break;
			case InputEventKey { Pressed: true, PhysicalKeycode: Key.Escape }:
				Close();
				GetViewport().SetInputAsHandled();
				break;
			case InputEventKey { Pressed: true, Echo: false } when _panel.Held is null && TryBindQuickUse(@event):
				GetViewport().SetInputAsHandled();
				break;
			case InputEventMouseButton { ButtonIndex: MouseButton.Right, Pressed: true } when _panel.Held is null
				&& _panel.ItemAt(GetViewport().GetMousePosition()) is { } read && read.Item.Spec.Category == ItemCategory.Knowledge:
				_player.StartRead(read.Item); // right-click a document to read it
				GetViewport().SetInputAsHandled();
				break;
			case InputEventMouseButton { ButtonIndex: MouseButton.Right, Pressed: true } when _panel.Held is null
				&& _panel.ItemAt(GetViewport().GetMousePosition()) is { } flare && flare.Item.Spec.Id == "signal_flare":
				_player.UseFlare(flare.Item); // right-click a flare to fire it
				GetViewport().SetInputAsHandled();
				break;
			case InputEventMouseButton { ButtonIndex: MouseButton.Left } mb:
				if (mb.Pressed)
					OnPress(mb.GlobalPosition, mb.DoubleClick);
				else
					OnRelease(mb.GlobalPosition);
				GetViewport().SetInputAsHandled();
				break;
			case InputEventMouseMotion mm:
				OnMove(mm.GlobalPosition);
				break;
		}
	}

	/// <summary>Hover an item and press 4-7 to bind it to that quick-use slot.</summary>
	private bool TryBindQuickUse(InputEvent e)
	{
		for (var slot = 0; slot < QuickUseBar.SlotCount; slot++)
		{
			if (!e.IsActionPressed($"quick_use_{slot + 1}"))
				continue;
			if (_panel.ItemAt(GetViewport().GetMousePosition()) is not { } hit
				|| ItemDb.Data(hit.Item.Spec.Id)?.Payload is not (MedicalData or ConsumableData or GrenadeData))
				return true;
			_player.QuickUse.Bind(slot, hit.Item.Spec.Id);
			_tooltipText.Text = GameText.Get("msg.quickuse.bound", GameText.ItemName(hit.Item.Spec.Id), slot + 4);
			_tooltip.Visible = true;
			return true;
		}
		return false;
	}

	public void Toggle()
	{
		if (IsOpen)
			Close();
		else
			Open();
	}

	/// <summary>
	/// The grenade in hand is an inventory item, so the screen only opens with empty hands: a safe grenade goes back at
	/// once; with the pin out the pin goes back first (open again after), and a cooked one must be thrown.
	/// </summary>
	private bool GrenadePutAway() => !_player.GrenadeInHand || _player.TryPutGrenadeAway();

	private void Open()
	{
		if (!GrenadePutAway())
			return;
		Sfx.Play2D(this, "ui_open");
		_root.Visible = true;
		Input.MouseMode = Input.MouseModeEnum.Visible;
		Rebuild();
	}

	/// <summary>Closes only the container column (player walked away), keeping the inventory open.</summary>
	public void CloseContainer()
	{
		_container?.Model.StopSearch();
		_container = null;
		if (IsOpen)
			Rebuild();
	}

	/// <summary>Closes the inventory when it is open.</summary>
	public void CloseAll()
	{
		if (IsOpen)
			Close();
	}

	private void Close()
	{
		_strip.Visible = false;
		_container?.Model.StopSearch();
		_container = null;
		CancelDrag();
		_tooltip.Visible = false;
		_root.Visible = false;
		Input.MouseMode = Input.MouseModeEnum.Captured;
	}

	public override void _Process(double delta)
	{
		if (!IsOpen)
			return;
		_header.Text = $"Weight {_player.TotalCarriedKg:0.0} kg ({_player.Tier})   |   Drag to move, R rotate, " +
			"double-click use, equip or unload, drop ammo on a magazine to load, " +
			"release over empty space to drop, Tab or Esc close.   " +
			_player.LoaderStatus;
		if (_container is not null && _searchBar is not null && _searchLabel is not null)
		{
			var m = _container.Model;
			_searchBar.Value = m.Progress * 100.0;
			_searchLabel.Text = m.FullyRevealed ? "Search complete" : $"Searching... {m.HiddenCount} unknown";
		}
		_panel.QueueRedraw();
		_health.QueueRedraw();
	}

	// --- layout ---------------------------------------------------------------------------------

	private void Rebuild()
	{
		foreach (var child in _content.GetChildren())
			child.QueueFree();
		_panel.Clear();
		var inv = _player.Inventory.Inventory;

		_header = new Label();
		_content.AddChild(_header);

		var columns = new HBoxContainer { MouseFilter = Control.MouseFilterEnum.Ignore };
		columns.AddThemeConstantOverride("separation", 18);
		_content.AddChild(columns);

		// Left: equipment slots.
		columns.AddChild(_panel.Equipment(inv));

		// Middle: health screen (the body column takes its place while searching a body).
		_health = new HealthPanel();
		_health.Bind(_player.Health);
		if (_container?.Body is null)
		{
			var mid = new VBoxContainer();
			mid.AddChild(new Label { Text = "Health" });
			mid.AddChild(_health);
			columns.AddChild(mid);
		}

		// Right: carrying grids.
		var right = new VBoxContainer();
		right.AddThemeConstantOverride("separation", 6);
		_panel.AddCarried(right, inv);
		columns.AddChild(right);

		if (_container is { Body: { } body })
			columns.AddChild(BuildBodyColumn(_container, body));
		else if (_container is not null)
		{
			var box = new VBoxContainer();
			box.AddThemeConstantOverride("separation", 6);
			box.AddChild(new Label { Text = _container.Title });
			_searchLabel = new Label();
			box.AddChild(_searchLabel);
			_searchBar = new ProgressBar
			{
				MinValue = 0, MaxValue = 100, ShowPercentage = false,
				CustomMinimumSize = new Vector2(220f, 12f),
			};
			box.AddChild(_searchBar);
			var model = _container.Model;
			box.AddChild(_panel.Grid(model.Grid, "Container", item => !model.IsRevealed(item), foreign: true));
			columns.AddChild(box);
		}

		_drag.MoveToFront();
		_tooltip.MoveToFront();
	}

	/// <summary>
	/// A searched body (GDD s10): its equipment slots are visible at once, its pockets, rig and backpack
	/// fill in while the search runs. Drag from here into your own inventory.
	/// </summary>
	private VBoxContainer BuildBodyColumn(LootContainer container, CharacterInventory body)
	{
		var box = new VBoxContainer();
		box.AddThemeConstantOverride("separation", 4);
		box.AddChild(new Label { Text = container.Title });
		_searchLabel = new Label();
		box.AddChild(_searchLabel);
		_searchBar = new ProgressBar
		{
			MinValue = 0, MaxValue = 100, ShowPercentage = false,
			CustomMinimumSize = new Vector2(220f, 12f),
		};
		box.AddChild(_searchBar);
		var model = container.Model;

		SlotView BodySlot(EquipSlot slot, float w, float h) => _panel.Slot(slot, body, w, h, body);

		GridView BodyGrid(InventoryGrid grid, string title) => _panel.Grid(grid, title, item => !model.IsRevealed(item), foreign: true);

		box.AddChild(InventoryPanel.Row(BodySlot(EquipSlot.Head, 64, 64), BodySlot(EquipSlot.Vest, 64, 64),
			BodySlot(EquipSlot.Rig, 64, 64), BodySlot(EquipSlot.Backpack, 64, 64)));
		box.AddChild(BodySlot(EquipSlot.Primary, 264, 64));
		box.AddChild(InventoryPanel.Row(BodySlot(EquipSlot.Pistol, 64, 64), BodySlot(EquipSlot.Melee, 64, 64)));
		var pockets = new HBoxContainer();
		foreach (var p in body.Pockets)
			pockets.AddChild(BodyGrid(p, "Body pocket"));
		box.AddChild(new Label { Text = "Pockets" });
		box.AddChild(pockets);
		foreach (var (slot, title) in new[] { (EquipSlot.Rig, "Rig"), (EquipSlot.Backpack, "Backpack") })
		{
			if (body.InSlot(slot) is not { } worn)
				continue;
			box.AddChild(new Label { Text = $"{title}: {GameText.ItemName(worn.Spec.Id)}" });
			foreach (var g in worn.Grids)
				box.AddChild(BodyGrid(g, title));
		}
		return box;
	}

	// --- dragging -------------------------------------------------------------------------------

	private void OnPress(Vector2 pos, bool doubleClick)
	{
		if (_panel.ItemAt(pos) is not { } hit)
			return;
		if (doubleClick)
		{
			CancelDrag();
			DoQuickAction(hit.Item, hit.From, hit.Body);
			return;
		}
		_panel.Grab(hit);
		_tooltip.Visible = false;
		_drag.QueueRedraw();
	}

	private void OnRelease(Vector2 pos)
	{
		if (_panel.Held is not { } item)
			return;
		var result = _panel.Release(pos, _player.Inventory.Inventory);
		// Ammo dropped on a magazine loads it over time instead of moving the stack.
		if (result.Kind == TransferKind.LoadMagazine)
			_player.TryLoadMagazine(result.Magazine!, item);
		var done = result.IsDone;
		if (result.Kind == TransferKind.Refused && !OverAnyPanel(pos) && _panel.HeldBody is null)
			done = DropHeld(item, _panel.HeldFrom);
		_panel.EndDrag(done);
		_drag.QueueRedraw();
		if (done)
			_player.Inventory.NotifyChanged();
	}

	private bool OverAnyPanel(Vector2 pos)
		=> _panel.OverAny(pos) || (_health.IsInsideTree() && _health.GetGlobalRect().HasPoint(pos));

	/// <summary>Releasing an item over empty space drops it on the ground (a pickup you can search).</summary>
	private bool DropHeld(ItemInstance item, ItemLocation from)
	{
		var inv = _player.Inventory.Inventory;
		if (from.Slot is { } slot)
		{
			if (inv.InSlot(slot) != item)
				return false;
			inv.Remove(item);
		}
		else if (from.Grid is { } grid)
		{
			if (!grid.Remove(item))
				return false;
		}
		else
		{
			return false;
		}
		_player.DropItem(item);
		return true;
	}

	private void CancelDrag()
	{
		_panel.EndDrag(false);
		_drag.QueueRedraw();
	}

	private void DoQuickAction(ItemInstance item, ItemLocation from, CharacterInventory? body = null)
	{
		var inv = _player.Inventory.Inventory;
		var action = InventoryActions.Quick(inv, item, from);
		// Double-click on a worn item of a searched body takes it into your storage or equips it; on something in a
		// world container it takes it, unless it is gear to equip.
		var foreign = from.Grid is { } sourceGrid && _panel.IsForeign(sourceGrid);
		if ((body is not null && from.Slot is not null) || (foreign && action.Kind != QuickActionKind.Equip))
		{
			if (InventoryTransfer.Take(inv, item, from, body).IsDone)
				_player.Inventory.NotifyChanged();
			return;
		}
		var changed = false;
		switch (action.Kind)
		{
			case QuickActionKind.Equip:
				changed = inv.TryEquipFrom(item, from, action.Slot!.Value);
				break;
			case QuickActionKind.Unequip:
				changed = inv.TryUnequip(action.Slot!.Value);
				break;
			case QuickActionKind.Use:
				_player.UseItem(item);
				break;
			case QuickActionKind.Unload:
				_player.TryUnloadMagazine(item);
				break;
		}
		if (changed)
			_player.Inventory.NotifyChanged();
	}

	// --- dev helpers (used by scripted runs) ---------------------------------------------------

	/// <summary>Dev: drags the first item with this id to a grid cell as if done with the mouse.</summary>
	public bool DebugDragToGrid(string itemId, int gridIndex, int cellX, int cellY)
	{
		if (!IsOpen)
			Open();
		foreach (var g in _panel.Grids)
		{
			var item = g.Grid.Items.FirstOrDefault(i => i.Spec.Id == itemId);
			if (item is null || g.Grid.PositionOf(item) is not { } p)
				continue;
			if (gridIndex < 0 || gridIndex >= _panel.Grids.Count)
				return false;
			var from = g.GlobalPosition + new Vector2(p.X + 0.5f, p.Y + 0.5f) * GridView.Cell;
			var target = _panel.Grids[gridIndex];
			var to = target.GlobalPosition + new Vector2(cellX + 0.5f, cellY + 0.5f) * GridView.Cell;
			OnPress(from, false);
			OnRelease(to);
			return true;
		}
		return false;
	}

	/// <summary>Dev: drags the first item with this id out of every panel and releases it.</summary>
	public bool DebugDropOut(string itemId)
	{
		if (!IsOpen)
			Open();
		foreach (var g in _panel.Grids)
		{
			var item = g.Grid.Items.FirstOrDefault(i => i.Spec.Id == itemId);
			if (item is null || g.Grid.PositionOf(item) is not { } p)
				continue;
			var from = g.GlobalPosition + new Vector2(p.X + 0.5f, p.Y + 0.5f) * GridView.Cell;
			OnPress(from, false);
			OnRelease(new Vector2(1500f, 900f));
			return true;
		}
		return false;
	}

	/// <summary>Dev: double-clicks a worn slot of the open body (takes the item into your storage).</summary>
	public bool DebugTakeFromBody(EquipSlot slot)
	{
		foreach (var (view, _) in _panel.BodySlots)
		{
			if (view.Slot != slot || view.Item is null)
				continue;
			OnPress(view.GlobalPosition + view.Size * 0.5f, true);
			return true;
		}
		return false;
	}

	/// <summary>Dev: drags a worn body item to a grid of yours by index (see DebugDescribeGrids).</summary>
	public bool DebugDragBodySlotToGrid(EquipSlot slot, int gridIndex, int cellX, int cellY)
	{
		foreach (var (view, _) in _panel.BodySlots)
		{
			if (view.Slot != slot || view.Item is null || gridIndex < 0 || gridIndex >= _panel.Grids.Count)
				continue;
			var target = _panel.Grids[gridIndex];
			OnPress(view.GlobalPosition + view.Size * 0.5f, false);
			OnRelease(target.GlobalPosition + new Vector2(cellX + 0.5f, cellY + 0.5f) * GridView.Cell);
			return true;
		}
		return false;
	}

	/// <summary>Dev: how the grid views are ordered (index, title, size).</summary>
	public string DebugDescribeGrids()
		=> string.Join("; ", _panel.Grids.Select((g, i) => $"{i}:{g.Title} {g.Grid.Width}x{g.Grid.Height}"));

	// --- tooltip --------------------------------------------------------------------------------

	private void OnMove(Vector2 pos)
	{
		if (_panel.Held is not null)
		{
			_drag.QueueRedraw();
			return;
		}
		if (_panel.ItemAt(pos) is not { } hit)
		{
			_tooltip.Visible = false;
			return;
		}
		_tooltipText.Text = Describe(hit.Item);
		_tooltip.Visible = true;
		_tooltip.Position = pos + new Vector2(16f, 16f);
	}

	public static string Describe(ItemInstance item)
	{
		var data = ItemDb.Data(item.Spec.Id);
		var sb = new StringBuilder();
		sb.Append(GameText.ItemName(item.Spec.Id));
		if (item.Count > 1)
			sb.Append($"  x{item.Count}");
		sb.Append($"\nSize {item.Spec.Width}x{item.Spec.Height}   Weight {item.WeightKg:0.00} kg");
		switch (data?.Payload)
		{
			case WeaponData w:
				sb.Append($"\n{w.Ammo?.Caliber}  {w.RoundsPerMinute:0} rpm  mag {w.MagazineCapacity}");
				break;
			case ArmorData a:
				var dur = item.Durability < 0f ? a.MaxDurability : item.Durability;
				sb.Append($"\nTier {a.Tier}  durability {dur:0}/{a.MaxDurability:0}");
				break;
			case MedicalData m:
				sb.Append($"\n{m.Kind}  use time {m.UseTimeS:0.#} s");
				break;
			case ConsumableData c:
				sb.Append($"\nEnergy +{c.Energy:0}  Hydration +{c.Hydration:0}  use time {c.UseTimeS:0.#} s");
				break;
			case MeleeData me:
				sb.Append($"\nDamage {me.Damage:0}  range {me.Range:0.0} m  ignores armor");
				break;
			case AmmoData am:
				sb.Append($"\n{am.Caliber}  damage {am.Damage:0}  penetration {am.PenetrationTier}  {am.MuzzleVelocity:0} m/s"
					+ (am.Dispersion != 0f ? $"  dispersion {am.Dispersion * 100f:+0;-0}%" : ""));
				break;
		}
		if (item.Spec.MagazineCapacity > 0)
			sb.Append(AmmoDisplay.ShowCounts
				? $"\n{item.Spec.Caliber}  rounds {item.Rounds.Count}/{item.Spec.MagazineCapacity}"
				: $"\n{item.Spec.Caliber}  capacity {item.Spec.MagazineCapacity}");
		if (item.Spec.Grids is { Count: > 0 })
			sb.Append("\nStorage " + string.Join(" + ", item.Spec.Grids.Select(g => $"{g.Width}x{g.Height}")));
		return sb.ToString();
	}
}
