using System.Collections;
using UnityEngine;
using UnityEngine.UI;

namespace OperationBlacktide.Client.UI
{
    /// <summary>
    /// Overlay 层轻提示，不参与栈管理。通过 UIManager.ShowToast 调用。
    /// </summary>
    public sealed class ToastPanel : UIPanel
    {
        [SerializeField] private Text messageText;

        private Coroutine _hideCoroutine;
        private RectTransform banner, lifetime;
        private CanvasGroup visibility;

        /// <summary>显示提示并在指定秒数后自动隐藏。</summary>
        public void Show(string message, float duration = 2f)
        {
            gameObject.SetActive(true);
            // UIManager.ShowToast goes straight to Show, bypassing UIPanel.OpenInternal.
            if (banner == null) ComposeBanner();
            messageText.text = message ?? string.Empty;
            FitBanner();

            if (_hideCoroutine != null)
            {
                StopCoroutine(_hideCoroutine);
            }

            _hideCoroutine = StartCoroutine(HideAfter(duration));
        }

        private void ComposeBanner()
        {
            banner = (RectTransform)messageText.transform.parent;
            visibility = banner.gameObject.AddComponent<CanvasGroup>();
            visibility.interactable = visibility.blocksRaycasts = false;
            BlackGoldTheme.SurfaceFor(banner.GetComponent<Image>());
            BlackGoldTheme.Crest(banner, new Vector2(0, .5f), new Vector2(40, 0), 36);
            messageText.alignment = TextAnchor.MiddleLeft;
            messageText.supportRichText = false;
            messageText.color = BlackGoldTheme.Text;
            messageText.rectTransform.anchorMin = Vector2.zero;
            messageText.rectTransform.anchorMax = Vector2.one;
            messageText.rectTransform.offsetMin = new Vector2(76, 10);
            messageText.rectTransform.offsetMax = new Vector2(-32, -10);
            lifetime = (RectTransform)banner.Find("Accent");
            lifetime.GetComponent<Image>().color = BlackGoldTheme.Mint;
            lifetime.anchorMin = Vector2.zero;
            lifetime.anchorMax = Vector2.right;
            lifetime.pivot = Vector2.zero;
            lifetime.offsetMin = new Vector2(20, 0);
            lifetime.offsetMax = new Vector2(-20, 3);
        }

        private void FitBanner()
        {
            float available = ((RectTransform)transform).rect.width - 96;
            float width = Mathf.Clamp(messageText.preferredWidth + 112, 280, Mathf.Clamp(available, 280, 840));
            banner.sizeDelta = new Vector2(width, 68);
            banner.sizeDelta = new Vector2(width, Mathf.Max(68, messageText.preferredHeight + 32));
        }

        protected override void OnOpen(object args)
        {
            if (args is ToastOpenArgs toastArgs)
            {
                Show(toastArgs.Message, toastArgs.Duration);
                return;
            }

            if (args is string message)
            {
                Show(message);
            }
        }

        protected override void Refresh(object args)
        {
            OnOpen(args);
        }

        private IEnumerator HideAfter(float duration)
        {
            float elapsed = 0;
            lifetime.gameObject.SetActive(duration > 0);
            while (duration <= 0 || elapsed < duration)
            {
                float reveal = Mathf.Clamp01(elapsed / .16f);
                if (duration > 0)
                {
                    reveal = Mathf.Min(reveal, (duration - elapsed) / .18f);
                    lifetime.localScale = new Vector3(1 - elapsed / duration, 1, 1);
                }
                visibility.alpha = reveal;
                banner.anchoredPosition = new Vector2(0, -28 - banner.rect.height * .5f + 18 * (1 - reveal));
                if (duration <= 0 && reveal >= 1)
                {
                    _hideCoroutine = null;
                    yield break;
                }
                yield return null;
                elapsed += Time.unscaledDeltaTime;
            }
            _hideCoroutine = null;
            gameObject.SetActive(false);
        }
    }
}
