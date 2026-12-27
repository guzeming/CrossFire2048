using System.Collections;
using System.Collections.Generic;
using OperationBlacktide.Client.Content;
using System.Linq;
using UnityEngine;
using UnityEngine.UI;
using OperationBlacktide.Client.UI;
using static OperationBlacktide.Client.Features.Lobby.LobbyLayout;

namespace OperationBlacktide.Client.Features.Lobby
{
    public sealed class LobbyLoadoutView : MonoBehaviour
    {
        public EquipmentCatalog catalog;
        public Text roleName, selectedName, statusText;
        public Button ctButton, tButton, equipButton, bothTeamsButton, displayButton, inspectButton;
        public Button[] categories;
        public GameObject teamControls, agentsPanel, equipmentPage, playControls, equipmentBackdrop;
        public RectTransform agentContent, slotContent, optionContent;
        public LobbyLoadoutRow agentTemplate, slotTemplate, optionTemplate;
        private LobbyLoadoutPreview preview;
        private EquipmentCategory category = EquipmentCategory.Rifles;
        private string selectedSlot, selectedWeapon;
        private int tab;
        private bool initialized;
        private readonly List<LobbyLoadoutRow> roster = new List<LobbyLoadoutRow>();
        private readonly List<LobbyLoadoutRow> slots = new List<LobbyLoadoutRow>();
        private readonly List<LobbyLoadoutRow> options = new List<LobbyLoadoutRow>();
        private Coroutine rosterMotion;
        private LobbyFacet hero;
        private Text teamName, displayName;
        private Button agentShortcut;
        private RectTransform shortcutHint;
        private Image displayIcon;
        private int activeAgent;
        public LobbyLoadoutStore Store { get; private set; }
        public string SelectedWeaponId => selectedWeapon;

        public void Open(string userId)
        {
            if (catalog == null || string.IsNullOrEmpty(userId)) return;
            if (!initialized)
            {
                PrepareLayout();
                ctButton.onClick.AddListener(() => SelectTeam(EquipmentTeam.CT));
                tButton.onClick.AddListener(() => SelectTeam(EquipmentTeam.T));
                equipButton.onClick.AddListener(EquipSelected);
                bothTeamsButton.onClick.AddListener(EquipBoth);
                displayButton.onClick.AddListener(DisplaySelected);
                inspectButton.onClick.AddListener(() => preview?.Inspect());
                for (int i = 0; i < categories.Length; i++)
                {
                    int index = i;
                    categories[i].onClick.AddListener(() => SelectCategory((EquipmentCategory)index));
                }
                initialized = true;
            }
            Store = new LobbyLoadoutStore(catalog, userId);
            preview = FindObjectOfType<LobbyLoadoutPreview>();
            if (preview == null)
            {
                var character = GameObject.Find("CT_SAS_Character");
                if (character != null) preview = character.AddComponent<LobbyLoadoutPreview>();
            }
            selectedSlot = "rifle.main";
            category = EquipmentCategory.Rifles;
            selectedWeapon = Store.Equipped(Store.Team, selectedSlot).id;
            agentsPanel.SetActive(false);
            // LobbyPanel opens the initial page after the account and scene preview are ready.
        }

        public void Close()
        {
            agentsPanel.SetActive(false);
            if (rosterMotion != null) StopCoroutine(rosterMotion);
            rosterMotion = null;
            Store = null;
            preview = null;
        }

        public void SetTab(int index)
        {
            tab = index;
            if (Store == null) return;
            bool selectingAgent = index == LobbyPanel.AgentTabIndex;
            equipmentPage.SetActive(index == 1);
            if (equipmentBackdrop != null) equipmentBackdrop.SetActive(index == 1 || selectingAgent);
            teamControls.SetActive(index == 1 || selectingAgent);
            var teams = (RectTransform)teamControls.transform;
            Place(teams, TopLeft, 257, -219, 426, 52);
            agentsPanel.SetActive(selectingAgent);
            playControls.SetActive(index == 0);
            var profile = roleName.transform.parent;
            profile.gameObject.SetActive(index != 1);
            hero.raycastTarget = agentShortcut.enabled = !selectingAgent;
            shortcutHint.gameObject.SetActive(!selectingAgent);
            LobbyReveal.Stop(profile);
            Place(profile, index == 0 ? Left : Right, index == 0 ? 267 : -267, 0, 438, 530);
            statusText.text = "";
            if (index == 1) PreviewSelection(); else PreviewSaved();
            Refresh();
            if (index != 1) LobbyReveal.Play(profile, index == 0 ? -46 : 46);
            if (selectingAgent) LobbyReveal.Play(agentContent.parent, -42);
            if (index == 1)
            {
                LobbyReveal.Play(slotContent.parent.parent, -42);
                LobbyReveal.Play(selectedName.transform.parent, 42);
            }
        }

        private void PrepareLayout()
        {
            var page = agentsPanel.transform;
            Place(page, TopLeft, 356, -374, 624, 524);
            Heading(page.Find("Title"), 0, -42);
            Place(ctButton.transform, Center, -108, 0, 208, 52);
            Place(tButton.transform, Center, 108, 0, 208, 52);
            // Reuse the original list and its button template. The deck fits the full team at once.
            agentContent.parent.GetComponent<ScrollRect>().enabled = false;
            agentContent.GetComponent<VerticalLayoutGroup>().enabled = false;
            agentContent.GetComponent<ContentSizeFitter>().enabled = false;
            Place(agentContent.parent, TopLeft, 312, -332, 624, 332);
            Place(agentContent, Center, 0, 0, 624, 332);
            PrepareProfile();

            var gear = equipmentPage.transform;
            Heading(gear.Find("Title"), 44, -154);
            int[] order = { 0, 1, 5, 2, 3, 4 };
            for (int i = 0; i < order.Length; i++)
            {
                var button = categories[order[i]];
                Place(button.transform, TopLeft, 77 + i * 72, -283, 67, 45);
                var label = button.GetComponentInChildren<Text>(true);
                Inset(label.transform, 3, 0, 3, 0);
                Type(label, 19, BlackGoldTheme.Text, FontStyle.Bold, TextAnchor.MiddleCenter);
            }
            Column(slotContent.parent.parent, 257, 325, 93, 426);
            Inset(slotContent.parent, 0, 0, 0, 0);
            ConfigureList(slotContent, slotTemplate, 426, 88);
            var detail = selectedName.transform.parent;
            Column(detail, -268, 122, 90, 444);
            Place(selectedName.transform, TopLeft, 222, -34, 426, 64);
            Type(selectedName, 42, BlackGoldTheme.Text, FontStyle.BoldAndItalic);
            Inset(optionContent.parent, 9, 251, 9, 82);
            ConfigureList(optionContent, optionTemplate, 426, 108);
            Place(statusText.transform, Vector2.zero, 222, 221, 426, 38);
            Type(statusText, 18, BlackGoldTheme.Mint, FontStyle.Bold, TextAnchor.MiddleCenter);
            Place(equipButton.transform, Vector2.zero, 222, 159, 426, 68);
            BlackGoldTheme.Style(equipButton, true);
            Place(bothTeamsButton.transform, Vector2.zero, 222, 88, 426, 52);
            Place(displayButton.transform, Vector2.zero, 113, 26, 208, 52);
            Place(inspectButton.transform, Vector2.zero, 331, 26, 208, 52);
        }

        private static void ConfigureList(RectTransform content, LobbyLoadoutRow template, float width, float height)
        {
            content.sizeDelta = new Vector2(width, 0);
            var cell = template.GetComponent<LayoutElement>();
            cell.preferredWidth = width;
            cell.preferredHeight = height;
            content.parent.GetComponent<ScrollRect>().scrollSensitivity = 50;
        }

        private void PrepareProfile()
        {
            var profile = roleName.transform.parent;
            var frame = LobbyFacet.Add(profile, "Edge", BlackGoldTheme.Coral, BlackGoldTheme.Violet, 50);
            Place(frame.transform, Center, 0, 44, 438, 440);
            hero = LobbyFacet.Add(profile, "AgentPortrait", Color.white, Color.white, 50);
            Place(hero.transform, Center, 0, 46, 430, 430);
            var shadow = LobbyFacet.Add(profile, "Caption", Color.clear, BlackGoldTheme.Ink, 26);
            Place(shadow.transform, Center, -12, -59, 406, 220);
            agentShortcut = profile.gameObject.AddComponent<Button>();
            agentShortcut.targetGraphic = hero;
            var colors = agentShortcut.colors;
            colors.highlightedColor = new Color(1.12f, 1.12f, 1.12f, 1);
            colors.pressedColor = new Color(.83f, .88f, .98f, 1);
            colors.fadeDuration = .12f;
            agentShortcut.colors = colors;
            UISoundFeedback.Attach(agentShortcut, UISoundCue.Agents);
            agentShortcut.onClick.AddListener(() => GetComponent<LobbyPanel>().SelectTab(LobbyPanel.AgentTabIndex));
            shortcutHint = LobbyFacet.Add(profile, "SelectAgent", BlackGoldTheme.Mint, BlackGoldTheme.Mint, 5).rectTransform;
            Place(shortcutHint, Center, 146, 226, 98, 37);
            var select = Label(shortcutHint, roleName.font, "Action", "选角  >", 18,
                BlackGoldTheme.OnAccent, FontStyle.Bold, TextAnchor.MiddleCenter);
            Inset(select.transform, 6, 0, 6, 0);
            teamName = Label(profile, roleName.font, "Team", "", 18, BlackGoldTheme.Mint, FontStyle.BoldAndItalic);
            Place(teamName.transform, Center, -16, -70, 322, 30);
            roleName.transform.SetAsLastSibling();
            Place(roleName.transform, Center, -16, -123, 332, 78);
            Type(roleName, 54, BlackGoldTheme.Text, FontStyle.BoldAndItalic);

            // Open exactly the weapon shown on the profile, including non-rifle categories.
            var go = new GameObject("DisplayWeapon", typeof(RectTransform), typeof(Image), typeof(Button));
            go.layer = profile.gameObject.layer;
            go.transform.SetParent(profile, false);
            Place(go.transform, Center, 0, -224, 438, 78);
            var displayShortcut = go.GetComponent<Button>();
            displayShortcut.targetGraphic = go.GetComponent<Image>();
            displayName = Label(go.transform, roleName.font, "Weapon", "", 22, BlackGoldTheme.Text, FontStyle.BoldAndItalic);
            Place(displayName.transform, Left, 242, 0, 184, 44);
            var gear = Label(go.transform, roleName.font, "Action", "装备  >", 17, BlackGoldTheme.Mint);
            Place(gear.transform, Right, -46, 0, 68, 36);
            var icon = new GameObject("WeaponIcon", typeof(RectTransform), typeof(Image));
            icon.layer = go.layer;
            icon.transform.SetParent(go.transform, false);
            Place(icon.transform, Left, 76, 0, 116, 66);
            displayIcon = icon.GetComponent<Image>();
            displayIcon.raycastTarget = false;
            displayIcon.preserveAspect = true;
            BlackGoldTheme.Style(displayShortcut, false);
            displayShortcut.onClick.AddListener(() =>
            {
                var shown = catalog.Weapon(Store.Current.displayWeaponId);
                category = shown.category;
                selectedSlot = shown.slot;
                selectedWeapon = shown.id;
                slotContent.anchoredPosition = optionContent.anchoredPosition = Vector2.zero;
                GetComponent<LobbyPanel>().SelectTab(1);
            });
        }

        public void SelectTeam(EquipmentTeam team)
        {
            if (Store == null) return;
            if (Store.Team == team) return;
            Store.SelectTeam(team);
            slotContent.anchoredPosition = optionContent.anchoredPosition = Vector2.zero;
            var available = catalog.weapons.Where(w => w.Supports(team) && w.category == category).ToArray();
            if (!available.Any(w => w.slot == selectedSlot)) selectedSlot = available[0].slot;
            selectedWeapon = Store.Equipped(team, selectedSlot).id;
            statusText.text = "";
            Refresh();
            if (tab == 1) PreviewSelection(); else PreviewSaved();
        }

        public void SelectCategory(EquipmentCategory value)
        {
            if (category == value) return;
            category = value;
            slotContent.anchoredPosition = Vector2.zero;
            selectedSlot = catalog.weapons.First(w => w.Supports(Store.Team) && w.category == category).slot;
            SelectSlot(selectedSlot);
        }

        public void SelectSlot(string slot)
        {
            selectedSlot = slot;
            optionContent.anchoredPosition = Vector2.zero;
            selectedWeapon = Store.Equipped(Store.Team, slot).id;
            statusText.text = "";
            Refresh();
            PreviewSelection();
        }

        public void SelectWeapon(string id)
        {
            var weapon = catalog.Weapon(id);
            if (weapon == null || !weapon.Supports(Store.Team) || weapon.slot != selectedSlot) return;
            selectedWeapon = id;
            statusText.text = "";
            RefreshOptions();
            PreviewSelection();
        }

        public void SelectAgent(string id)
        {
            if (Store.Current.agentId == id || !Store.EquipAgent(id)) return;
            RefreshAgentArt(true);
            PreviewSaved();
        }

        public void EquipSelected()
        {
            if (!Store.EquipWeapon(selectedWeapon)) return;
            if (catalog.Weapon(selectedWeapon).held) Store.SetDisplayWeapon(selectedWeapon);
            statusText.text = "已装备至 " + Store.Team;
            Refresh();
            PreviewSelection();
        }

        private void EquipBoth()
        {
            if (!Store.EquipForBothTeams(selectedWeapon)) return;
            statusText.text = "已装备至 CT 和 T";
            Refresh();
        }

        private void DisplaySelected()
        {
            if (!Store.SetDisplayWeapon(selectedWeapon)) return;
            statusText.text = "已设为大厅展示武器";
            RefreshOptions();
        }

        private void PreviewSelection() => preview?.Show(catalog, Store.Current.agentId, selectedWeapon);
        private void PreviewSaved() => preview?.Show(catalog, Store.Current.agentId, Store.Current.displayWeaponId);

        private void Refresh()
        {
            if (tab != 1) RefreshAgentArt(false);
            Mark(ctButton, Store.Team == EquipmentTeam.CT); Mark(tButton, Store.Team == EquipmentTeam.T);
            if (tab != 1) return;
            for (int i = 0; i < categories.Length; i++) Mark(categories[i], i == (int)category);
            int count = 0;
            foreach (var slot in catalog.weapons.Where(w => w.Supports(Store.Team) && w.category == category).GroupBy(w => w.slot))
            {
                var equipped = Store.Equipped(Store.Team, slot.Key);
                var row = GetRow(slots, slotTemplate, slotContent, count++, SelectSlot);
                row.name = "Slot_" + slot.Key;
                row.BindWeapon(slot.Key, equipped.displayName, "", equipped.thumbnail, slot.Key == selectedSlot);
            }
            HideUnused(slots, count);
            RefreshOptions();
        }

        internal void SelectAgentAt(int index)
        {
            if (Store == null || index < 0 || index >= roster.Count || tab != LobbyPanel.AgentTabIndex) return;
            var row = roster[index];
            if (row.button.IsActive() && row.button.IsInteractable()) row.button.onClick.Invoke();
        }

        private void RefreshAgentArt(bool animate)
        {
            var selected = catalog.Agent(Store.Current.agentId);
            var item = catalog.Weapon(Store.Current.displayWeaponId);
            roleName.text = selected.displayName;
            teamName.text = Store.Team == EquipmentTeam.CT ? "CT   /   反恐精英" : "T   /   恐怖分子";
            teamName.color = Store.Team == EquipmentTeam.CT ? BlackGoldTheme.Mint : BlackGoldTheme.Coral;
            hero.SetPortrait(BlackGoldTheme.Portrait(selected));
            displayName.text = item.displayName;
            displayIcon.sprite = item.thumbnail;
            displayIcon.enabled = item.thumbnail != null;
            if (tab != LobbyPanel.AgentTabIndex) return;
            if (animate) LobbyReveal.Play(hero.transform, 26);
            if (rosterMotion != null) StopCoroutine(rosterMotion);
            int count = 0;
            foreach (var agent in catalog.agents)
            {
                if (agent.team != Store.Team) continue;
                if (count == roster.Count)
                {
                    var card = Instantiate(agentTemplate, agentContent);
                    card.gameObject.SetActive(true);
                    card.button.onClick.AddListener(() => SelectAgent(card.ItemId));
                    roster.Add(card);
                }
                var row = roster[count];
                row.gameObject.SetActive(true);
                row.name = "Agent_" + agent.id;
                bool chosen = agent.id == selected.id;
                if (chosen) activeAgent = count;
                row.BindAgent(agent.id, agent.displayName, BlackGoldTheme.Portrait(agent), count++, chosen);
            }
            for (int i = count; i < roster.Count; i++) roster[i].gameObject.SetActive(false);
            rosterMotion = StartCoroutine(ArrangeRoster(count, animate));
        }

        // Preserve total width while adjoining diagonal portraits open and close together.
        private IEnumerator ArrangeRoster(int count, bool animate)
        {
            const float gap = 7;
            var widths = new float[count];
            for (int i = 0; i < count; i++) widths[i] = ((RectTransform)roster[i].transform).sizeDelta.x - LobbyLoadoutRow.Skew;
            float unit = (agentContent.rect.width - LobbyLoadoutRow.Skew - (count - 1) * gap) / (count + 1.15f);
            float time = animate ? 0 : 1;
            while (true)
            {
                float x = 0;
                for (int i = 0; i < count; i++)
                {
                    float target = i == activeAgent ? unit * 2.15f : unit;
                    float width = Mathf.Lerp(widths[i], target, 1 - Mathf.Pow(1 - time, 3));
                    roster[i].SetSpan(x, width, agentContent.rect.height);
                    x += width + gap;
                }
                if (time >= 1) yield break;
                yield return null;
                time = Mathf.Min(1, time + Time.unscaledDeltaTime / .24f);
            }
        }

        private void RefreshOptions()
        {
            int count = 0;
            var available = catalog.Options(Store.Team, selectedSlot);
            foreach (var item in available)
            {
                var row = GetRow(options, optionTemplate, optionContent, count++, SelectWeapon);
                row.name = "Weapon_" + item.id;
                row.BindWeapon(item.id, item.displayName, Store.IsEquipped(item) ? "已装备" : "", item.thumbnail, item.id == selectedWeapon);
            }
            HideUnused(options, count);
            var selected = catalog.Weapon(selectedWeapon);
            bool equipped = Store.IsEquipped(selected);
            if (selectedName.text != selected.displayName)
            {
                selectedName.text = selected.displayName;
                LobbyReveal.Play(selectedName.transform, 20);
            }
            if (statusText.text.Length > 0) LobbyReveal.Play(statusText.transform, 0, -10);
            bool replaceable = available.Length > 1;
            equipButton.interactable = !equipped;
            equipButton.GetComponentInChildren<Text>(true).text = equipped ? "已装备" : "装备至 " + Store.Team;
            bothTeamsButton.gameObject.SetActive(replaceable && selected.teams == 3);
            displayButton.gameObject.SetActive(selected.held);
            bool displayed = Store.Current.displayWeaponId == selected.id;
            displayButton.interactable = equipped && !displayed;
            displayButton.GetComponentInChildren<Text>(true).text = displayed ? "大厅展示中" : "设为大厅展示";
            inspectButton.gameObject.SetActive(selected.held);
        }

        private static void Mark(Button button, bool selected)
        {
            BlackGoldTheme.Select(button, selected);
            button.GetComponentInChildren<Text>(true).color = selected ? BlackGoldTheme.GoldLight : BlackGoldTheme.Muted;
        }

        // Retain controls and focus while comparing options. A row's listener always uses its latest binding.
        private static LobbyLoadoutRow GetRow(List<LobbyLoadoutRow> rows, LobbyLoadoutRow template,
            RectTransform content, int index, System.Action<string> select)
        {
            if (index == rows.Count)
            {
                var row = Instantiate(template, content);
                row.button.onClick.AddListener(() => select(row.ItemId));
                rows.Add(row);
            }
            rows[index].gameObject.SetActive(true);
            return rows[index];
        }

        private static void HideUnused(List<LobbyLoadoutRow> rows, int count)
        {
            for (int i = count; i < rows.Count; i++) rows[i].gameObject.SetActive(false);
        }
    }
}
