using System.Linq;
using OperationBlacktide.Shared.Battle;
using OperationBlacktide.Client.App;
using OperationBlacktide.Client.Gameplay.UI;
using OperationBlacktide.Client.UI;
using OperationBlacktide.Client.Features.Account;
using UnityEngine;
using UnityEngine.UI;
using UnityEngine.EventSystems;
using static OperationBlacktide.Client.Features.Lobby.LobbyLayout;

namespace OperationBlacktide.Client.Features.Lobby
{
    /// <summary>
    /// 3D 大厅上的导航与操作 UI；角色和环境属于 LobbyScene。
    /// </summary>
    [UnityEngine.Scripting.APIUpdating.MovedFrom(true, "OperationBlacktide.Client.Features.Account", "Assembly-CSharp", "LobbyPanel")]
    public sealed class LobbyPanel : UIPanel
    {
        [SerializeField] private Text welcomeText;
        [SerializeField] private Button logoutButton;
        [SerializeField] private Button settingsButton;
        [SerializeField] private AuthClient authClient;
        [SerializeField] private Button[] tabButtons;
        [SerializeField] private Text[] tabLabels;
        [SerializeField] private GameObject[] tabIndicators;
        [SerializeField] private GameObject[] tabPages;
        [SerializeField] private Button modeButton;
        [SerializeField] private Button enterGameButton;
        [SerializeField] private GameObject modePicker;
        [SerializeField] private Button dismissModePickerButton;
        [SerializeField] private Button[] modeOptions;
        [SerializeField] private GameObject[] modeIndicators;
        [SerializeField] private Text modeNameText;
        [SerializeField] private Button[] mapOptions;
        [SerializeField] private Text mapSummary;
        [SerializeField] private LobbyLoadoutView loadoutView;

        private const int TrainingModeIndex = 2;
        // Keep existing equipment/career indices stable for authored references.
        public const int AgentTabIndex = 3;
        private static readonly string[] ModeNames = { "爆破模式", "联机测试场", "训练场" };
        private static readonly int[] NavigationOrder = { 0, AgentTabIndex, 1, 2 };
        private Text careerName;
        private RawImage mapPreview;
        private HudGlyph[] mapMarks, tabIcons;
        private Button done;
        private Transform menu;
        private LobbyChatPanel chat;
        internal bool ChoosingMap => modePicker != null && modePicker.activeSelf;
        private static readonly Color Muted = BlackGoldTheme.Muted;

        public int SelectedTabIndex { get; private set; }
        public int SelectedModeIndex { get; private set; }
        public LobbyLoadoutView LoadoutView => loadoutView;
        public string SelectedModeName => ModeNames[SelectedModeIndex];
        public string SelectedTabName => SelectedTabIndex >= 0 && SelectedTabIndex < tabLabels.Length
            ? tabLabels[SelectedTabIndex].text : "大厅";

        protected override void OnOpen(object args)
        {
            LobbyVoiceAssistant.Attach(this);
            LobbyChatPanel.Attach(this);
            chat = GetComponentInChildren<LobbyChatPanel>(true);
            if (careerName == null) PrepareLobby();
            if (authClient == null)
            {
                authClient = GameSceneFlow.Instance != null
                    ? GameSceneFlow.Instance.Auth : FindObjectOfType<AuthClient>();
            }

            if (welcomeText != null && authClient != null && authClient.Session.IsLoggedIn)
            {
                welcomeText.text = careerName.text = authClient.Session.Username;
            }

            if (logoutButton != null)
            {
                AddButton(logoutButton, OnLogoutClicked);
            }

            for (int i = 0; i < tabButtons.Length; i++)
            {
                int index = i;
                AddButton(tabButtons[i], () => SelectTab(index));
            }
            for (int i = 0; i < modeOptions.Length; i++)
            {
                int index = i;
                AddButton(modeOptions[i], () => OnModeClicked(index));
                var label = modeOptions[i].GetComponentInChildren<Text>(true);
                if (label != null) label.text = ModeNames[i];
            }
            for (int i = 0; i < (mapOptions?.Length ?? 0); i++)
            {
                // Older prefabs may still contain a button for a retired map.
                if (mapOptions[i] == null) continue;
                if (i >= MapCatalog.All.Count) { mapOptions[i].gameObject.SetActive(false); continue; }
                string id = MapCatalog.All[i].Id;
                AddButton(mapOptions[i], () => {
                    if (!MapSelection.Toggle(id)) UIManager.Instance?.ShowToast("请至少保留一张地图");
                    RefreshMaps();
                });
            }
            RefreshMaps();
            AddButton(modeButton, () => ShowPicker(!ChoosingMap));
            AddButton(dismissModePickerButton, () => ShowPicker(false));
            AddButton(done, () => ShowPicker(false));
            AddButton(enterGameButton, OnEnterGameClicked);
            AddButton(settingsButton, () => OpenPopup(UIPanelId.Settings));
            var root = UIRoot.Instance;
            if (root != null) AddEvent(h => root.UnhandledBackRequested += h, h => root.UnhandledBackRequested -= h, OnBackRequested);
            loadoutView?.Open(authClient != null ? authClient.Session.UserId : null);
            SelectTab(0);
            SelectMode(SelectedModeIndex);
        }

        private void PrepareLobby()
        {
            var top = transform.Find("TopBar");
            var font = tabLabels[0].font;
            top.Find("Logo").gameObject.SetActive(false);
            BlackGoldTheme.Crest(top, Left, new Vector2(67, 0), 53);
            var title = Label(top, font, "Title", "黑潮行动", 28, BlackGoldTheme.Text, FontStyle.BoldAndItalic);
            Place(title.transform, Left, 171, 0, 133, 54);
            var navigation = top.Find("Navigation");
            Place(navigation, Left, 586, 0, 624, 60);
            var symbols = new[] { HudGlyph.Shape.Base, HudGlyph.Shape.Operator, HudGlyph.Shape.Kit, HudGlyph.Shape.Medal };
            tabIcons = new HudGlyph[tabButtons.Length];
            for (int column = 0; column < NavigationOrder.Length; column++)
            {
                int i = NavigationOrder[column];
                Place(tabButtons[i].transform, Center, (column - 1.5f) * 143, 0, 139, 56);
                tabIcons[i] = HudGlyph.Place(tabButtons[i].transform, symbols[column], 27, 16, 24, Muted);
                Inset(tabLabels[i].transform, 38, 3, 6, 4);
                Type(tabLabels[i], 23, Muted, FontStyle.Bold, TextAnchor.MiddleCenter);
            }
            var prev = Label(navigation, font, "Previous", "Q", 17, Muted, FontStyle.BoldAndItalic);
            var next = Label(navigation, font, "Next", "E", 17, Muted, FontStyle.BoldAndItalic);
            Place(prev.transform, Left, 10, 0, 21, 32);
            Place(next.transform, Right, -10, 0, 21, 32);
            Place(welcomeText.transform, Right, -359, 0, 226, 44);
            Type(welcomeText, 18, BlackGoldTheme.Text, FontStyle.Bold, TextAnchor.MiddleRight);
            welcomeText.supportRichText = false;
            var dot = top.Find("OnlineDot");
            Place(dot, Right, -225, 0, 20, 24);
            dot.GetComponent<Text>().color = BlackGoldTheme.Mint;
            Place(settingsButton.transform, Right, -164, 0, 87, 44);
            Place(logoutButton.transform, Right, -69, 0, 87, 44);
            var wash = LobbyFacet.Add(transform, "UpperWash", new Color32(16, 21, 37, 236), Color.clear);
            Inset(wash.transform, 0, 0, 0, 0);
            wash.rectTransform.anchorMin = TopLeft;
            wash.rectTransform.offsetMin = new Vector2(0, -165);
            wash.transform.SetAsFirstSibling();
            AddEdge(true);
            AddEdge(false);

            var career = tabPages[2].transform;
            Place(career, TopLeft, 267, -291, 438, 360);
            Heading(career.Find("Title"), 0, -43);
            careerName = Label(career, font, "Player", "", 40, BlackGoldTheme.Mint, FontStyle.BoldAndItalic);
            Place(careerName.transform, TopLeft, 218, -135, 426, 68);
            Place(career.Find("Rule"), TopLeft, 218, -185, 425, 2);
            Place(career.Find("Detail"), TopLeft, 218, -231, 426, 44);
            Type(career.Find("Detail").GetComponent<Text>(), 22, BlackGoldTheme.Text);
            PreparePlayControls();
            PreparePicker();
        }

        private void AddEdge(bool left)
        {
            Color ink = new Color32(16, 21, 37, 225);
            var edge = LobbyFacet.Add(transform, "HangarWash", left ? ink : Color.clear,
                left ? Color.clear : ink, 155, true);
            Column(edge.transform, left ? 236 : -236, 0, 0, 824);
            edge.transform.SetAsFirstSibling();
        }

        private void PreparePlayControls()
        {
            var play = modeButton.transform.parent;
            Place(play, BottomRight, -282, 174, 472, 246);
            Place(modeButton.transform, Center, 0, 51, 472, 144);
            Place(enterGameButton.transform, Center, 0, -78, 472, 90);
            Type(enterGameButton.GetComponentInChildren<Text>(true), 32, BlackGoldTheme.OnAccent,
                FontStyle.Bold, TextAnchor.MiddleCenter);
            BlackGoldTheme.Style(enterGameButton, true);
            play.Find("ModeShade").gameObject.SetActive(false);
            mapPreview = play.Find("MapPreview").GetComponent<RawImage>();
            mapPreview.transform.SetParent(modeButton.transform, false);
            mapPreview.transform.SetAsFirstSibling();
            Place(mapPreview.transform, Right, -148, 0, 263, 118);
            mapPreview.color = Color.white;
            mapPreview.raycastTarget = false;
            var fade = LobbyFacet.Add(modeButton.transform, "MapFade", BlackGoldTheme.Ink, Color.clear, 0, true);
            Place(fade.transform, Right, -177, 0, 205, 118);
            fade.transform.SetSiblingIndex(1);
            Place(modeNameText.transform, Left, 146, 21, 238, 52);
            Type(modeNameText, 33, BlackGoldTheme.Text, FontStyle.BoldAndItalic);
            if (mapSummary != null)
            {
                Place(mapSummary.transform, Left, 157, -24, 260, 35);
                Type(mapSummary, 20, BlackGoldTheme.Mint);
            }
            foreach (string name in new[] { "ExpandRight", "ExpandLeft" })
                modeButton.transform.Find(name).GetComponent<Image>().color = BlackGoldTheme.Mint;
        }

        private void PreparePicker()
        {
            menu = modePicker.transform.Find("Menu");
            menu.GetComponent<Graphic>().raycastTarget = true;
            int maps = Mathf.Min(mapOptions?.Length ?? 0, MapCatalog.All.Count);
            float height = 403 + maps * 67;
            Place(menu, BottomRight, -282, 51 + height * .5f, 472, height);
            var title = menu.Find("Title").GetComponent<Text>();
            Place(title.transform, TopLeft, 234, -43, 418, 46);
            Type(title, 27, BlackGoldTheme.Text, FontStyle.BoldAndItalic);
            for (int i = 0; i < modeOptions.Length; i++)
            {
                var button = modeOptions[i];
                Place(button.transform, TopLeft, 236, -104 - 53 * i, 424, 47);
                var label = button.GetComponentInChildren<Text>(true);
                Inset(label.transform, 23, 0, 20, 0);
                Type(label, 20, BlackGoldTheme.Text);
                var bar = modeIndicators[i].GetComponent<Image>();
                bar.color = BlackGoldTheme.Mint;
                Place(bar.transform, Left, 8, 0, 4, 30);
            }
            var heading = menu.Find("MapHeading").GetComponent<Text>();
            Place(heading.transform, TopLeft, 170, -269, 284, 36);
            Type(heading, 20, BlackGoldTheme.Text);
            var hint = menu.Find("MapHint").GetComponent<Text>();
            Place(hint.transform, TopLeft, 335, -269, 220, 31);
            Type(hint, 15, BlackGoldTheme.Muted, FontStyle.Normal, TextAnchor.MiddleRight);
            mapMarks = new HudGlyph[maps];
            for (int i = 0; i < maps; i++)
            {
                var option = mapOptions[i];
                if (option == null) continue;
                Place(option.transform, TopLeft, 236, -324 - 67 * i, 424, 60);
                var label = option.GetComponentInChildren<Text>(true);
                Place(label.transform, Left, 242, 0, 244, 40);
                Type(label, 20, BlackGoldTheme.Text);
                var go = new GameObject("Map", typeof(RectTransform), typeof(RawImage));
                go.layer = option.gameObject.layer;
                go.transform.SetParent(option.transform, false);
                Place(go.transform, Left, 62, 0, 86, 44);
                var thumbnail = go.GetComponent<RawImage>();
                thumbnail.raycastTarget = false;
                thumbnail.texture = MapSelection.Preview(MapCatalog.All[i].AssetName);
                mapMarks[i] = HudGlyph.Place(option.transform, HudGlyph.Shape.Check, 378, 18, 24, BlackGoldTheme.Mint);
            }
            var close = new GameObject("ConfirmMaps", typeof(RectTransform), typeof(Image), typeof(Button));
            close.layer = menu.gameObject.layer;
            close.transform.SetParent(menu, false);
            Place(close.transform, Vector2.zero, 236, 54, 424, 60);
            done = close.GetComponent<Button>();
            done.targetGraphic = close.GetComponent<Image>();
            var action = Label(close.transform, title.font, "Label", "完成", 23,
                BlackGoldTheme.OnAccent, FontStyle.Bold, TextAnchor.MiddleCenter);
            Inset(action.transform, 12, 0, 12, 0);
            BlackGoldTheme.Style(done, true);
        }

        private void Update()
        {
            if (!IsOpen || !Input.anyKeyDown || ChoosingMap || GameSceneFlow.Instance?.IsLoading == true ||
                UIManager.Instance?.GetStackCount(UILayer.Popup) > 0 || !string.IsNullOrEmpty(Input.compositionString)) return;
            var focus = EventSystem.current != null ? EventSystem.current.currentSelectedGameObject : null;
            if (focus != null && focus.GetComponentInParent<InputField>() != null) return;
            int direction = Input.GetKeyDown(KeyCode.Q) ? -1 : Input.GetKeyDown(KeyCode.E) ? 1 : 0;
            if (direction != 0)
            {
                int current = System.Array.IndexOf(NavigationOrder, SelectedTabIndex);
                int next = NavigationOrder[(current + direction + NavigationOrder.Length) % NavigationOrder.Length];
                if (tabButtons[next].IsActive() && tabButtons[next].IsInteractable()) tabButtons[next].onClick.Invoke();
            }
            else if (SelectedTabIndex == AgentTabIndex)
            {
                for (int i = 0; i < 5; i++)
                    if (Input.GetKeyDown((KeyCode)((int)KeyCode.Alpha1 + i))) loadoutView?.SelectAgentAt(i);
            }
        }

        private void ShowPicker(bool value)
        {
            if (value && chat != null) chat.HandleBack();
            modePicker.SetActive(value);
            modeButton.transform.parent.gameObject.SetActive(!value && SelectedTabIndex == 0);
            if (value)
            {
                modePicker.transform.SetAsLastSibling();
                LobbyReveal.Play(menu, 32);
            }
            else if (SelectedTabIndex == 0) LobbyReveal.Play(modeButton.transform.parent, 0, -24);
        }

        protected override void OnClose()
        {
            loadoutView?.Close();
            if (ChoosingMap) ShowPicker(false);
        }

        private void OnBackRequested()
        {
            if (!IsOpen) return;
            if (chat != null && chat.HandleBack()) return;
            if (ChoosingMap) ShowPicker(false);
            else OpenPopup(UIPanelId.LobbyMenu);
        }

        private void OpenPopup(UIPanelId id)
        {
            if (GameSceneFlow.Instance != null && GameSceneFlow.Instance.IsLoading) return;
            if (ChoosingMap) ShowPicker(false);
            UIManager.Instance.Push(id);
        }

        internal void SelectTab(int index)
        {
            SelectedTabIndex = index;
            for (int i = 0; i < tabButtons.Length; i++)
            {
                tabLabels[i].color = i == index ? BlackGoldTheme.Text : Muted;
                tabIcons[i].color = i == index ? BlackGoldTheme.Mint : Muted;
                tabIndicators[i].SetActive(i == index);
                BlackGoldTheme.Select(tabButtons[i], i == index);
                tabPages[i].SetActive(i == index);
            }
            if (ChoosingMap) ShowPicker(false);
            loadoutView?.SetTab(index);
            if (index == 0) LobbyReveal.Play(modeButton.transform.parent, 0, -36);
            if (index == 2) LobbyReveal.Play(tabPages[index].transform, -42);
        }

        private void SelectMode(int index)
        {
            SelectedModeIndex = Mathf.Clamp(index, 0, ModeNames.Length - 1);
            modeNameText.text = ModeNames[SelectedModeIndex];
            for (int i = 0; i < modeIndicators.Length; i++)
            {
                modeIndicators[i].SetActive(i == SelectedModeIndex);
                BlackGoldTheme.Select(modeOptions[i], i == SelectedModeIndex);
                modeOptions[i].GetComponentInChildren<Text>(true).color =
                    i == SelectedModeIndex ? BlackGoldTheme.Mint : BlackGoldTheme.Text;
            }
        }

        private void OnModeClicked(int index)
        {
            if (GameSceneFlow.Instance != null && GameSceneFlow.Instance.IsLoading) return;
            SelectMode(index);
        }

        private void RefreshMaps()
        {
            var selected = MapSelection.Selected;
            if (mapPreview != null) mapPreview.texture = MapSelection.Preview(MapCatalog.Get(selected[0]).AssetName);
            if (mapSummary != null) mapSummary.text = MapCatalog.Describe(selected);
            for (int i = 0; i < Mathf.Min(mapOptions?.Length ?? 0, MapCatalog.All.Count); i++)
            {
                if (mapOptions[i] == null) continue;
                bool chosen = selected.Contains(MapCatalog.All[i].Id);
                mapMarks[i].enabled = chosen;
                var label = mapOptions[i].GetComponentInChildren<Text>(true);
                label.text = MapCatalog.All[i].Name;
                label.color = chosen ? BlackGoldTheme.Mint : BlackGoldTheme.Text;
                BlackGoldTheme.Select(mapOptions[i], chosen);
            }
        }

        private void OnEnterGameClicked()
        {
            if (SelectedModeIndex == TrainingModeIndex)
            {
                GameSceneFlow.Instance?.EnterTrainingGround();
                return;
            }

            if (SelectedModeIndex == 1) { GameSceneFlow.Instance?.RequestBattleArena(); return; }
            OperationBlacktide.Client.Features.Demolition.DemolitionGateway.Get()?.Open();
        }

        private void OnLogoutClicked()
        {
            GameSceneFlow.Instance?.Logout();
        }
    }
}
