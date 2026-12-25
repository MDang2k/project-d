using System.Collections.Generic;
using System.Linq;
using Godot;

namespace ProjectD;

/// <summary>
/// The box around each bone's share of a character's meshes, in the bone's own frame, so the ragdoll of a remade model
/// fits without new numbers (death and ragdoll spec s1). Reading a mesh back is slow, so each model is measured once.
/// </summary>
public static class RagdollShapes
{
	private static readonly Dictionary<Mesh, Dictionary<string, Aabb>> Cache = new();

	/// <summary>Bounds per bone name over every skinned mesh on the skeleton.</summary>
	public static Dictionary<string, Aabb> Of(Skeleton3D skel)
	{
		var all = new Dictionary<string, Aabb>();
		foreach (var mi in skel.GetChildren().OfType<MeshInstance3D>().Where(m => m.Mesh is not null && m.Skin is not null))
		{
			if (!Cache.TryGetValue(mi.Mesh, out var boxes))
				Cache[mi.Mesh] = boxes = Measure(mi, skel);
			foreach (var (bone, box) in boxes)
				all[bone] = all.TryGetValue(bone, out var had) ? had.Merge(box) : box;
		}
		return all;
	}

	private static Dictionary<string, Aabb> Measure(MeshInstance3D mi, Skeleton3D skel)
	{
		var boxes = new Dictionary<string, Aabb>();
		var skin = mi.Skin;
		for (var s = 0; s < mi.Mesh.GetSurfaceCount(); s++)
		{
			var arrays = mi.Mesh.SurfaceGetArrays(s);
			if (arrays.Count == 0 || arrays[(int)Mesh.ArrayType.Bones].VariantType == Variant.Type.Nil)
				continue;
			var vertices = arrays[(int)Mesh.ArrayType.Vertex].AsVector3Array();
			var bones = arrays[(int)Mesh.ArrayType.Bones].AsInt32Array();
			var weights = arrays[(int)Mesh.ArrayType.Weights].AsFloat32Array();
			var per = vertices.Length == 0 ? 0 : bones.Length / vertices.Length;
			for (var v = 0; v < vertices.Length; v++)
			{
				var best = v * per;
				for (var k = best + 1; k < (v + 1) * per; k++)
					if (weights[k] > weights[best])
						best = k;
				var bind = bones[best];
				var name = skin.GetBindName(bind).ToString();
				if (name == "")
					name = skel.GetBoneName(skin.GetBindBone(bind));
				var p = skin.GetBindPose(bind) * vertices[v];
				boxes[name] = boxes.TryGetValue(name, out var box) ? box.Expand(p) : new Aabb(p, Vector3.Zero);
			}
		}
		return boxes;
	}
}
