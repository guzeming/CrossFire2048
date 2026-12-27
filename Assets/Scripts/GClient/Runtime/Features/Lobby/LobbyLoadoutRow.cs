using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.UI;
using OperationBlacktide.Client.UI;
using static OperationBlacktide.Client.Features.Lobby.LobbyLayout;

namespace OperationBlacktide.Client.Features.Lobby
{
    public sealed class LobbyLoadoutRow : MonoBehaviour, IPointerEnterHandler, IPointerExitHandler,
        ISelectHandler, IDeselectHandler
    {
        public Button button;
        public Image icon, accent;
        public Text title, subtitle;
        private LobbyFacet portrait, frame;
        private Text number;
        private bool chosen, hovered, focused;
        internal const float Skew = 36;
        internal string ItemId { get; private set; }

        internal void BindWeapon(string id, string name, string detail, Sprite image, bool selected)
        {
            ItemId = id;
            Bind(name, detail, image, selected);
        }

        public void Bind(string name, string detail, Sprite image, bool selected)
        {
            chosen = selected;
            title.text = name;
            subtitle.text = detail;
            bool hasDetail = !string.IsNullOrEmpty(detail);
            subtitle.gameObject.SetActive(hasDetail);
            Place(icon.transform, Left, 88, 0, 142, 78);
            Place(title.transform, Left, 292, hasDetail ? 14 : 0, 222, 38);
            Place(subtitle.transform, Left, 292, -18, 222, 28);
            Type(title, 24, selected ? BlackGoldTheme.Text : BlackGoldTheme.Muted, FontStyle.BoldAndItalic);
            Type(subtitle, 16, BlackGoldTheme.Mint);
            icon.sprite = image;
            icon.enabled = image != null;
            accent.enabled = selected;
            accent.color = BlackGoldTheme.Mint;
            BlackGoldTheme.Select(button, selected);
            Emphasize(0);
        }

        internal void BindAgent(string id, string label, Sprite sprite, int index, bool selected)
        {
            ItemId = id;
            if (portrait == null)
            {
                // The portrait owns the hit test, so adjacent slanted cards remain clickable to their edge.
                var effect = button.GetComponent<UIGlassEffect>();
                if (effect != null) effect.enabled = false;
                button.targetGraphic.enabled = false;
                button.targetGraphic = null;
                icon.enabled = accent.enabled = false;
                frame = LobbyFacet.Add(transform, "Frame", Color.white, Color.white, Skew);
                Inset(frame.transform, 0, 0, 0, 0);
                portrait = LobbyFacet.Add(transform, "Illustration", Color.white, Color.white, Skew);
                portrait.raycastTarget = true;
                Inset(portrait.transform, 3, 6, 3, 3);
                var fade = LobbyFacet.Add(transform, "NameFade", Color.clear, BlackGoldTheme.Ink, 14);
                Inset(fade.transform, 3, 5, Skew - 11, 0);
                fade.rectTransform.anchorMax = new Vector2(1, 0);
                fade.rectTransform.offsetMax = new Vector2(11 - Skew, 129);
                var key = LobbyFacet.Add(transform, "NumberPlate", BlackGoldTheme.Ink, BlackGoldTheme.Ink, 4);
                Place(key.transform, TopLeft, Skew + 20, -21, 44, 34);
                number = Label(transform, title.font, "Hotkey", "", 20, BlackGoldTheme.Text,
                    FontStyle.BoldAndItalic, TextAnchor.MiddleCenter);
                Place(number.transform, TopLeft, Skew + 20, -21, 38, 30);
                title.transform.SetAsLastSibling();
                subtitle.transform.SetAsLastSibling();
            }
            chosen = selected;
            portrait.SetPortrait(sprite);
            number.text = (index + 1).ToString("00");
            number.color = selected ? BlackGoldTheme.Mint : BlackGoldTheme.Text;
            title.text = label;
            subtitle.text = "已选择";
            subtitle.gameObject.SetActive(selected);
            Type(title, selected ? 29 : 17, BlackGoldTheme.Text, FontStyle.BoldAndItalic, TextAnchor.MiddleCenter);
            Type(subtitle, 16, BlackGoldTheme.Mint, FontStyle.Bold, TextAnchor.MiddleCenter);
            Emphasize(.12f);
        }

        internal void SetSpan(float x, float width, float height)
        {
            Place(transform, Left, x + (width + Skew) * .5f, 0, width + Skew, height);
            Place(title.transform, Vector2.zero, width * .5f + 5, chosen ? 60 : 33, width - 6, chosen ? 42 : 30);
            Place(subtitle.transform, Vector2.zero, width * .5f + 3, 28, width - 6, 25);
        }

        public void OnPointerEnter(PointerEventData e) { hovered = true; Emphasize(.12f); }
        public void OnPointerExit(PointerEventData e) { hovered = false; Emphasize(.15f); }
        public void OnSelect(BaseEventData e) { focused = true; Emphasize(.12f); }
        public void OnDeselect(BaseEventData e) { focused = false; Emphasize(.15f); }
        private void OnDisable() { hovered = focused = false; }

        private void Emphasize(float duration)
        {
            bool hot = hovered || focused;
            Color tint = chosen || hot ? Color.white : (Color)new Color32(168, 185, 209, 255);
            if (portrait == null)
            {
                icon.CrossFadeColor(tint, duration, true, true);
                return;
            }
            portrait.CrossFadeColor(tint, duration, true, true);
            frame.CrossFadeColor(chosen ? BlackGoldTheme.Mint : hot ? BlackGoldTheme.Coral : BlackGoldTheme.Surface,
                duration, true, true);
        }
    }
}
