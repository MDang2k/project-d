using System.Collections.Generic;
using System.Linq;
using Godot;

namespace ProjectD;

/// <summary>
/// Shows the worn helmet and vest on a character's skeleton (character visuals spec, "Worn gear on the body"): the
/// player and every bot use the same models, named by <see cref="ItemData.WornModel"/>. A helmet replaces the
/// outfit's own hat or beret (faction looks spec, "Headwear by role").
/// </summary>
public sealed class WornGear
{
	private const string Models = "res://assets/models/gear/";
	private static readonly EquipSlot[] Slots = { EquipSlot.Head, EquipSlot.Vest };

	private readonly Dictionary<EquipSlot, (string Model, List<MeshInstance3D> Meshes)> _worn = new();

	/// <summary>The meshes worn in a slot (the player hides its own helmet from the camera).</summary>
	public IEnumerable<MeshInstance3D> Meshes(EquipSlot slot)
		=> _worn.TryGetValue(slot, out var worn) ? worn.Meshes : Enumerable.Empty<MeshInstance3D>();

	/// <summary>
	/// Makes the body show what the inventory has equipped; slots that did not change are left alone. The slots in
	/// <paramref name="own"/> are skipped: the character model already has that gear on.
	/// </summary>
	public void Show(Skeleton3D skel, CharacterInventory inventory, IReadOnlyCollection<EquipSlot>? own = null)
	{
		if (skel.FindBone("Neck") < 0)
			return; // the placeholder and the first skinned body have another skeleton
		foreach (var slot in Slots.Where(s => own?.Contains(s) != true))
		{
			var model = inventory.InSlot(slot) is { } item ? ItemDb.Data(item.Spec.Id)?.WornModel ?? "" : "";
			if (_worn.TryGetValue(slot, out var old))
			{
				if (old.Model == model)
					continue;
				foreach (var mesh in old.Meshes)
					mesh.QueueFree();
				_worn.Remove(slot);
			}
			if (model == "")
				continue;
			if (AiBodyVisual.Load<PackedScene>($"{Models}{model}.glb") is not { } scene)
			{
				GD.PushWarning($"[WornGear] no model '{model}'");
				continue;
			}
			var meshes = AiBodyVisual.Wear(skel, scene);
			foreach (var mesh in meshes)
				mesh.Skin = Fitted(mesh.Skin, Fit(skel, slot));
			_worn[slot] = (model, meshes);
		}
		var helmet = Meshes(EquipSlot.Head).Any();
		foreach (var mesh in skel.GetChildren().OfType<MeshInstance3D>().Where(m => m.Name.ToString().Contains("_head_")))
			mesh.Visible = !helmet;
	}

	/// <summary>
	/// The gear is modelled on the boxy characters. The bodies the game still uses have their head further back and
	/// lower (they are the ones with a separate HeadMesh) and a slimmer chest, so the gear moves to match them.
	/// </summary>
	private static Transform3D Fit(Skeleton3D skel, EquipSlot slot)
	{
		if (skel.FindChild("HeadMesh", true, false) is null)
			return Transform3D.Identity;
		if (slot == EquipSlot.Head)
			return At(new Vector3(1.04f, 1f, 1.08f), new Vector3(0f, 0.025f, 0.042f)); // the head bone itself already sits 6.5 cm lower
		return skel.FindChild("Body_Torso", true, false) is null
			? At(new Vector3(0.9f, 0.88f, 0.71f), new Vector3(0f, 0.085f, 0.049f))
			: At(new Vector3(1.08f, 0.92f, 0.79f), new Vector3(0f, 0.055f, 0.049f));
	}

	private static Transform3D At(Vector3 scale, Vector3 offset) => new(Basis.FromScale(scale), offset);

	/// <summary>A copy of the skin that applies the fit to the model before the bones move it.</summary>
	private static Skin Fitted(Skin skin, Transform3D fit)
	{
		if (fit == Transform3D.Identity)
			return skin;
		var copy = (Skin)skin.Duplicate();
		for (var i = 0; i < copy.GetBindCount(); i++)
			copy.SetBindPose(i, copy.GetBindPose(i) * fit);
		return copy;
	}
}
