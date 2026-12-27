using OperationBlacktide.Client.UI;
using UnityEngine;
using UnityEngine.UI;

namespace OperationBlacktide.Client.Features.Lobby
{
    // Legacy UGUI Dropdown does not expose its expanded state to the shared Esc router.
    public sealed class SettingsResolutionDropdown : Dropdown
    {
        public bool IsExpanded { get; private set; }
        private RectTransform arrow;
        private ScrollRect listScroll;
        private float turn;

        internal void Compose()
        {
            alphaFadeSpeed = .12f;
            captionText.fontStyle = FontStyle.Bold;
            captionText.rectTransform.offsetMin = new Vector2(22, 0);
            captionText.rectTransform.offsetMax = new Vector2(-50, 0);
            arrow = (RectTransform)transform.Find("Arrow");
            arrow.GetComponent<Text>().text = string.Empty;
            for (int side = -1; side <= 1; side += 2)
            {
                var slash = new GameObject("Stroke", typeof(RectTransform), typeof(Image)).GetComponent<Image>();
                slash.gameObject.layer = gameObject.layer;
                slash.transform.SetParent(arrow, false);
                slash.raycastTarget = false;
                slash.color = BlackGoldTheme.Mint;
                slash.rectTransform.sizeDelta = new Vector2(13, 3);
                slash.rectTransform.anchoredPosition = new Vector2(4.5f * side, 0);
                slash.rectTransform.localRotation = Quaternion.Euler(0, 0, 35 * side);
            }
            var item = itemText.GetComponentInParent<Toggle>(true);
            BlackGoldTheme.Style(item);
            item.targetGraphic.color = Color.white;
            item.graphic.color = BlackGoldTheme.Mint;
            item.transition = Transition.ColorTint;
            var colors = item.colors;
            colors.colorMultiplier = 1;
            colors.normalColor = BlackGoldTheme.Ink;
            colors.highlightedColor = colors.selectedColor = new Color32(45, 67, 97, 255);
            colors.pressedColor = new Color32(137, 53, 55, 255);
            colors.fadeDuration = .08f;
            item.colors = colors;
            var scrollbar = template.GetComponentInChildren<Scrollbar>(true);
            BlackGoldTheme.Style(scrollbar);
            scrollbar.targetGraphic.color = BlackGoldTheme.Coral;
        }

        private void LateUpdate()
        {
            float target = IsExpanded ? 1 : 0;
            if (arrow == null || turn == target) return;
            turn = Mathf.MoveTowards(turn, target, Time.unscaledDeltaTime / .15f);
            arrow.localRotation = Quaternion.Euler(0, 0, 180 * Mathf.SmoothStep(0, 1, turn));
        }

        protected override GameObject CreateDropdownList(GameObject template)
        {
            IsExpanded = true;
            var list = base.CreateDropdownList(template);
            // Keep other settings legible by preventing their text from showing through the option list.
            var background = list.GetComponent<Image>();
            background.material = null;
            background.color = BlackGoldTheme.Ink;
            listScroll = list.GetComponent<ScrollRect>();
            return list;
        }

        protected override GameObject CreateBlocker(Canvas rootCanvas)
        {
            // The list is fully populated at this point. Keep the selected resolution in view.
            if (listScroll != null && options.Count > 1)
                listScroll.verticalNormalizedPosition = 1f - (float)value / (options.Count - 1);
            return base.CreateBlocker(rootCanvas);
        }

        protected override void DestroyDropdownList(GameObject dropdownList)
        {
            listScroll = null;
            IsExpanded = false;
            base.DestroyDropdownList(dropdownList);
        }
    }
}
