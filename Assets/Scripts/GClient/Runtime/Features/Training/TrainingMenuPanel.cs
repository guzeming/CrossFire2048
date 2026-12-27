using OperationBlacktide.Client.Gameplay.Combat;
using OperationBlacktide.Client.Gameplay.UI;
using System.Collections.Generic;
using OperationBlacktide.Client.UI;
using UnityEngine;
using UnityEngine.UI;

namespace OperationBlacktide.Client.Features.Training
{
    public sealed class TrainingMenuPanel : UIPanel
    {
        [SerializeField] private GameObject home, weaponPicker;
        [SerializeField] private Button continueButton, weaponsButton, returnButton, backButton;
        [SerializeField] private Button[] categoryButtons;
        [SerializeField] private RectTransform content;
        [SerializeField] private ScrollRect scroll;
        [SerializeField] private Button optionTemplate;
        private readonly List<Button> options = new List<Button>();
        private TrainingSceneController scene;
        private int category = 1;
        private RectTransform entering;
        private CanvasGroup transition;
        private float openedAt;

        protected override void OnOpen(object args)
        {
            if (args is TrainingSceneController owner) scene = owner;
            if (scene == null) return;
            if (weaponsButton.GetComponentInChildren<HudGlyph>(true) == null)
            {
                HudGlyph.Place(weaponsButton.transform, HudGlyph.Shape.Advance, 372, 18, 22, BlackGoldTheme.Coral);
                HudGlyph.Place(continueButton.transform, HudGlyph.Shape.Advance, 372, 18, 22, BlackGoldTheme.Mint);
                backButton.GetComponentInChildren<Text>(true).text = "Esc   返回训练菜单";
            }
            SetPage(false);
            AddButton(continueButton, () => UIManager.Instance.Close(this));
            AddButton(weaponsButton, () => ShowWeapons(scene.Weapons.CurrentSlot));
            AddButton(returnButton, scene.RequestReturnToLobby);
            AddButton(backButton, BackToHome);
            for (int i = 0; i < categoryButtons.Length; i++)
            {
                int slot = i + 1;
                AddButton(categoryButtons[i], () => ShowWeapons(slot));
            }
        }

        public override bool HandleBackInput()
        {
            if (!weaponPicker.activeSelf) return false;
            BackToHome();
            return true;
        }

        private void BackToHome()
        {
            ClearOptions();
            SetPage(false);
        }

        private void Update()
        {
            if (!IsOpen || scene == null) return;
            if (entering != null)
            {
                float progress = Mathf.Clamp01((Time.unscaledTime - openedAt) / .15f);
                transition.alpha = Mathf.Clamp01(progress * 1.5f);
                entering.anchoredPosition = Vector2.left * (20 * (1 - progress) * (1 - progress));
                if (progress >= 1) entering = null;
            }
            if (!weaponPicker.activeSelf || !UIManager.Instance.TryGetTopPanelId(UILayer.Popup, out var top) || top != PanelId) return;
            for (int i = 0; i < categoryButtons.Length; i++)
                if (category != i + 1 && Input.GetKeyDown((KeyCode)((int)KeyCode.Alpha1 + i)))
                    ShowWeapons(i + 1);
        }

        public void ShowWeapons(int slot)
        {
            if (scene == null || slot < 1 || slot > 4) return;
            if (weaponPicker.activeSelf && category == slot && options.Count > 0) return;
            category = slot;
            if (!weaponPicker.activeSelf) SetPage(true);
            ClearOptions();
            for (int i = 0; i < categoryButtons.Length; i++)
            {
                bool active = i + 1 == slot;
                BlackGoldTheme.Select(categoryButtons[i], active);
                categoryButtons[i].GetComponentInChildren<Text>().color = active ? BlackGoldTheme.Text : BlackGoldTheme.Muted;
            }
            var gun = scene.Player.GetComponent<WeaponController>();
            var catalog = Resources.Load<WeaponCatalog>("Gameplay/Weapons");
            foreach (var item in scene.Weapons.Options(slot))
            {
                var button = Instantiate(optionTemplate, content);
                button.name = item.id;
                button.gameObject.SetActive(true);
                var nameLabel = button.transform.Find("Name").GetComponent<Text>();
                nameLabel.text = item.displayName;
                nameLabel.rectTransform.sizeDelta = new Vector2(206, 28);
                nameLabel.rectTransform.anchoredPosition = new Vector2(-19, 35);
                nameLabel.resizeTextForBestFit = true;
                nameLabel.resizeTextMinSize = 13; nameLabel.resizeTextMaxSize = 20;
                var icon = button.transform.Find("Icon").GetComponent<Image>();
                var profile = catalog != null ? catalog.Find(item.id) : null;
                icon.sprite = profile != null && profile.hudIcon != null ? profile.hudIcon : item.thumbnail;
                icon.color = profile != null && profile.hudIcon != null ? Color.white : new Color(1, 1, 1, .95f);
                icon.enabled = icon.sprite != null;
                HudGlyph.Place(button.transform, HudGlyph.Shape.Check, 233, 12, 20, BlackGoldTheme.Mint);
                string id = item.id;
                button.onClick.AddListener(() =>
                {
                    if (scene.EquipFromMenu(id)) RefreshEquipped(id);
                    else UIManager.Instance.ShowToast("当前无法切换武器");
                });
                options.Add(button);
            }
            RefreshEquipped(gun.WeaponId);
            LayoutRebuilder.ForceRebuildLayoutImmediate(content);
            scroll.StopMovement();
            scroll.verticalNormalizedPosition = 1;
        }

        // Preserve scroll position, hover and focus when equipping in place.
        private void RefreshEquipped(string equipped)
        {
            foreach (var button in options)
            {
                bool current = button.name == equipped;
                BlackGoldTheme.Select(button, current);
                var state = button.transform.Find("State").GetComponent<Text>();
                state.text = current ? "已装备" : "装备";
                state.color = current ? BlackGoldTheme.Mint : BlackGoldTheme.Muted;
                button.GetComponentInChildren<HudGlyph>(true).enabled = current;
            }
        }

        private void SetPage(bool selectingWeapon)
        {
            home.SetActive(!selectingWeapon); weaponPicker.SetActive(selectingWeapon);
            entering = (RectTransform)(selectingWeapon ? weaponPicker.transform : home.transform);
            transition = entering.GetComponent<CanvasGroup>() ?? entering.gameObject.AddComponent<CanvasGroup>();
            transition.alpha = 0;
            openedAt = Time.unscaledTime;
            var sheet = (RectTransform)home.transform.parent;
            BlackGoldTheme.Crest(sheet, Vector2.one, new Vector2(-74, -63), 40);
            sheet.anchorMin = sheet.anchorMax = new Vector2(selectingWeapon ? .5f : 0, .5f);
            sheet.anchoredPosition = selectingWeapon ? Vector2.zero : new Vector2(324, 0);
            sheet.sizeDelta = selectingWeapon ? new Vector2(680, 760) : new Vector2(520, 408);
            sheet.GetComponent<UIGlassEffect>().SetKind(selectingWeapon ? UIGlassEffect.Kind.Panel : UIGlassEffect.Kind.Rail);
            var title = sheet.Find("Title").GetComponent<Text>();
            title.text = selectingWeapon ? "切换武器" : "训练菜单";
            title.rectTransform.sizeDelta = new Vector2(selectingWeapon ? 580 : 416, 54);
            var accent = (RectTransform)sheet.Find("Accent");
            accent.sizeDelta = new Vector2(selectingWeapon ? 580 : 416, 2);
            BlackGoldTheme.Select(continueButton, !selectingWeapon);
        }

        private void ClearOptions()
        {
            foreach (var button in options)
            {
                button.onClick.RemoveAllListeners();
                button.gameObject.SetActive(false);
                Destroy(button.gameObject);
            }
            options.Clear();
        }

        protected override void OnClose() { ClearOptions(); entering = null; scene = null; }
    }
}
