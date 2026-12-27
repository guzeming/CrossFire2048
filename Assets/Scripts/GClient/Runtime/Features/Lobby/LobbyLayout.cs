using OperationBlacktide.Client.UI;
using UnityEngine;
using UnityEngine.UI;

namespace OperationBlacktide.Client.Features.Lobby
{
    /// <summary>大厅局部元素共用的布局。保持预制体引用和 CanvasScaler 的设计单位。</summary>
    internal static class LobbyLayout
    {
        internal static readonly Vector2 Center = new Vector2(.5f, .5f);
        internal static readonly Vector2 Left = new Vector2(0, .5f);
        internal static readonly Vector2 Right = new Vector2(1, .5f);
        internal static readonly Vector2 TopLeft = new Vector2(0, 1);
        internal static readonly Vector2 BottomRight = new Vector2(1, 0);

        internal static void Place(Transform item, Vector2 anchor, float x, float y, float width, float height)
        {
            var rect = (RectTransform)item;
            rect.anchorMin = rect.anchorMax = anchor;
            rect.pivot = Center;
            rect.anchoredPosition = new Vector2(x, y);
            rect.sizeDelta = new Vector2(width, height);
        }

        internal static void Inset(Transform item, float left, float bottom, float right, float top)
        {
            var rect = (RectTransform)item;
            rect.anchorMin = Vector2.zero;
            rect.anchorMax = Vector2.one;
            rect.pivot = Center;
            rect.offsetMin = new Vector2(left, bottom);
            rect.offsetMax = new Vector2(-right, -top);
        }

        internal static void Column(Transform item, float x, float top, float bottom, float width)
        {
            var rect = (RectTransform)item;
            float edge = x < 0 ? 1 : 0;
            rect.anchorMin = new Vector2(edge, 0);
            rect.anchorMax = new Vector2(edge, 1);
            rect.pivot = Center;
            rect.anchoredPosition = new Vector2(x, (bottom - top) * .5f);
            rect.sizeDelta = new Vector2(width, -top - bottom);
        }

        internal static void Type(Text text, int size, Color tint, FontStyle style = FontStyle.Bold,
            TextAnchor alignment = TextAnchor.MiddleLeft)
        {
            text.fontSize = size;
            text.fontStyle = style;
            text.color = tint;
            text.alignment = alignment;
            text.resizeTextForBestFit = true;
            text.resizeTextMinSize = Mathf.Min(14, size);
            text.resizeTextMaxSize = size;
            text.horizontalOverflow = HorizontalWrapMode.Wrap;
            text.raycastTarget = false;
        }

        internal static Text Label(Transform parent, Font font, string name, string value, int size, Color tint,
            FontStyle style = FontStyle.Bold, TextAnchor alignment = TextAnchor.MiddleLeft)
        {
            var obj = new GameObject(name, typeof(RectTransform), typeof(Text));
            obj.layer = parent.gameObject.layer;
            obj.transform.SetParent(parent, false);
            var text = obj.GetComponent<Text>();
            text.font = font;
            text.supportRichText = false;
            text.text = value;
            Type(text, size, tint, style, alignment);
            return text;
        }

        internal static void Heading(Transform title, float left, float y)
        {
            Place(title, TopLeft, left + 228, y, 370, 60);
            Type(title.GetComponent<Text>(), 38, BlackGoldTheme.Text, FontStyle.BoldAndItalic);
            for (int i = 0; i < 3; i++)
            {
                var tick = LobbyFacet.Add(title, "Slash", BlackGoldTheme.Coral, BlackGoldTheme.Coral, 13);
                Place(tick.transform, Left, -32 + i * 11, 0, 19, 30);
            }
        }
    }
}
