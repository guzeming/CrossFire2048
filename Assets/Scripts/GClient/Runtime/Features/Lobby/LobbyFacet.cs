using UnityEngine;
using UnityEngine.UI;
using UnityEngine.Sprites;

namespace OperationBlacktide.Client.Features.Lobby
{
    /// <summary>斜切的立绘和色带。UV 与画面位置绑定，展开卡片时保持头像比例。</summary>
    [RequireComponent(typeof(CanvasRenderer))]
    internal sealed class LobbyFacet : MaskableGraphic, ICanvasRaycastFilter
    {
        private Sprite art;
        private float slant;
        private Color lower;
        private bool horizontal;
        public override Texture mainTexture => art != null ? art.texture : base.mainTexture;

        internal static LobbyFacet Add(Transform parent, string name, Color top, Color bottom,
            float slant = 0, bool horizontal = false)
        {
            var obj = new GameObject(name, typeof(RectTransform), typeof(LobbyFacet));
            obj.layer = parent.gameObject.layer;
            var facet = obj.GetComponent<LobbyFacet>();
            obj.transform.SetParent(parent, false);
            facet.raycastTarget = false;
            facet.color = top;
            facet.lower = bottom;
            facet.horizontal = horizontal;
            facet.slant = slant;
            return facet;
        }

        internal void SetPortrait(Sprite sprite)
        {
            if (art == sprite) return;
            art = sprite;
            SetVerticesDirty();
            SetMaterialDirty();
        }

        protected override void OnPopulateMesh(VertexHelper mesh)
        {
            mesh.Clear();
            var bounds = rectTransform.rect;
            if (bounds.width <= Mathf.Abs(slant) || bounds.height <= 0) return;
            Vector4 uv = art == null ? Vector4.zero : DataUtility.GetOuterUV(art);
            float width = bounds.width, height = bounds.height;
            if (art != null)
            {
                float aspect = art.rect.width / art.rect.height;
                width = Mathf.Max(width, height * aspect);
                height = width / aspect;
            }
            for (int i = 0; i < 4; i++)
            {
                bool left = i < 2, top = i == 1 || i == 2;
                float offset = top ? slant : -slant;
                float x = left ? bounds.xMin + Mathf.Max(0, offset) : bounds.xMax + Mathf.Min(0, offset);
                float y = top ? bounds.yMax : bounds.yMin;
                // In this set the agents face right. Retain the eyes in narrow, collapsed slices.
                float focusX = Mathf.Min(.59f, 1 - .5f * bounds.width / width);
                float u = focusX + (x - bounds.center.x) / width;
                float v = .5f + (y - bounds.center.y) / height;
                mesh.AddVert(new Vector3(x, y), (horizontal ? left : top) ? color : lower,
                    new Vector2(Mathf.Lerp(uv.x, uv.z, u), Mathf.Lerp(uv.y, uv.w, v)));
            }
            mesh.AddTriangle(0, 1, 2);
            mesh.AddTriangle(2, 3, 0);
        }

        // Adjacent portraits share a bounding rectangle at each diagonal seam.
        public bool IsRaycastLocationValid(Vector2 screenPoint, Camera eventCamera)
        {
            if (!RectTransformUtility.ScreenPointToLocalPointInRectangle(rectTransform, screenPoint, eventCamera, out var p))
                return false;
            Rect r = rectTransform.rect;
            float center = r.center.x + (Mathf.InverseLerp(r.yMin, r.yMax, p.y) - .5f) * slant;
            return Mathf.Abs(p.x - center) <= (r.width - Mathf.Abs(slant)) * .5f;
        }
    }
}
