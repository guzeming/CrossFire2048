using System;
using UnityEngine;

namespace OperationBlacktide.Simulation
{
    /// <summary>Non-solid vegetation shared by player vision and bot perception on a flat map.</summary>
    [DisallowMultipleComponent]
    public sealed class GrassCover : MonoBehaviour
    {
        [Serializable]
        public struct Patch
        {
            public float x, z, w, d;

            public bool Contains(Vector3 point)
            {
                float dx = Mathf.Abs(point.x - x) - w * .5f;
                float dz = Mathf.Abs(point.z - z) - d * .5f;
                if (dx > 0 || dz > 0) return false;
                // Match the rounded outlines used to plant the Blender meshes.
                float r = Mathf.Min(.7f, .5f * Mathf.Min(w, d));
                dx = Mathf.Max(0, dx + r);
                dz = Mathf.Max(0, dz + r);
                return dx * dx + dz * dz <= r * r;
            }
        }

        [SerializeField] private Patch[] patches = Array.Empty<Patch>();
        private static GrassCover active;

        public void Configure(Patch[] source)
        {
            if (source == null || source.Length == 0) throw new ArgumentException("Grass layout is empty.");
            patches = (Patch[])source.Clone();
            foreach (var patch in patches)
                if (patch.w <= 0 || patch.d <= 0 || !patch.Contains(new Vector3(patch.x, 0, patch.z)))
                    throw new ArgumentException("Invalid grass patch.");
        }

        // A battle or training scene owns exactly one map. Unload also clears its visibility rules.
        private void OnEnable() => active = this;
        private void OnDisable() { if (active == this) active = null; }

        public static bool Conceals(Vector3 observer, Vector3 target)
        {
            if (active == null) return false;
            foreach (var patch in active.patches)
                if (patch.Contains(target)) return !patch.Contains(observer);
            return false;
        }
    }
}
