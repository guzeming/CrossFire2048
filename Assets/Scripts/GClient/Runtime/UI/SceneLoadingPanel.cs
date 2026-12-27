using OperationBlacktide.Client.Features.Lobby;
using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.UI;

namespace OperationBlacktide.Client.UI
{
    /// <summary>跨场景加载遮罩。显示进度平滑追赶真实进度，不超过实际加载阶段。</summary>
    public sealed class SceneLoadingPanel : UIPanel
    {
        [SerializeField] private RawImage background;
        [SerializeField] private Texture lobbyBackground;
        [SerializeField] private Texture mapBackground;
        [SerializeField] private Text destination;
        [SerializeField] private Text status;
        [SerializeField] private Text percentage;
        [SerializeField] private RectTransform progressFill;

        private EventSystem inputSystem;
        private bool previousNavigation;
        private float progressVelocity;
        private int displayedPercentage = -1;
        private string progressMessage;
        private RectTransform content;
        private CanvasGroup captionGroup;
        private bool mapPreview;
        private float entrance;
        private const float ProgressSmoothTime = .18f;
        private const float ProgressMaxSpeed = .85f;
        public float Progress { get; private set; }
        public float DisplayedProgress { get; private set; }

        protected override void OnOpen(object args)
        {
            if (content == null) ComposeLoading();
            inputSystem = EventSystem.current;
            if (inputSystem != null)
            {
                previousNavigation = inputSystem.sendNavigationEvents;
                inputSystem.SetSelectedGameObject(null);
                inputSystem.sendNavigationEvents = false;
            }
        }

        public void SetDestination(string title, bool isMap, string mapAsset = null)
        {
            destination.text = title;
            mapPreview = isMap;
            background.texture = isMap ? (MapSelection.Preview(mapAsset) ?? mapBackground) :
                UILoadingShade.TeamArt(lobbyBackground);
            background.color = isMap ? new Color32(202, 214, 238, 255) : new Color32(255, 255, 255, 255);
            entrance = 0;
            AnimateContent();
            Progress = DisplayedProgress = progressVelocity = 0;
            displayedPercentage = -1;
            SetProgress(0, "正在加载场景");
            RenderProgress();
            UILoadingShade.Cover(background, !mapPreview);
        }

        private void ComposeLoading()
        {
            content = (RectTransform)destination.transform.parent;
            captionGroup = content.gameObject.AddComponent<CanvasGroup>();
            content.sizeDelta = new Vector2(-170, 216);
            content.Find("Accent")?.gameObject.SetActive(false);
            BlackGoldTheme.Crest(content, Vector2.zero, new Vector2(45, 147), 90);
            destination.color = BlackGoldTheme.Text;
            destination.fontStyle = FontStyle.BoldAndItalic;
            destination.resizeTextForBestFit = true;
            destination.resizeTextMinSize = 29;
            destination.resizeTextMaxSize = destination.fontSize = 72;
            destination.rectTransform.offsetMin = new Vector2(110, 84);
            destination.rectTransform.offsetMax = new Vector2(-235, -6);
            status.color = BlackGoldTheme.Text;
            status.fontSize = 25;
            status.rectTransform.offsetMin = new Vector2(0, 29);
            status.rectTransform.offsetMax = new Vector2(-235, -130);
            percentage.fontStyle = FontStyle.BoldAndItalic;
            percentage.fontSize = 78;
            percentage.color = BlackGoldTheme.Mint;
            percentage.rectTransform.offsetMin = new Vector2(0, 24);
            percentage.rectTransform.offsetMax = new Vector2(-12, -30);

            var track = (RectTransform)progressFill.parent;
            track.sizeDelta = new Vector2(0, 10);
            track.GetComponent<Image>().color = new Color32(61, 75, 104, 255);
            progressFill.GetComponent<Image>().color = BlackGoldTheme.Coral;
            progressFill.Find("Glow").GetComponent<Image>().color = new Color32(255, 101, 78, 25);
            progressFill.Find("Highlight").GetComponent<Image>().color = new Color32(255, 250, 239, 138);
            for (int i = 1; i < 10; ++i)
            {
                var tick = new GameObject("Tick", typeof(RectTransform), typeof(Image)).GetComponent<Image>();
                tick.gameObject.layer = gameObject.layer;
                tick.transform.SetParent(track, false);
                tick.raycastTarget = false;
                tick.color = BlackGoldTheme.Ink;
                tick.rectTransform.anchorMin = tick.rectTransform.anchorMax = new Vector2(i * .1f, .5f);
                tick.rectTransform.sizeDelta = new Vector2(4, 14);
                tick.rectTransform.localRotation = Quaternion.Euler(0, 0, -20);
            }
        }

        private void AnimateContent()
        {
            float ease = 1 - Mathf.Pow(1 - entrance, 3);
            captionGroup.alpha = ease;
            content.anchoredPosition = new Vector2((ease - 1) * 48, 166);
        }

        public void SetProgress(float value, string message)
        {
            Progress = Mathf.Max(Progress, Mathf.Clamp01(value));
            progressMessage = message;
        }

        private void LateUpdate()
        {
            if (!IsOpen) return;
            // 场景激活可能阻塞主线程；限制恢复后首帧的动画步长，避免再次跳一大截。
            float deltaTime = Mathf.Min(Time.unscaledDeltaTime, .05f);
            if (entrance < 1)
            {
                entrance = Mathf.MoveTowards(entrance, 1, deltaTime / .28f);
                AnimateContent();
            }
            float next = Mathf.SmoothDamp(DisplayedProgress, Progress, ref progressVelocity,
                ProgressSmoothTime, ProgressMaxSpeed, deltaTime);
            DisplayedProgress = Mathf.Clamp(next, DisplayedProgress, Progress);
            if (Progress - DisplayedProgress <= .0005f)
            {
                DisplayedProgress = Progress;
                progressVelocity = 0;
            }
            RenderProgress();
            // 新场景的默认选中项也不能在遮罩后接受 Submit/方向键。
            if (inputSystem != null && inputSystem.currentSelectedGameObject != null)
                inputSystem.SetSelectedGameObject(null);
        }

        private void RenderProgress()
        {
            progressFill.anchorMax = new Vector2(DisplayedProgress, 1);
            if (progressFill.gameObject.activeSelf != (DisplayedProgress > 0))
                progressFill.gameObject.SetActive(DisplayedProgress > 0);
            int value = Mathf.FloorToInt(DisplayedProgress * 100);
            if (value != displayedPercentage)
            {
                displayedPercentage = value;
                percentage.text = value + "%";
            }
            status.text = Progress >= 1 && DisplayedProgress < 1 ? "正在进入场景" : progressMessage;
        }

        private void OnRectTransformDimensionsChange()
        {
            if (IsOpen) UILoadingShade.Cover(background, !mapPreview);
        }

        protected override void OnClose() => RestoreNavigation();
        private void OnDestroy() => RestoreNavigation();
        private void RestoreNavigation()
        {
            if (inputSystem != null) inputSystem.sendNavigationEvents = previousNavigation;
            inputSystem = null;
        }
        public override bool HandleBackInput() => true;
    }
}
