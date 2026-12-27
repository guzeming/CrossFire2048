using UnityEngine;

namespace OperationBlacktide.Client.Features.Lobby
{
    /// <summary>局部展开动效。始终从布局坐标计算，快速切页或暂停时不会漂移。</summary>
    [RequireComponent(typeof(CanvasGroup)), DisallowMultipleComponent]
    internal sealed class LobbyReveal : MonoBehaviour
    {
        private RectTransform panel;
        private CanvasGroup group;
        private Vector2 destination, offset;
        private float progress;

        internal static void Stop(Transform root)
        {
            var effect = root.GetComponent<LobbyReveal>();
            if (effect != null) effect.enabled = false;
        }

        internal static void Play(Transform root, float horizontal, float vertical = 0)
        {
            var effect = root.GetComponent<LobbyReveal>();
            if (effect == null) effect = root.gameObject.AddComponent<LobbyReveal>();
            else effect.enabled = false;
            effect.panel = (RectTransform)root;
            effect.group = root.GetComponent<CanvasGroup>();
            effect.destination = effect.panel.anchoredPosition;
            effect.offset = new Vector2(horizontal, vertical);
            effect.progress = 0;
            effect.enabled = true;
            effect.Update();
        }

        private void Update()
        {
            progress = Mathf.Min(progress + Time.unscaledDeltaTime / .22f, 1f);
            float remaining = 1 - progress;
            group.alpha = Mathf.Min(1, progress * 2);
            panel.anchoredPosition = destination + offset * (remaining * remaining * remaining);
            if (progress >= 1) enabled = false;
        }

        private void OnDisable()
        {
            if (panel == null) return;
            panel.anchoredPosition = destination;
            group.alpha = progress = 1;
            enabled = false;
        }
    }
}
