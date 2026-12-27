using System.Collections.Generic;
using OperationBlacktide.Client.App;
using OperationBlacktide.Client.UI;
using UnityEngine;
using UnityEngine.UI;

namespace OperationBlacktide.Client.Features.Lobby
{
    public sealed class SettingsPanel : UIPanel
    {
        [SerializeField] private Toggle fullscreenToggle;
        [SerializeField] private Toggle performanceStatsToggle;
        [SerializeField] private Toggle assistantToggle;
        [SerializeField] private Button assistantDownloadButton;
        [SerializeField] private Text assistantInstallStatus, assistantDownloadLabel;
        [SerializeField] private Text assistantPackageDetails, assistantTransferStatus;
        [SerializeField] private Image assistantDownloadProgress;
        [SerializeField] private SettingsResolutionDropdown resolutionDropdown;
        [SerializeField] private Button saveButton, backButton, saveAndLeaveButton, discardButton, cancelButton;
        [SerializeField] private Text statusText;
        [SerializeField] private CanvasGroup controls;
        [SerializeField] private GameObject unsavedPrompt;
        [SerializeField] private Button[] categoryButtons;
        [SerializeField] private GameObject[] categoryPages;
        private List<Vector2Int> resolutions;
        private DisplaySettings.Value original, draft;
        private bool quitAfterPrompt;
        private bool originalAssistant, draftAssistant;
        private LocalAssistantInstallation installation;
        private Button undoButton;
        private SwitchView[] switches;
        private RawImage artwork;
        private RectTransform activePage;
        private float slide;
        public bool HasUnsavedChanges => !draft.Equals(original) || draftAssistant != originalAssistant;

        protected override void OnOpen(object args)
        {
            if (undoButton == null) ComposeSettings();
            FitSheet();
            original = draft = DisplaySettings.Current;
            originalAssistant = draftAssistant = LocalAssistantSettings.Enabled;
            assistantToggle.SetIsOnWithoutNotify(draftAssistant);
            assistantToggle.onValueChanged.AddListener(OnAssistantChanged);
            installation = LocalAssistantInstallation.Instance;
            installation.Changed += RefreshAssistant;
            AddButton(assistantDownloadButton, OnAssistantDownload);
            RefreshAssistant();
            resolutions = DisplaySettings.Resolutions(original);
            resolutionDropdown.ClearOptions();
            resolutionDropdown.AddOptions(resolutions.ConvertAll(size => $"{size.x} × {size.y}"));
            resolutionDropdown.SetValueWithoutNotify(resolutions.IndexOf(new Vector2Int(draft.width, draft.height)));
            fullscreenToggle.SetIsOnWithoutNotify(draft.fullscreen);
            fullscreenToggle.onValueChanged.AddListener(OnFullscreenChanged);
            performanceStatsToggle.SetIsOnWithoutNotify(draft.ShowPerformanceStats);
            performanceStatsToggle.onValueChanged.AddListener(OnPerformanceStatsChanged);
            resolutionDropdown.onValueChanged.AddListener(OnResolutionChanged);
            Application.wantsToQuit += OnWantsToQuit;
            AddButton(saveButton, Save);
            AddButton(undoButton, UndoChanges);
            AddButton(backButton, RequestClose);
            AddButton(saveAndLeaveButton, () => { Save(); Leave(); });
            AddButton(discardButton, Leave);
            AddButton(cancelButton, CancelPrompt);
            for (int i = 0; i < categoryButtons.Length; i++)
            {
                int index = i;
                AddButton(categoryButtons[i], () => SelectCategory(index));
            }
            SelectCategory(0);
            quitAfterPrompt = false;
            SetPrompt(false);
            RefreshStatus();
            foreach (var view in switches) view.Update(true);
        }

        protected override void OnClose()
        {
            fullscreenToggle.onValueChanged.RemoveListener(OnFullscreenChanged);
            performanceStatsToggle.onValueChanged.RemoveListener(OnPerformanceStatsChanged);
            assistantToggle.onValueChanged.RemoveListener(OnAssistantChanged);
            if (installation != null) installation.Changed -= RefreshAssistant;
            resolutionDropdown.onValueChanged.RemoveListener(OnResolutionChanged);
            Application.wantsToQuit -= OnWantsToQuit;
            if (resolutionDropdown.IsExpanded) resolutionDropdown.Hide();
            SetPrompt(false);
        }

        private void ComposeSettings()
        {
            var background = transform.Find("Background");
            background.GetComponent<Image>().color = BlackGoldTheme.Ink;
            var art = UILoadingShade.TeamArt(null);
            if (art != null)
            {
                artwork = new GameObject("StrikeTeam", typeof(RectTransform), typeof(RawImage)).GetComponent<RawImage>();
                artwork.gameObject.layer = gameObject.layer;
                artwork.transform.SetParent(background, false);
                artwork.raycastTarget = false;
                artwork.texture = art;
                artwork.color = new Color(1, 1, 1, .12f);
                artwork.rectTransform.anchorMin = Vector2.zero;
                artwork.rectTransform.anchorMax = Vector2.one;
                artwork.rectTransform.offsetMin = artwork.rectTransform.offsetMax = Vector2.zero;
            }

            Transform sheet = controls.transform;
            BlackGoldTheme.Crest(sheet, Vector2.up, new Vector2(92, -78), 60);
            var title = sheet.Find("Title").GetComponent<Text>();
            title.rectTransform.anchoredPosition += new Vector2(76, 0);
            title.fontSize = 48;
            title.fontStyle = FontStyle.BoldAndItalic;
            for (int i = 0; i < categoryPages.Length; i++)
            {
                var pageTitle = categoryPages[i].transform.Find("Title").GetComponent<Text>();
                pageTitle.fontSize = 36;
                pageTitle.fontStyle = FontStyle.BoldAndItalic;
                var tab = categoryButtons[i].GetComponentInChildren<Text>(true);
                tab.fontStyle = FontStyle.Bold;
                tab.rectTransform.anchoredPosition += new Vector2(16, 0);
                foreach (Transform row in categoryPages[i].transform)
                {
                    var plate = row.Find("Background");
                    if (plate != null) BlackGoldTheme.SurfaceFor(plate.GetComponent<Image>());
                }
            }
            BlackGoldTheme.SurfaceFor(assistantDownloadButton.transform.parent.GetComponent<Image>());
            assistantDownloadProgress.color = BlackGoldTheme.Mint;
            resolutionDropdown.Compose();
            switches = new[] { new SwitchView(fullscreenToggle), new SwitchView(performanceStatsToggle),
                new SwitchView(assistantToggle) };

            undoButton = Instantiate(backButton, sheet, false);
            undoButton.name = "UndoChanges";
            var undo = (RectTransform)undoButton.transform;
            undo.anchorMin = undo.anchorMax = Vector2.right;
            undo.anchoredPosition = new Vector2(-514, 72);
            undoButton.GetComponentInChildren<Text>().text = "撤销修改";
            var saveLabel = saveButton.GetComponentInChildren<Text>();
            saveLabel.text = "保存    Ctrl+S";
            statusText.rectTransform.anchorMin = Vector2.zero;
            statusText.rectTransform.anchorMax = Vector2.right;
            statusText.rectTransform.offsetMin = new Vector2(306, 52);
            statusText.rectTransform.offsetMax = new Vector2(-650, 92);
            statusText.color = BlackGoldTheme.Coral;
            var promptTitle = unsavedPrompt.transform.Find("Dialog/Title").GetComponent<Text>();
            promptTitle.fontStyle = FontStyle.BoldAndItalic;
            promptTitle.fontSize = 36;
        }

        private void OnRectTransformDimensionsChange()
        {
            if (undoButton != null && IsOpen) FitSheet();
        }

        private void FitSheet()
        {
            Vector2 size = ((RectTransform)transform).rect.size;
            if (size.x < 1 || size.y < 1) return;
            float scale = Mathf.Min(1, Mathf.Min(size.x / 1340, size.y / 900));
            var sheet = (RectTransform)controls.transform;
            sheet.sizeDelta = new Vector2(Mathf.Min(2100, size.x / scale), size.y / scale) - size;
            sheet.localScale = Vector3.one * scale;
            UILoadingShade.Cover(artwork, true);
        }

        private void LateUpdate()
        {
            if (!IsOpen) return;
            if (slide < 1)
            {
                slide = Mathf.MoveTowards(slide, 1, Time.unscaledDeltaTime / .2f);
                activePage.anchoredPosition = new Vector2(26 * Mathf.Pow(1 - slide, 3), 0);
            }
            foreach (var view in switches) view.Update(false);
            if (!unsavedPrompt.activeSelf && !resolutionDropdown.IsExpanded &&
                GameSceneFlow.Instance?.IsLoading != true && HasUnsavedChanges &&
                Input.GetKeyDown(KeyCode.S) && (Input.GetKey(KeyCode.LeftControl) || Input.GetKey(KeyCode.RightControl)))
                saveButton.onClick.Invoke();
        }

        private void UndoChanges()
        {
            draft = original;
            draftAssistant = originalAssistant;
            fullscreenToggle.SetIsOnWithoutNotify(draft.fullscreen);
            performanceStatsToggle.SetIsOnWithoutNotify(draft.ShowPerformanceStats);
            assistantToggle.SetIsOnWithoutNotify(draftAssistant);
            resolutionDropdown.SetValueWithoutNotify(resolutions.IndexOf(new Vector2Int(draft.width, draft.height)));
            RefreshAssistant();
            RefreshStatus();
        }

        public override bool HandleBackInput()
        {
            if (resolutionDropdown.IsExpanded) resolutionDropdown.Hide();
            else if (unsavedPrompt.activeSelf) CancelPrompt();
            else RequestClose();
            return true;
        }

        private void OnFullscreenChanged(bool value) { draft.fullscreen = value; RefreshStatus(); }
        private void OnPerformanceStatsChanged(bool value) { draft.ShowPerformanceStats = value; RefreshStatus(); }
        private void OnAssistantChanged(bool value) { draftAssistant = value; RefreshStatus(); RefreshAssistant(); }
        private void OnAssistantDownload()
        {
            if (installation.IsBusy) installation.Cancel();
            else installation.Download();
        }
        private void RefreshAssistant()
        {
            bool supported = LocalAssistantInstallation.Supported;
            bool installed = supported && LocalAssistantInstallation.FindModels() != null;
            bool busy = installation.IsBusy;
            // A previously enabled setting can always be switched off, even if files went missing.
            assistantToggle.interactable = !busy && ((installed && supported) || draftAssistant);
            bool available = LocalAssistantInstallation.SourceConfigured;
            assistantDownloadButton.interactable = supported && !installed && !installation.IsCancelling && (busy || available);
            assistantDownloadLabel.text = busy ? (installation.IsCancelling ? "正在暂停" : "暂停下载") : installed ? "已安装" : !available ? "尚未发布"
                : installation.Stage == "paused" ? "继续下载" : installation.Stage == "error" ? "重试下载" : "下载组件";
            assistantInstallStatus.text = !supported ? "当前仅支持 Windows" : busy ? installation.Status
                : installed ? "已安装 · 开启并保存后，在大厅按 T 对话"
                : !available ? "组件尚未发布，暂时无法下载" : string.IsNullOrEmpty(installation.Status) ? "尚未下载，可在后台下载" : installation.Status;
            var package = LocalAssistantInstallation.Manifest;
            assistantPackageDetails.text = package != null ? $"整套组件 · v{package.version} · 下载 {LocalAssistantInstallation.Size(package.downloadBytes)} · 安装 {LocalAssistantInstallation.Size(package.installedBytes)}" : "组件暂不可用";
            string size = LocalAssistantInstallation.Size(installation.TotalBytes);
            assistantTransferStatus.text = installed ? "已就绪 · 安装后可离线使用" : $"{LocalAssistantInstallation.Size(installation.DownloadedBytes)} / {size} · {installation.Progress * 100:0.0}%"
                + (busy && installation.Stage == "downloading" ? $" · {LocalAssistantInstallation.Size(installation.BytesPerSecond)}/s" : "");
            assistantDownloadProgress.fillAmount = installed ? 1 : installation.Progress;
        }
        private void SelectCategory(int index)
        {
            if (resolutionDropdown.IsExpanded) resolutionDropdown.Hide();
            for (int i = 0; i < categoryButtons.Length; i++)
            {
                bool selected = i == index;
                BlackGoldTheme.Select(categoryButtons[i], selected);
                categoryPages[i].SetActive(selected);
            }
            activePage = (RectTransform)categoryPages[index].transform;
            slide = 0;
        }
        private void OnResolutionChanged(int index)
        {
            if (index < 0 || index >= resolutions.Count) return;
            draft.width = resolutions[index].x; draft.height = resolutions[index].y; RefreshStatus();
        }
        private void RefreshStatus()
        {
            saveButton.interactable = undoButton.interactable = HasUnsavedChanges;
            statusText.text = HasUnsavedChanges ? "有未保存的修改" : "";
        }
        private void Save()
        {
            if (!draft.Equals(original)) DisplaySettings.Save(draft);
            LocalAssistantSettings.Save(draftAssistant);
            original = draft;
            originalAssistant = draftAssistant;
            RefreshStatus();
            UIManager.Instance.ShowToast("设置已保存");
        }
        private void RequestClose()
        {
            if (HasUnsavedChanges) SetPrompt(true);
            else UIManager.Instance.Close(this);
        }
        private bool OnWantsToQuit()
        {
            if (!HasUnsavedChanges) return true;
            quitAfterPrompt = true;
            if (resolutionDropdown.IsExpanded) resolutionDropdown.Hide();
            SetPrompt(true);
            return false;
        }
        private void CancelPrompt() { quitAfterPrompt = false; SetPrompt(false); }
        private void Leave()
        {
            bool quit = quitAfterPrompt;
            UIManager.Instance.Close(this);
            if (quit) GameSceneFlow.QuitGame();
        }
        private void SetPrompt(bool visible)
        {
            unsavedPrompt.SetActive(visible);
            controls.interactable = controls.blocksRaycasts = !visible;
            controls.alpha = visible ? .35f : 1;
            if (visible) cancelButton.Select();
        }

        // Keep the Toggle as the input owner. Its existing checkmark lights the track, while
        // the thumb remains visible in both positions and can reverse mid-transition.
        private sealed class SwitchView
        {
            private readonly Toggle toggle;
            private readonly Image thumb;
            private readonly Text label;
            private float progress;
            private bool enabled;

            public SwitchView(Toggle control)
            {
                toggle = control;
                BlackGoldTheme.Style(toggle);
                var hit = toggle.targetGraphic.rectTransform;
                foreach (Transform child in hit)
                    if (child.name == "Border") child.gameObject.SetActive(false);
                hit.anchorMin = Vector2.zero;
                hit.anchorMax = Vector2.one;
                hit.offsetMin = hit.offsetMax = Vector2.zero;
                toggle.targetGraphic.color = Color.white;
                toggle.targetGraphic.raycastTarget = true;
                toggle.transition = Selectable.Transition.ColorTint;
                var colors = toggle.colors;
                colors.normalColor = BlackGoldTheme.Ink;
                colors.highlightedColor = colors.selectedColor = new Color32(40, 59, 86, 255);
                colors.pressedColor = new Color32(34, 48, 71, 255);
                colors.disabledColor = new Color32(16, 21, 37, 105);
                colors.fadeDuration = .1f;
                toggle.colors = colors;
                label = toggle.GetComponentInChildren<Text>(true);
                label.rectTransform.offsetMin = new Vector2(126, 0);
                var track = Piece(hit, "Track", 72, 28);
                track.color = new Color32(70, 85, 110, 192);
                track.rectTransform.anchoredPosition = new Vector2(-98, 0);
                track.transform.SetAsFirstSibling();
                toggle.graphic.rectTransform.sizeDelta = track.rectTransform.sizeDelta;
                toggle.graphic.rectTransform.anchoredPosition = track.rectTransform.anchoredPosition;
                toggle.graphic.color = new Color32(96, 255, 228, 86);
                thumb = Piece(hit, "Thumb", 26, 20);
            }

            private static Image Piece(Transform parent, string name, int width, int height)
            {
                var piece = new GameObject(name, typeof(RectTransform), typeof(Image)).GetComponent<Image>();
                piece.gameObject.layer = parent.gameObject.layer;
                piece.transform.SetParent(parent, false);
                piece.raycastTarget = false;
                piece.rectTransform.sizeDelta = new Vector2(width, height);
                return piece;
            }

            public void Update(bool instant)
            {
                float target = toggle.isOn ? 1 : 0;
                if (!instant && progress == target && enabled == toggle.interactable) return;
                enabled = toggle.interactable;
                label.text = toggle.isOn ? "已开启" : "已关闭";
                progress = instant ? target : Mathf.MoveTowards(progress, target, Time.unscaledDeltaTime / .14f);
                float ease = Mathf.SmoothStep(0, 1, progress);
                thumb.rectTransform.anchoredPosition = new Vector2(-117 + 38 * ease, 0);
                Color tint = enabled ? Color.Lerp(BlackGoldTheme.Muted, BlackGoldTheme.Mint, ease)
                    : (Color)new Color32(123, 136, 158, 255);
                thumb.color = label.color = tint;
            }
        }
    }
}
