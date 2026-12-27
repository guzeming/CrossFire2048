using OperationBlacktide.Client.App;
using OperationBlacktide.Client.UI;
using UnityEngine;
using UnityEngine.UI;

namespace OperationBlacktide.Client.Features.Lobby
{
    public sealed class LobbyMenuPanel : UIPanel
    {
        [SerializeField] private Button settingsButton, loginButton, quitButton, closeButton;
        private RectTransform sheet;
        private CanvasGroup rail;
        private float entrance;

        protected override void OnOpen(object args)
        {
            if (sheet == null)
            {
                sheet = (RectTransform)settingsButton.transform.parent;
                rail = sheet.gameObject.AddComponent<CanvasGroup>();
                BlackGoldTheme.Crest(sheet, new Vector2(.5f, .5f), new Vector2(-183, 145), 54);
                var title = sheet.Find("Title").GetComponent<Text>();
                title.fontStyle = FontStyle.BoldAndItalic;
                title.fontSize = 38;
                title.rectTransform.anchoredPosition = new Vector2(56, 145);
                sheet.Find("Divider").GetComponent<Image>().color = BlackGoldTheme.Coral;
                BlackGoldTheme.Style(settingsButton, true);
                foreach (var button in new[] { settingsButton, loginButton, quitButton })
                {
                    var label = button.GetComponentInChildren<Text>();
                    label.rectTransform.anchoredPosition = new Vector2(18, 0);
                    label.fontStyle = FontStyle.Bold;
                }
            }
            entrance = 0;
            AnimateSheet();
            AddButton(settingsButton, () => UIManager.Instance.Push(UIPanelId.Settings));
            AddButton(loginButton, () => GameSceneFlow.Instance?.Logout());
            AddButton(quitButton, GameSceneFlow.QuitGame);
            AddButton(closeButton, () => UIManager.Instance.Close(this));
        }

        private void LateUpdate()
        {
            if (!IsOpen || entrance >= 1) return;
            entrance = Mathf.MoveTowards(entrance, 1, Time.unscaledDeltaTime / .2f);
            AnimateSheet();
        }

        private void AnimateSheet()
        {
            float ease = 1 - Mathf.Pow(1 - entrance, 3);
            rail.alpha = ease;
            sheet.anchoredPosition = new Vector2(264 + 60 * ease, 0);
        }
    }
}
