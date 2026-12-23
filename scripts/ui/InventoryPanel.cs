using System;
using System.Collections.Generic;
using System.Linq;
using Godot;

namespace ProjectD;

/// <summary>
/// The grid and slot views and the drag state shared by the raid inventory screen and the hub (inventory transfer spec
/// s3). A screen lays the views out where it likes, forwards press, release and move, and decides what a drop outside
/// every panel means. The move rules live in <see cref="InventoryTransfer"/>.
/// </summary>
public sealed class InventoryPanel
{
	/// <summary>An item under the cursor; <see cref="Body"/> is the searched body owning that worn slot, if any.</summary>
	public readonly record struct Hit(ItemInstance Item, ItemLocation From, Vector2 Offset, CharacterInventory? Body);

	private readonly List<GridView> _grids = new();
	private readonly List<SlotView> _slots = new();
	private readonly Dictionary<SlotView, CharacterInventory> _bodySlots = new();
	private readonly HashSet<InventoryGrid> _foreignGrids = new();
	private bool _heldWasRotated;
	private Vector2 _grabOffset;

	public IReadOnlyList<GridView> Grids => _grids;
	public IReadOnlyDictionary<SlotView, CharacterInventory> BodySlots => _bodySlots;
	public ItemInstance? Held { get; private set; }
	public ItemLocation HeldFrom { get; private set; }
	/// <summary>The searched body the held item comes from (a worn slot of it); null otherwise.</summary>
	public CharacterInventory? HeldBody { get; private set; }

	public void Clear()
	{
		_grids.Clear();
		_slots.Clear();
		_bodySlots.Clear();
		_foreignGrids.Clear();
	}

	/// <summary>A grid of a world container or a searched body: taking from it is a take, not a move.</summary>
	public bool IsForeign(InventoryGrid grid) => _foreignGrids.Contains(grid);

	public static HBoxContainer Row(params Control[] children)
	{
		var row = new HBoxContainer();
		foreach (var c in children)
			row.AddChild(c);
		return row;
	}

	/// <param name="body">Set for a searched body's slot (it only gives).</param>
	public SlotView Slot(EquipSlot slot, CharacterInventory inv, float w, float h, CharacterInventory? body = null)
	{
		var view = new SlotView(slot, inv, new Vector2(w, h)) { Dragged = () => Held };
		_slots.Add(view);
		if (body is not null)
			_bodySlots[view] = body;
		return view;
	}

	/// <param name="foreign">A world container's or a searched body's grid.</param>
	public GridView Grid(InventoryGrid grid, string title, Func<ItemInstance, bool>? isHidden = null, bool foreign = false)
	{
		var view = new GridView(grid, title) { Dragged = () => Held, IsHidden = isHidden };
		_grids.Add(view);
		if (foreign)
			_foreignGrids.Add(grid);
		return view;
	}

	/// <summary>The player's equipment column.</summary>
	public VBoxContainer Equipment(CharacterInventory inv)
	{
		var equip = new VBoxContainer();
		equip.AddChild(new Label { Text = "Equipment" });
		equip.AddChild(Row(Slot(EquipSlot.Head, inv, 90, 90), Slot(EquipSlot.Vest, inv, 90, 90)));
		equip.AddChild(Row(Slot(EquipSlot.Rig, inv, 90, 70), Slot(EquipSlot.Backpack, inv, 90, 70)));
		equip.AddChild(Slot(EquipSlot.Primary, inv, 280, 90));
		equip.AddChild(Slot(EquipSlot.Secondary, inv, 280, 90));
		equip.AddChild(Row(Slot(EquipSlot.Pistol, inv, 90, 70), Slot(EquipSlot.Melee, inv, 90, 90)));
		equip.AddChild(Slot(EquipSlot.SecureContainer, inv, 90, 90));
		return equip;
	}

	/// <summary>The player's pockets, rig, backpack and secure container grids.</summary>
	public void AddCarried(Container parent, CharacterInventory inv)
	{
		parent.AddChild(new Label { Text = "Pockets" });
		var pockets = new HBoxContainer();
		foreach (var p in inv.Pockets)
			pockets.AddChild(Grid(p, "Pocket"));
		parent.AddChild(pockets);
		foreach (var (slot, title) in new[] { (EquipSlot.Rig, "Rig"), (EquipSlot.Backpack, "Backpack"), (EquipSlot.SecureContainer, "Secure container") })
		{
			if (inv.InSlot(slot) is not { } item)
				continue;
			parent.AddChild(new Label { Text = $"{title}: {GameText.ItemName(item.Spec.Id)}" });
			foreach (var g in item.Grids)
				parent.AddChild(Grid(g, title));
		}
	}

	/// <summary>A view inside a scroll container only counts where the container is actually visible.</summary>
	private static bool Reachable(Control view, Vector2 pos)
	{
		if (!view.GetGlobalRect().HasPoint(pos))
			return false;
		for (var n = view.GetParent(); n is not null; n = n.GetParent())
		{
			if (n is ScrollContainer sc && !sc.GetGlobalRect().HasPoint(pos))
				return false;
		}
		return true;
	}

	public bool OverAny(Vector2 pos) => _grids.Any(g => Reachable(g, pos)) || _slots.Any(s => Reachable(s, pos));

	public Hit? ItemAt(Vector2 pos)
	{
		foreach (var g in _grids)
		{
			if (!Reachable(g, pos) || g.ItemAtGlobal(pos) is not { } item)
				continue;
			if (g.IsHidden?.Invoke(item) == true)
				return null;
			var cell = g.Grid.PositionOf(item)!.Value;
			var topLeft = g.GlobalPosition + new Vector2(cell.X, cell.Y) * GridView.Cell;
			return new Hit(item, new ItemLocation(null, g.Grid), pos - topLeft, null);
		}
		foreach (var s in _slots)
		{
			if (Reachable(s, pos) && s.Item is { } item)
				return new Hit(item, new ItemLocation(s.Slot, null), new Vector2(item.Width, item.Height) * GridView.Cell * 0.5f,
					_bodySlots.GetValueOrDefault(s));
		}
		return null;
	}

	public void Grab(Hit hit)
	{
		Held = hit.Item;
		HeldFrom = hit.From;
		HeldBody = hit.Body;
		_heldWasRotated = hit.Item.Rotated;
		_grabOffset = hit.Offset;
	}

	public (ItemInstance Item, Vector2 TopLeft)? HeldForDraw(Vector2 mouse) => Held is null ? null : (Held, mouse - _grabOffset);

	/// <summary>Moves the held item to the grid or slot under the cursor. Refused when over nothing (the caller decides).</summary>
	public TransferResult Release(Vector2 pos, CharacterInventory inv)
	{
		if (Held is not { } item)
			return TransferResult.Refused();
		var topLeft = pos - _grabOffset;
		foreach (var g in _grids)
		{
			if (!Reachable(g, pos))
				continue;
			var x = (int)Mathf.Floor((topLeft.X - g.GlobalPosition.X + GridView.Cell * 0.5f) / GridView.Cell);
			var y = (int)Mathf.Floor((topLeft.Y - g.GlobalPosition.Y + GridView.Cell * 0.5f) / GridView.Cell);
			var (px, py) = g.CellAt(pos);
			return InventoryTransfer.ToGrid(inv, item, HeldFrom, HeldBody, g.Grid, x, y, g.Grid.ItemAt(px, py));
		}
		foreach (var s in _slots)
		{
			if (Reachable(s, pos))
				return InventoryTransfer.ToSlot(inv, item, HeldFrom, HeldBody, s.Slot, _bodySlots.GetValueOrDefault(s));
		}
		return TransferResult.Refused();
	}

	/// <summary>Lets go of the held item; a move that did not happen puts its rotation back.</summary>
	public void EndDrag(bool moved)
	{
		if (Held is { } item && !moved)
			item.Rotated = _heldWasRotated;
		Held = null;
		HeldBody = null;
	}

	public void Rotate()
	{
		if (Held is { } item)
			item.Rotated = !item.Rotated;
	}

	public void QueueRedraw()
	{
		foreach (var g in _grids)
			g.QueueRedraw();
		foreach (var s in _slots)
			s.QueueRedraw();
	}
}
