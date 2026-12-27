using UnityEngine;
using UnityEngine.UI;

namespace OperationBlacktide.Client.UI
{
    /// <summary>A breaking wave made of folded planes. Resolution independent, with no texture or raycasts.</summary>
    [RequireComponent(typeof(CanvasRenderer))]
    public sealed class PrismCrest : MaskableGraphic
    {
        protected override void OnPopulateMesh(VertexHelper mesh)
        {
            mesh.Clear();
            var r = GetPixelAdjustedRect();
            Vector2 Point(float x, float y) => new Vector2(r.xMin + x * r.width / 100, r.yMax - y * r.height / 100);
            void Facet(Color shade, Vector2 a, Vector2 b, Vector2 c)
            {
                int index = mesh.currentVertCount;
                var tint = (Color32)(shade * color);
                mesh.AddVert(a, tint, Vector2.zero);
                mesh.AddVert(b, tint, Vector2.zero);
                mesh.AddVert(c, tint, Vector2.zero);
                mesh.AddTriangle(index, index + 1, index + 2);
            }
            var coral = BlackGoldTheme.Coral;
            var fold = new Color32(229, 54, 63, 255);
            var tip = Point(100, 13);
            var peak = Point(61, 6);
            var crest = Point(50, 37);
            var tail = Point(1, 67);
            Facet(coral, peak, tip, crest);
            Facet(fold, tip, Point(78, 44), Point(73, 24));
            Facet(coral, peak, crest, tail);
            Facet(fold, crest, Point(61, 61), tail);
            Facet(BlackGoldTheme.Mint, Point(8, 78), Point(96, 53), Point(45, 95));
            Facet(BlackGoldTheme.Text, Point(4, 47), Point(13, 23), Point(40, 15));
        }
    }
}
