using UnityEngine;

namespace OperationBlacktide.Client.Gameplay.Combat
{
    /// <summary>Per-shot aim punch shared by both local camera modes and confirmed network shots.</summary>
    public sealed class WeaponRecoil
    {
        private float rise, recoveryDelay;
        private int shots;
        public Vector2 Offset { get; private set; }

        public void Kick(WeaponDefinition definition)
        {
            if (definition == null || definition.IsMelee || definition.IsTaser) return;
            float kick = definition.IsSniper ? 2.4f : definition.pelletCount > 1 ? 2.2f :
                definition.IsPistol ? 1.3f : definition.id.StartsWith("weapon_smg_") ? .65f : 1.05f;
            if (definition.silenced) kick *= .85f;
            shots++;
            // The rise approaches a ceiling instead of pinning every late shot to one angle.
            // After the initial climb, a deterministic two-axis spray continues for the whole magazine.
            rise = 12f - (12f - rise) * Mathf.Exp(-kick / 12f);
            float spray = Mathf.Clamp01((shots - 4) / 6f);
            float vertical = Mathf.Sin(shots * 1.71f) * .55f * kick * spray;
            float lateral = (Mathf.Sin(shots * .55f) * 1.65f + Mathf.Sin(shots * 1.73f) * .35f) * kick * spray;
            Offset = new Vector2(rise + vertical, lateral);
            recoveryDelay = Mathf.Max(.12f, definition.cycleTime * 1.2f);
        }

        public void Advance(float deltaTime)
        {
            float step = Mathf.Max(0, deltaTime);
            float recovery = Mathf.Max(0, step - recoveryDelay);
            recoveryDelay = Mathf.Max(0, recoveryDelay - step);
            float decay = Mathf.Exp(-8 * recovery);
            rise *= decay;
            Offset *= decay;
            if (Offset.sqrMagnitude < .000001f) Reset();
        }

        public void Reset() { rise = recoveryDelay = 0; shots = 0; Offset = Vector2.zero; }
    }
}
