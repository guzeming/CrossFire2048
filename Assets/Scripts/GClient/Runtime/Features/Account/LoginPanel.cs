using OperationBlacktide.Client.App;
using OperationBlacktide.Client.Common;
using OperationBlacktide.Client.UI;
using OperationBlacktide.Shared.Protocol;
using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.UI;

namespace OperationBlacktide.Client.Features.Account
{
    /// <summary>
    /// 登录/注册面板。场景跳转由 GameSceneFlow 在收到登录成功后处理。
    /// </summary>
    public sealed class LoginPanel : UIPanel
    {
        [SerializeField] private AuthClient authClient;
        [SerializeField] private InputField usernameInput;
        [SerializeField] private InputField passwordInput;
        [SerializeField] private Button loginButton;
        [SerializeField] private Button registerButton;
        [SerializeField] private Text statusText;
        private RectTransform card;
        private RawImage backdrop;
        private Text usernameCaption, passwordCaption;
        private Selectable[] focusOrder;
        private CanvasGroup form;
        private float entrance;
        private bool showErrors;

        protected override void OnOpen(object args)
        {
            if (card == null) ComposeEntry();
            entrance = 0;
            LayoutEntry();
            AnimateEntry();

            if (authClient == null)
            {
                authClient = GameSceneFlow.Instance != null
                    ? GameSceneFlow.Instance.Auth : FindObjectOfType<AuthClient>();
            }

            string username = string.Empty, password = string.Empty;
            if (args is LoginOpenArgs loginArgs)
            {
                username = loginArgs.DefaultUsername ?? string.Empty;
                password = loginArgs.DefaultPassword ?? string.Empty;
            }
            else if (authClient != null)
                authClient.TryGetRememberedLogin(out username, out password);

            usernameInput.SetTextWithoutNotify(username);
            passwordInput.SetTextWithoutNotify(password);
            usernameInput.onValueChanged.AddListener(OnInputChanged);
            passwordInput.onValueChanged.AddListener(OnInputChanged);
            usernameInput.onSubmit.AddListener(AdvanceToPassword);
            passwordInput.onSubmit.AddListener(SubmitCredentials);
            showErrors = false;
            RefreshCaptions();
            SetStatus(string.Empty);

            if (loginButton != null)
            {
                AddButton(loginButton, OnLoginClicked);
            }

            if (registerButton != null)
            {
                AddButton(registerButton, OnRegisterClicked);
            }

            AddGameEvent<string>(GameEventId.AccountStatusChanged, OnAccountStatusChanged);
            AddGameEvent<LoginResponse>(GameEventId.LoginCompleted, OnLoginCompleted);
            AddGameEvent<RegisterResponse>(GameEventId.RegisterCompleted, OnRegisterCompleted);
        }

        protected override void OnClose()
        {
            usernameInput.onValueChanged.RemoveListener(OnInputChanged);
            passwordInput.onValueChanged.RemoveListener(OnInputChanged);
            usernameInput.onSubmit.RemoveListener(AdvanceToPassword);
            passwordInput.onSubmit.RemoveListener(SubmitCredentials);
            // Cached panels need not retain the plaintext password while the player is in the lobby.
            passwordInput.SetTextWithoutNotify(string.Empty);
        }

        private void ComposeEntry()
        {
            card = (RectTransform)usernameInput.transform.parent;
            card.sizeDelta = new Vector2(520, 650);
            form = card.gameObject.AddComponent<CanvasGroup>();
            card.Find("GlassPlate")?.gameObject.SetActive(false);
            transform.Find("Brand")?.gameObject.SetActive(false);
            registerButton.transform.Find("Outline")?.gameObject.SetActive(false);
            backdrop = GetComponentInChildren<RawImage>(true);
            if (backdrop != null)
            {
                backdrop.texture = UILoadingShade.TeamArt(backdrop.texture);
                backdrop.color = Color.white;
            }

            var veil = new GameObject("EntryShade", typeof(RectTransform), typeof(UILoadingShade))
                .GetComponent<UILoadingShade>();
            veil.gameObject.layer = gameObject.layer;
            veil.Login = true;
            veil.raycastTarget = false;
            veil.transform.SetParent(transform, false);
            veil.rectTransform.anchorMin = Vector2.zero;
            veil.rectTransform.anchorMax = Vector2.one;
            veil.rectTransform.offsetMin = veil.rectTransform.offsetMax = Vector2.zero;
            card.SetAsLastSibling();

            BlackGoldTheme.Crest(card, new Vector2(.5f, .5f), new Vector2(-201, 222), 116);
            var heading = card.Find("Heading").GetComponent<Text>();
            heading.text = "黑潮行动";
            heading.fontStyle = FontStyle.BoldAndItalic;
            heading.fontSize = 90;
            heading.color = BlackGoldTheme.Text;
            heading.alignment = TextAnchor.MiddleLeft;
            heading.horizontalOverflow = HorizontalWrapMode.Overflow;
            heading.verticalOverflow = VerticalWrapMode.Overflow;
            Place(heading, 76, 245, 392, 132);
            var shadow = heading.gameObject.AddComponent<Shadow>();
            shadow.effectColor = BlackGoldTheme.Coral;
            shadow.effectDistance = new Vector2(2, -3);

            var subtitle = new GameObject("Operation", typeof(RectTransform), typeof(Text)).GetComponent<Text>();
            subtitle.gameObject.layer = gameObject.layer;
            subtitle.transform.SetParent(card, false);
            subtitle.font = heading.font;
            subtitle.text = "O P E R A T I O N   B L A C K T I D E";
            subtitle.fontSize = 23;
            subtitle.fontStyle = FontStyle.BoldAndItalic;
            subtitle.alignment = TextAnchor.MiddleLeft;
            subtitle.color = BlackGoldTheme.Coral;
            subtitle.raycastTarget = false;
            Place(subtitle, 76, 172, 392, 40);
            var rule = card.Find("HeaderRule").GetComponent<Image>();
            var accent = card.Find("HeaderAccent").GetComponent<Image>();
            Place(rule, 0, 115, 520, 1);
            rule.color = new Color32(173, 189, 210, 85);
            Place(accent, -221, 115, 78, 5);
            accent.color = BlackGoldTheme.Coral;

            usernameCaption = StyleInput(usernameInput, 42,
                $"{AccountRules.UsernameMinLength}-{AccountRules.UsernameMaxLength} 位字母、数字或下划线");
            passwordCaption = StyleInput(passwordInput, -54,
                $"{AccountRules.PasswordMinLength}-{AccountRules.PasswordMaxLength} 位密码");
            Place(loginButton, -92, -178, 336, 82);
            Place(registerButton, 176, -178, 168, 82);
            BlackGoldTheme.Style(loginButton, true);
            BlackGoldTheme.Style(registerButton, false);
            var action = loginButton.GetComponentInChildren<Text>();
            action.fontStyle = FontStyle.Bold;
            action.fontSize = 29;
            Place(action, -8, 0, 260, 72);
            var secondary = registerButton.GetComponentInChildren<Text>();
            secondary.fontSize = 23;
            Place(secondary, 0, 0, 148, 72);
            Place(loginButton.transform.Find("ChevronTop"), 127, 4, 16, 4);
            Place(loginButton.transform.Find("ChevronBottom"), 127, -4, 16, 4);
            Place(statusText, 0, -282, 520, 90);
            statusText.alignment = TextAnchor.UpperLeft;
            statusText.supportRichText = false;
            focusOrder = new Selectable[] { usernameInput, passwordInput, loginButton, registerButton };
        }

        private static Text StyleInput(InputField input, float y, string hint)
        {
            Place(input, 0, y, 520, 76);
            BlackGoldTheme.Style(input, false);
            input.caretWidth = 2;
            var caption = input.transform.Find("Caption").GetComponent<Text>();
            Place(caption, -198, 0, 70, 54);
            caption.fontStyle = FontStyle.Bold;
            var divider = input.transform.Find("Divider").GetComponent<Image>();
            divider.color = new Color32(173, 189, 210, 102);
            Place(divider, -148, 0, 1, 28);
            Place(input.placeholder, 54, 0, 362, 58);
            ((Text)input.placeholder).text = hint;
            Place(input.textComponent, 54, 0, 362, 58);
            return caption;
        }

        private static void Place(Component item, float x, float y, float w, float h)
        {
            var rect = (RectTransform)item.transform;
            rect.sizeDelta = new Vector2(w, h);
            rect.anchoredPosition = new Vector2(x, y);
        }

        private void OnRectTransformDimensionsChange()
        {
            if (card != null && IsOpen) LayoutEntry();
        }

        private void LayoutEntry()
        {
            Rect rect = ((RectTransform)transform).rect;
            bool compact = rect.width < rect.height * 1.2f;
            card.anchorMin = card.anchorMax = compact ? new Vector2(.5f, .26f) : new Vector2(.19f, .49f);
            float scale = Mathf.Min(rect.width * (compact ? .86f : .295f) / card.sizeDelta.x,
                rect.height * (compact ? .47f : .8f) / card.sizeDelta.y);
            card.localScale = Vector3.one * Mathf.Min(1.12f, scale);
            if (backdrop == null) return;
            backdrop.rectTransform.anchorMin = new Vector2(0, compact ? .47f : 0);
            UILoadingShade.Cover(backdrop, true, !compact);
        }

        private void AnimateEntry()
        {
            float ease = 1 - Mathf.Pow(1 - entrance, 3);
            form.alpha = ease;
            card.anchoredPosition = new Vector2((ease - 1) * 46, 0);
        }

        private bool AcceptsKeys => GameSceneFlow.Instance?.IsLoading != true &&
            UIManager.Instance?.GetStackCount(UILayer.Popup) == 0;

        private void LateUpdate()
        {
            if (!IsOpen) return;
            if (entrance < 1)
            {
                entrance = Mathf.MoveTowards(entrance, 1, Time.unscaledDeltaTime / .32f);
                AnimateEntry();
            }
            if (!Input.GetKeyDown(KeyCode.Tab) || !AcceptsKeys || EventSystem.current == null) return;
            GameObject current = EventSystem.current.currentSelectedGameObject;
            int step = Input.GetKey(KeyCode.LeftShift) || Input.GetKey(KeyCode.RightShift) ? -1 : 1;
            int index = step == 1 ? -1 : 0;
            for (int i = 0; i < focusOrder.Length; ++i)
                if (focusOrder[i].gameObject == current) index = i;
            Focus(focusOrder[(index + step + focusOrder.Length) % focusOrder.Length]);
        }

        private static void Focus(Selectable next)
        {
            next.Select();
            if (next is InputField field) field.ActivateInputField();
        }

        private void AdvanceToPassword(string value)
        {
            if (AcceptsKeys) Focus(passwordInput);
        }

        private void SubmitCredentials(string value)
        {
            // Button path keeps pointer, keyboard and on-screen keyboard feedback identical.
            if (AcceptsKeys && loginButton.IsInteractable()) loginButton.onClick.Invoke();
        }

        private void OnInputChanged(string value)
        {
            RefreshCaptions();
            SetStatus(string.Empty);
        }

        private void RefreshCaptions()
        {
            Color invalid = showErrors ? BlackGoldTheme.Coral : BlackGoldTheme.Muted;
            usernameCaption.color = AccountRules.IsUsernameValid(usernameInput.text) ? BlackGoldTheme.Mint : invalid;
            passwordCaption.color = AccountRules.IsPasswordValid(passwordInput.text) ? BlackGoldTheme.Mint : invalid;
        }

        private void HighlightInvalidFields()
        {
            showErrors = true;
            RefreshCaptions();
            if (!AccountRules.IsUsernameValid(usernameInput.text)) Focus(usernameInput);
            else if (!AccountRules.IsPasswordValid(passwordInput.text)) Focus(passwordInput);
        }

        private void OnLoginClicked()
        {
            if (authClient == null)
            {
                UIManager.Instance?.ShowToast("AuthClient 未绑定");
                return;
            }

            HighlightInvalidFields();
            string username = usernameInput != null ? usernameInput.text : string.Empty;
            string password = passwordInput != null ? passwordInput.text : string.Empty;
            AddAsync(() => authClient.LoginAsync(username, password));
        }

        private void OnRegisterClicked()
        {
            if (authClient == null)
            {
                UIManager.Instance?.ShowToast("AuthClient 未绑定");
                return;
            }

            HighlightInvalidFields();
            string username = usernameInput != null ? usernameInput.text : string.Empty;
            string password = passwordInput != null ? passwordInput.text : string.Empty;
            AddAsync(() => authClient.RegisterAsync(username, password));
        }

        private void OnAccountStatusChanged(string message)
        {
            SetStatus(message);
        }

        private void OnLoginCompleted(LoginResponse response)
        {
            if (response == null)
            {
                return;
            }

            if (response.Code == AuthResultCode.Ok)
            {
                UIManager.Instance?.ShowToast("登录成功");
                return;
            }

            UIManager.Instance?.ShowToast(response.Message);
        }

        private void OnRegisterCompleted(RegisterResponse response)
        {
            if (response == null)
            {
                return;
            }

            if (response.Code == AuthResultCode.Ok)
            {
                UIManager.Instance?.ShowToast("注册成功，请登录");
                return;
            }

            UIManager.Instance?.ShowToast(response.Message);
        }

        private void SetStatus(string message)
        {
            if (statusText != null)
            {
                statusText.text = message ?? string.Empty;
            }
        }
    }
}
