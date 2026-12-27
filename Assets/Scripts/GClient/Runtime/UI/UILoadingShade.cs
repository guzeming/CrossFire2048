using UnityEngine;
using UnityEngine.UI;

namespace OperationBlacktide.Client.UI
{
    /// <summary>登录和场景载入共用的切面遮光层。按画布比例构建，保留原画清晰度。</summary>
    [RequireComponent(typeof(CanvasRenderer))]
    public sealed class UILoadingShade : MaskableGraphic
    {
        internal bool Login { get; set; }

        internal static Texture TeamArt(Texture fallback)
        {
            var art = Resources.Load<Texture2D>("UI/Prism/StrikeTeam");
            return art != null ? art : fallback;
        }

        // Match cover sizing without distorting maps or cutting off the squad on narrow windows.
        internal static void Cover(RawImage image, bool team, bool leftForm = false)
        {
            if (image == null || image.texture == null) return;
            Rect rect = image.rectTransform.rect;
            if (rect.width < 1 || rect.height < 1) return;
            float ratio = rect.width * image.texture.height / (rect.height * image.texture.width);
            float w = Mathf.Min(1, ratio);
            float h = Mathf.Min(1, 1 / ratio);
            float focus = leftForm ? .46f : team ? .70f : .5f;
            image.uvRect = new Rect((1 - w) * focus, (1 - h) * (team ? .79f : .5f), w, h);
        }

        protected override void OnPopulateMesh(VertexHelper mesh)
        {
            mesh.Clear();
            Rect r = GetPixelAdjustedRect();
            if (r.width <= 0 || r.height <= 0) return;
            Color ink = BlackGoldTheme.Ink, coral = BlackGoldTheme.Coral;
            if (Login && r.width >= r.height * 1.2f)
            {
                // Diagonal edge follows the slant of the wordmark and leaves space for the form.
                float cut = r.height * .076f;
                float edge = Mathf.Min(r.width * .335f, r.width * .19f + r.height * .36f);
                Band(mesh, r, 0, 0, edge, edge + cut, ink, 1, .94f);
                Band(mesh, r, edge, edge + cut, edge + cut, edge + 2 * cut, ink, .65f, 0);
                Band(mesh, r, edge, edge + cut, edge + 2, edge + cut + 2, coral, .45f, .45f);
                // Short, brighter break in the seam.
                Rect foot = r;
                foot.height *= .22f;
                Band(mesh, foot, edge, edge + cut * .22f, edge + 10, edge + cut * .22f + 10, coral, 1, 1);
                return;
            }

            // On narrow windows, put the squad above the login form. A loading plate stays low.
            float level = Login ? r.height * .56f : Mathf.Min(340f, r.height * .42f);
            float rise = Mathf.Min(r.width * .04f, 80);
            Band(mesh, r, 0, 0, level - rise, level, ink, 1, .94f, true);
            Band(mesh, r, level - rise, level, level + r.height * .25f - rise, level + r.height * .25f,
                ink, .68f, 0, true);
            Band(mesh, r, level - rise, level, level - rise + 2, level + 2, coral, .48f, .48f, true);
        }

        private static void Band(VertexHelper mesh, Rect rect, float a, float b, float c, float d,
            Color tint, float from, float to, bool horizontal = false)
        {
            Vector2 step = horizontal ? Vector2.up : Vector2.right;
            Vector2 start = rect.min;
            Vector2 end = start + (horizontal ? Vector2.right * rect.width : Vector2.up * rect.height);
            int i = mesh.currentVertCount;
            tint.a = from;
            mesh.AddVert(start + step * a, tint, Vector2.zero);
            mesh.AddVert(end + step * b, tint, Vector2.zero);
            tint.a = to;
            mesh.AddVert(start + step * c, tint, Vector2.zero);
            mesh.AddVert(end + step * d, tint, Vector2.zero);
            mesh.AddTriangle(i, i + 1, i + 2);
            mesh.AddTriangle(i + 2, i + 1, i + 3);
        }
    }
}
