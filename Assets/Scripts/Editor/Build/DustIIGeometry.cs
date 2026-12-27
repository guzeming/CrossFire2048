using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEngine;

namespace OperationBlacktide.EditorTools
{
    /// <summary>Import-time corrections shared by the map prefab and both battle scenes.</summary>
    public static class DustIIGeometry
    {
        public const string ArtPath = "Assets/Art/Maps/DustII";
        public const string PrefabPath = ArtPath + "/Prefabs/DustII.prefab";

        [Serializable] private sealed class Manifest
        {
            public MaterialInfo[] materials;
            public string[] nonCollidableMeshes;
        }
        [Serializable] private sealed class MaterialInfo { public string name, alphaMode, sourceMaterial; }

        // These source materials texture complete crate faces, including their printed markings.
        // They are NOT separate decal polygons, despite the source material's "decals" suffix.
        public static bool IsSolidMaterial(string alphaMode, string sourceMaterial)
        {
            if (string.IsNullOrEmpty(sourceMaterial)) return false;
            string source = sourceMaterial.ToLowerInvariant();
            if (alphaMode == "OPAQUE" && source.Contains("/dust_crates/")) return true;
            if (alphaMode == "MASK")
                return source.Contains("/dust_doors/") || source.Contains("/dust_fences/") ||
                    source.Contains("/dust_metal_panels/");
            return alphaMode == "OPAQUE" && !source.Contains("foliage") &&
                !source.Contains("overlay") && !source.Contains("decal");
        }

        // Measured against the lowest mesh vertices, not transform pivots or world AABBs.
        // Only complete, independently placed ground props are adjusted. Hanging props,
        // stacked crates and renderers containing several unrelated objects are left intact.
        private static readonly Dictionary<string, float> GroundContactDrops = new Dictionary<string, float>
        {
            { "n0_lr0_agg_merge_dust_hr_oil_drum_color_0.008", .011384f },
            { "n0_lr0_agg_merge_dust_propane_cylinder_02_color_0", .022426f },
            { "n0_lr0_agg_merge_dust_terracotta_color_1.002", 2.467296f }
        };

        public static int Apply(GameObject root)
        {
            var manifest = JsonUtility.FromJson<Manifest>(File.ReadAllText(ArtPath + "/import_manifest.json"));
            var materials = manifest.materials.ToDictionary(m => m.name);
            var nonCollidable = new HashSet<string>(manifest.nonCollidableMeshes ?? Array.Empty<string>());
            var renderers = root.GetComponentsInChildren<MeshRenderer>();
            int added = 0;
            foreach (var renderer in renderers)
            {
                if (nonCollidable.Contains(renderer.name) || !renderer.sharedMaterials.Any(m => m != null &&
                    materials.TryGetValue(m.name, out var info) && IsSolidMaterial(info.alphaMode, info.sourceMaterial))) continue;
                var filter = renderer.GetComponent<MeshFilter>();
                if (filter == null || filter.sharedMesh == null)
                    throw new InvalidOperationException("Solid map object has no mesh: " + renderer.name);
                var collider = renderer.GetComponent<MeshCollider>();
                if (collider == null) { collider = renderer.gameObject.AddComponent<MeshCollider>(); added++; }
                collider.sharedMesh = filter.sharedMesh;
                collider.convex = false;
                collider.enabled = true;
                collider.isTrigger = false;
            }

            foreach (var placement in GroundContactDrops)
            {
                var matches = renderers.Where(r => r.name == placement.Key).ToArray();
                if (matches.Length != 1)
                    throw new InvalidOperationException("Map placement target is missing or ambiguous: " + placement.Key);
                var transform = matches[0].transform;
                var source = PrefabUtility.GetCorrespondingObjectFromOriginalSource(transform);
                if (source == null) throw new InvalidOperationException("Map prop has no imported source: " + placement.Key);
                // Set an absolute source-relative correction so repeated builds do not sink the props.
                transform.localPosition = source.localPosition +
                    transform.parent.InverseTransformVector(root.transform.TransformVector(Vector3.down * placement.Value));
                PrefabUtility.RecordPrefabInstancePropertyModifications(transform);
            }
            return added;
        }

        public static void RepairPrefab()
        {
            if (EditorApplication.isPlayingOrWillChangePlaymode)
                throw new InvalidOperationException("Stop Play Mode before repairing map assets.");
            var root = PrefabUtility.LoadPrefabContents(PrefabPath);
            try
            {
                int added = Apply(root);
                PrefabUtility.SaveAsPrefabAsset(root, PrefabPath);
                Debug.Log("DUSTII_GEOMETRY_REPAIR_PASS added=" + added + " grounded=" + GroundContactDrops.Count);
            }
            finally { PrefabUtility.UnloadPrefabContents(root); }
            AssetDatabase.SaveAssets();
        }
    }
}
