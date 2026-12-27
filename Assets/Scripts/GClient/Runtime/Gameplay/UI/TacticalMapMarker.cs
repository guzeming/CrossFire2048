using UnityEngine;
using UnityEngine.UI;
using OperationBlacktide.Client.UI;

namespace OperationBlacktide.Client.Gameplay.UI
{
    [RequireComponent(typeof(CanvasRenderer))]
    public sealed class TacticalMapMarker : MaskableGraphic
    {
        protected override void OnPopulateMesh(VertexHelper vh)
        {
            vh.Clear();
            var r = rectTransform.rect;
            Arrow(vh, r, 1, BlackGoldTheme.Ink);
            Arrow(vh, r, .7f, color);
        }

        static void Arrow(VertexHelper vh, Rect r, float scale, Color tint)
        {
            int first = vh.currentVertCount;
            var center = r.center;
            vh.AddVert(center + new Vector2(0, r.height * .5f) * scale, tint, Vector2.zero);
            vh.AddVert(center + new Vector2(r.width * .5f, -r.height * .5f) * scale, tint, Vector2.zero);
            vh.AddVert(center + Vector2.down * (r.height * .26f * scale), tint, Vector2.zero);
            vh.AddVert(center + new Vector2(-r.width * .5f, -r.height * .5f) * scale, tint, Vector2.zero);
            vh.AddTriangle(first, first + 1, first + 2);
            vh.AddTriangle(first, first + 2, first + 3);
        }
    }
}
