using UnityEngine;
using UnityEngine.UI;

namespace OperationBlacktide.Client.Gameplay.UI
{
    /// <summary>Faceted vector symbols shared between the authored and live combat panels.</summary>
    [RequireComponent(typeof(CanvasRenderer))]
    [UnityEngine.Scripting.APIUpdating.MovedFrom(true, "OperationBlacktide.Client.Features.Training", "Assembly-CSharp", "TrainingHudGlyph")]
    public sealed class HudGlyph : MaskableGraphic
    {
        // The first three values are serialized in TrainingPanel.
        public enum Shape { Health, Armor, Ammo, Advance, Check, Invite, Kit, Base, Operator, Medal }
        [SerializeField] private Shape shape;
        public Shape Icon { get => shape; set { shape = value; SetVerticesDirty(); } }

        public static HudGlyph Place(Transform parent, Shape icon, float x, float y, float size, Color tint)
        {
            var node = new GameObject(icon + " glyph", typeof(RectTransform));
            node.layer = parent.gameObject.layer;
            var rect = (RectTransform)node.transform;
            rect.SetParent(parent, false);
            rect.anchorMin = rect.anchorMax = rect.pivot = Vector2.up;
            rect.anchoredPosition = new Vector2(x, -y);
            rect.sizeDelta = Vector2.one * size;
            var glyph = node.AddComponent<HudGlyph>();
            glyph.Icon = icon;
            glyph.color = tint;
            glyph.raycastTarget = false;
            return glyph;
        }

        protected override void OnPopulateMesh(VertexHelper vh)
        {
            vh.Clear();
            var rect = GetPixelAdjustedRect();
            // Each clockwise facet shares vertices. Keeping the edges separate preserves the cuts
            // even when the icons are rendered at 18 px on the in-game roster.
            void Point(float x, float y) => vh.AddVert(
                new Vector3(rect.x + x * rect.width, rect.y + y * rect.height), color, Vector2.zero);
            void Facet(float x0,float y0,float x1,float y1,float x2,float y2,float x3,float y3)
            {
                int start = vh.currentVertCount;
                Point(x0,y0); Point(x1,y1); Point(x2,y2); Point(x3,y3);
                vh.AddTriangle(start,start+1,start+2);
                vh.AddTriangle(start,start+2,start+3);
            }
            switch (shape)
            {
                case Shape.Health:
                    Facet(.32f,.05f,.39f,.95f,.68f,.95f,.61f,.05f);
                    Facet(.03f,.36f,.12f,.64f,.37f,.64f,.34f,.36f);
                    Facet(.63f,.36f,.66f,.64f,.97f,.64f,.88f,.36f);
                    break;
                case Shape.Armor:
                    Facet(.12f,.35f,.06f,.84f,.26f,.78f,.30f,.45f);
                    Facet(.06f,.84f,.50f,.98f,.94f,.84f,.50f,.68f);
                    Facet(.70f,.45f,.74f,.78f,.94f,.84f,.88f,.35f);
                    Facet(.12f,.35f,.30f,.45f,.50f,.28f,.50f,.03f);
                    Facet(.50f,.03f,.50f,.28f,.70f,.45f,.88f,.35f);
                    break;
                case Shape.Ammo:
                    for (int i = 0; i < 3; i++)
                    {
                        float x = .02f + i * .29f;
                        Facet(x,.25f,x+.09f,.78f,x+.31f,.95f,x+.2f,.25f);
                        Facet(x-.02f,.07f,x,.18f,x+.19f,.18f,x+.17f,.07f);
                    }
                    break;
                case Shape.Advance:
                    for (int i = 0; i < 2; i++)
                    {
                        float x = .02f + i * .43f;
                        Facet(x,.11f,x+.27f,.5f,x+.52f,.5f,x+.25f,.11f);
                        Facet(x+.27f,.5f,x,.89f,x+.25f,.89f,x+.52f,.5f);
                    }
                    break;
                case Shape.Check:
                    Facet(.04f,.44f,.18f,.59f,.38f,.39f,.38f,.10f);
                    Facet(.38f,.10f,.38f,.39f,.84f,.89f,.98f,.75f);
                    break;
                case Shape.Invite:
                    Facet(.42f,.09f,.42f,.91f,.58f,.91f,.58f,.09f);
                    Facet(.09f,.42f,.09f,.58f,.42f,.58f,.42f,.42f);
                    Facet(.58f,.42f,.58f,.58f,.91f,.58f,.91f,.42f);
                    break;
                case Shape.Base:
                    // A hangar roof above two open doors.
                    Facet(.02f,.55f,.5f,.97f,.5f,.74f,.02f,.33f);
                    Facet(.5f,.74f,.5f,.97f,.98f,.55f,.98f,.33f);
                    Facet(.15f,.08f,.15f,.38f,.37f,.57f,.37f,.08f);
                    Facet(.63f,.08f,.63f,.57f,.85f,.38f,.85f,.08f);
                    break;
                case Shape.Operator:
                    Facet(.33f,.58f,.28f,.85f,.50f,.98f,.50f,.58f);
                    Facet(.50f,.58f,.50f,.98f,.72f,.85f,.67f,.58f);
                    Facet(.33f,.58f,.67f,.58f,.58f,.47f,.42f,.47f);
                    Facet(.02f,.08f,.10f,.32f,.33f,.45f,.47f,.08f);
                    Facet(.53f,.08f,.67f,.45f,.90f,.32f,.98f,.08f);
                    break;
                case Shape.Medal:
                    Facet(.05f,.95f,.31f,.95f,.48f,.66f,.25f,.66f);
                    Facet(.52f,.66f,.69f,.95f,.95f,.95f,.75f,.66f);
                    Facet(.20f,.33f,.50f,.61f,.80f,.33f,.50f,.03f);
                    break;
                case Shape.Kit:
                    Facet(.27f,.71f,.36f,.88f,.64f,.88f,.73f,.71f);
                    Facet(.06f,.51f,.16f,.67f,.94f,.67f,.94f,.51f);
                    Facet(.06f,.15f,.06f,.44f,.42f,.44f,.42f,.15f);
                    Facet(.58f,.15f,.58f,.44f,.94f,.44f,.84f,.15f);
                    break;
            }
        }
    }
}
