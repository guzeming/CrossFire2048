using System.Collections.Generic;
using System.Linq;
using System.Text;
using OperationBlacktide.Client.App;
using OperationBlacktide.Client.UI;
using OperationBlacktide.Shared.Protocol;
using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.UI;

namespace OperationBlacktide.Client.Features.Lobby
{
    // Small lobby overlay. All network channels go through the authenticated chat service.
    [DefaultExecutionOrder(-45)]
    public sealed class LobbyChatPanel : MonoBehaviour
    {
        private LobbyPanel lobby;
        private LobbyChatService service;
        private LobbyVoiceAssistant assistant;
        private Font font;
        private RectTransform rect, content;
        private CanvasGroup group;
        private GameObject body, targetRow;
        private InputField input, target;
        private Text transcript, hint, toggleLabel;
        private Button[] tabs;
        private Text[] tabLabels;
        private Button send, stop, settings;
        private ScrollRect scroll;
        private ChatChannel channel;
        private bool expanded, imeActive, stickToBottom;
        private int lastImeFrame = -10;
        private string notice = "";
        private float noticeUntil;
        private readonly bool[] unread = new bool[4];
        private readonly string[] drafts = new string[4];
        private readonly Dictionary<int, LobbyChatLine> aiReplies = new Dictionary<int, LobbyChatLine>();
        private static readonly string[] Names = { "世界", "组队", "私聊", "AI · niko" };

        public static void Attach(LobbyPanel panel)
        {
            if (panel.GetComponentInChildren<LobbyChatPanel>(true) != null) return;
            var obj = new GameObject("LobbyChat", typeof(RectTransform), typeof(CanvasGroup));
            obj.transform.SetParent(panel.transform, false);
            var chat = obj.AddComponent<LobbyChatPanel>();
            chat.lobby = panel;
            chat.font = panel.GetComponentInChildren<Text>(true).font;
            chat.service = LobbyChatService.Get();
            chat.assistant = panel.GetComponentInChildren<LobbyVoiceAssistant>(true);
            chat.Build();
            if (chat.service != null) { chat.service.Changed += chat.Changed; chat.service.SessionReset += chat.ResetSession; }
            if (chat.assistant != null) {
                chat.assistant.MessageSubmitted += chat.AIUser;
                chat.assistant.ReplyReceived += chat.AIReply;
                chat.assistant.ReplyFailed += chat.AIFailed;
            }
            chat.Select(ChatChannel.World); chat.Expand(false);
        }
        private void Build()
        {
            rect = (RectTransform)transform; group = GetComponent<CanvasGroup>();
            rect.anchorMin = rect.anchorMax = rect.pivot = Vector2.zero;
            rect.anchoredPosition = new Vector2(44, 25);
            var toggle = MakeButton("ToggleChat", transform, "聊天  ·  Enter", 0, 0, 310, 46);
            toggleLabel = toggle.GetComponentInChildren<Text>();
            toggle.onClick.AddListener(() =>
            {
                Expand(!expanded);
                if (expanded) FocusComposer();
            });
            toggleLabel.fontSize = 17;
            toggleLabel.fontStyle = FontStyle.Bold;
            var mark = LobbyFacet.Add(toggle.transform, "Channel", BlackGoldTheme.Mint, BlackGoldTheme.Mint, 8);
            Place(mark.rectTransform, 19, 14, 13, 18);
            body = Box("ChatBody", transform, BlackGoldTheme.Ink, 0, 54, 490, 344).gameObject;
            tabs = new Button[4];
            tabLabels = new Text[4];
            for (int i = 0; i < 4; i++) {
                int index = i;
                tabs[i] = MakeButton("Channel" + i, body.transform, Names[i], 13 + i * 117, 292, 111, 40);
                tabLabels[i] = tabs[i].GetComponentInChildren<Text>();
                tabLabels[i].fontStyle = FontStyle.Bold;
                tabs[i].onClick.AddListener(() =>
                {
                    Select((ChatChannel)index);
                    FocusComposer();
                });
            }
            targetRow = new GameObject("PrivateRecipient", typeof(RectTransform)); targetRow.transform.SetParent(body.transform, false);
            Place((RectTransform)targetRow.transform, 12, 248, 466, 28);
            Label("To", targetRow.transform, "对方账号", 13, 0, 0, 70, 28, BlackGoldTheme.Muted);
            target = MakeInput("Recipient", targetRow.transform, "输入在线玩家的完整账号名", 73, 0, 393, 28, 24);

            var view = Box("Messages", body.transform, new Color32(12, 18, 34, 210), 12, 82, 466, 193);
            view.gameObject.AddComponent<RectMask2D>(); scroll = view.gameObject.AddComponent<ScrollRect>();
            scroll.viewport = view.rectTransform; scroll.horizontal = false; scroll.movementType = ScrollRect.MovementType.Clamped; scroll.scrollSensitivity = 24;
            var text = Label("Transcript", view.transform, "", 16, 0, 0, 450, 193, BlackGoldTheme.Text);
            transcript = text; transcript.alignment = TextAnchor.UpperLeft; transcript.verticalOverflow = VerticalWrapMode.Overflow;
            content = text.rectTransform; content.anchorMin = new Vector2(0, 1); content.anchorMax = Vector2.one; content.pivot = new Vector2(.5f, 1);
            content.offsetMin = new Vector2(8, -193); content.offsetMax = new Vector2(-8, -7); scroll.content = content;
            hint = Label("Hint", body.transform, "", 13, 14, 56, 462, 23, BlackGoldTheme.Muted);
            input = MakeInput("Message", body.transform, "输入文字，Enter 发送", 12, 14, 383, 34, ChatRules.MaxLength);
            input.onEndEdit.AddListener(_ => {
                if (!Input.GetKeyDown(KeyCode.Return) && !Input.GetKeyDown(KeyCode.KeypadEnter)) return;
                if (imeActive || Time.frameCount <= lastImeFrame + 1 || !string.IsNullOrEmpty(Input.compositionString)) { input.ActivateInputField(); return; }
                Submit();
            });
            send = MakeButton("Send", body.transform, "发送", 402, 14, 76, 34);
            BlackGoldTheme.Style(send, true);
            send.onClick.AddListener(Submit);
            stop = MakeButton("StopAI", body.transform, "停止回复", 378, 247, 100, 28); stop.onClick.AddListener(() => assistant?.StopReply());
            settings = MakeButton("AISettings", body.transform, "niko 设置", 264, 247, 106, 28);
            settings.onClick.AddListener(() => UIManager.Instance?.Push(UIPanelId.Settings));
        }
        private void FocusComposer()
        {
            var field = channel == ChatChannel.Private && string.IsNullOrEmpty(target.text) ? target : input;
            field.ActivateInputField();
        }

        private void Update()
        {
            if (group == null) return;
            bool modal = lobby.ChoosingMap || GameSceneFlow.Instance?.IsLoading == true || UIManager.Instance?.GetStackCount(UILayer.Popup) > 0;
            group.interactable = group.blocksRaycasts = !modal; group.alpha = modal ? .35f : 1;
            bool enter = Input.GetKeyDown(KeyCode.Return) || Input.GetKeyDown(KeyCode.KeypadEnter);
            var selected = EventSystem.current != null ? EventSystem.current.currentSelectedGameObject : null;
            bool editing = selected != null && selected.GetComponentInParent<InputField>() != null;
            if (enter && !editing && !modal && !imeActive && string.IsNullOrEmpty(Input.compositionString))
            {
                // Consume the chat hotkey before StandaloneInputModule can also submit a previously clicked button.
                if (selected != null) EventSystem.current.SetSelectedGameObject(null);
                if (!expanded) Expand(true);
                FocusComposer();
            }
            imeActive = !string.IsNullOrEmpty(Input.compositionString);
            if (imeActive) lastImeFrame = Time.frameCount;
            if (!expanded) return;
            hint.text = Time.unscaledTime < noticeUntil ? notice : channel == ChatChannel.AI ?
                !LocalAssistantSettings.Enabled ? "本地助手未开启 · 点击 niko 设置启用" : assistant != null ? assistant.Status : "缺少 niko 助手资源" :
                service?.Connected != true ? "账号连接已断开，请重新登录" : channel == ChatChannel.World ? "当前服务器在线玩家可见 · 每条最多 300 字符" :
                channel == ChatChannel.Party ? "仅当前队伍成员可见 · 在爆破部署面板创建或加入队伍" : "仅你和指定在线玩家可见 · 不支持离线留言";
        }
        private void LateUpdate()
        {
            if (stickToBottom && expanded) { Canvas.ForceUpdateCanvases(); scroll.verticalNormalizedPosition = 0; stickToBottom = false; }
        }
        public bool HandleBack()
        {
            if (!expanded) return false;
            if (imeActive || !string.IsNullOrEmpty(Input.compositionString)) return true;
            Expand(false); return true;
        }
        private void Expand(bool value)
        {
            expanded = value;
            body.SetActive(value);
            rect.sizeDelta = value ? new Vector2(490, 398) : new Vector2(310, 46);
            if (value)
            {
                LobbyReveal.Play(body.transform, 0, -18);
                unread[(int)channel] = false;
                Render();
            }
            else if (EventSystem.current?.currentSelectedGameObject != null && EventSystem.current.currentSelectedGameObject.transform.IsChildOf(transform)) EventSystem.current.SetSelectedGameObject(null);
            RefreshTabs();
        }
        private void Select(ChatChannel value)
        {
            drafts[(int)channel] = input.text; channel = value; input.SetTextWithoutNotify(drafts[(int)channel] ?? "");
            unread[(int)value] = false; targetRow.SetActive(value == ChatChannel.Private);
            stop.gameObject.SetActive(value == ChatChannel.AI); settings.gameObject.SetActive(value == ChatChannel.AI);
            var viewport = scroll.viewport; viewport.sizeDelta = new Vector2(466, value == ChatChannel.Private || value == ChatChannel.AI ? 159 : 193);
            noticeUntil = 0; RefreshTabs(); Render(true);
        }
        private void RefreshTabs()
        {
            for (int i = 0; i < tabs.Length; i++)
            {
                bool current = i == (int)channel;
                tabLabels[i].text = Names[i] + (unread[i] ? " ·" : "");
                tabLabels[i].color = unread[i] ? BlackGoldTheme.Coral : current ? BlackGoldTheme.Mint : BlackGoldTheme.Text;
                BlackGoldTheme.Select(tabs[i], current);
            }
            toggleLabel.color = unread.Any(v => v) ? BlackGoldTheme.Coral : BlackGoldTheme.Text;
            toggleLabel.text = expanded ? "收起聊天  ·  Esc" : "聊天  ·  Enter" + (unread.Any(v => v) ? "   ● 新消息" : "");
        }
        private void Submit()
        {
            if (string.IsNullOrEmpty(input.text) || service == null) return;
            string error;
            bool accepted;
            if (channel == ChatChannel.AI) {
                error = "缺少 niko 助手资源"; accepted = assistant != null && assistant.SubmitText(input.text, out error);
            } else accepted = service.Send(channel, input.text, target.text, out error);
            if (!accepted) { notice = error; noticeUntil = Time.unscaledTime + 5; return; }
            input.SetTextWithoutNotify(""); drafts[(int)channel] = ""; input.ActivateInputField(); Render(true);
        }
        private void Changed(ChatChannel changed)
        {
            if (service == null || !service.History(changed).Any()) unread[(int)changed] = false;
            else if (changed != channel || !expanded) unread[(int)changed] = true;
            if (changed == channel) Render(); RefreshTabs();
        }
        private void Render(bool forceScroll = false)
        {
            if (transcript == null) return;
            bool atBottom = forceScroll || scroll.verticalNormalizedPosition < .05f || content.rect.height <= scroll.viewport.rect.height;
            var text = new StringBuilder();
            if (service != null) foreach (var line in service.History(channel)) {
                text.Append(line.Mine ? "你" : line.Name);
                if (channel == ChatChannel.Private) text.Append(line.Mine ? " → " + line.Recipient : " → 你");
                text.Append("：").Append(line.Text);
                if (line.Pending && channel == ChatChannel.AI && string.IsNullOrEmpty(line.Text)) text.Append("正在回复…");
                if (!string.IsNullOrEmpty(line.Status)) text.Append("  [").Append(line.Status).Append(']');
                text.AppendLine().AppendLine();
            }
            transcript.text = text.Length > 0 ? text.ToString() : channel == ChatChannel.AI ? "和 niko 聊聊，也可以询问游戏规则、武器和当前配装。\n\n文字聊天无需麦克风，默认不播放语音。" : "暂无消息，发出第一条问候吧。";
            content.SetSizeWithCurrentAnchors(RectTransform.Axis.Vertical, Mathf.Max(scroll.viewport.rect.height - 14, transcript.preferredHeight + 10));
            if (atBottom) stickToBottom = true;
        }
        private void AIUser(int turn, string text)
        {
            if (service == null) return;
            service.AddLocal(ChatChannel.AI, "你", text, true);
            aiReplies[turn] = service.AddLocal(ChatChannel.AI, "niko", "", false, true);
            foreach (int old in aiReplies.Keys.Where(key => key != turn).ToArray()) aiReplies.Remove(old);
        }
        private void AIReply(int turn, string text, bool done)
        {
            if (!aiReplies.TryGetValue(turn, out var line)) return;
            line.Text = text; line.Pending = !done; line.Status = ""; service.Refresh(ChatChannel.AI);
        }
        private void AIFailed(int turn, string reason)
        {
            if (!aiReplies.TryGetValue(turn, out var line)) return;
            line.Pending = false; line.Status = reason; service.Refresh(ChatChannel.AI);
        }
        private void ResetSession()
        {
            aiReplies.Clear(); for (int i = 0; i < 4; i++) { drafts[i] = ""; unread[i] = false; }
            input.SetTextWithoutNotify(""); target.SetTextWithoutNotify(""); noticeUntil = 0;
        }
        private void OnDestroy()
        {
            if (service != null) { service.Changed -= Changed; service.SessionReset -= ResetSession; }
            if (assistant != null) { assistant.MessageSubmitted -= AIUser; assistant.ReplyReceived -= AIReply; assistant.ReplyFailed -= AIFailed; }
        }
        private static void Place(RectTransform rect, float x, float y, float width, float height)
        { rect.anchorMin = rect.anchorMax = rect.pivot = Vector2.zero; rect.anchoredPosition = new Vector2(x, y); rect.sizeDelta = new Vector2(width, height); }
        private Image Box(string name, Transform parent, Color color, float x, float y, float width, float height)
        {
            var obj = new GameObject(name, typeof(RectTransform), typeof(Image)); obj.transform.SetParent(parent, false);
            Place((RectTransform)obj.transform,x,y,width,height); var image = obj.GetComponent<Image>(); image.color = color; return image;
        }
        private Text Label(string name, Transform parent, string value, int size, float x, float y, float width, float height, Color color)
        {
            var obj = new GameObject(name, typeof(RectTransform), typeof(Text)); obj.transform.SetParent(parent, false);
            Place((RectTransform)obj.transform,x,y,width,height); var label = obj.GetComponent<Text>(); label.font = font; label.text = value;
            label.fontSize = size; label.color = color; label.alignment = TextAnchor.MiddleLeft; label.supportRichText = false; label.raycastTarget = false; return label;
        }
        private Button MakeButton(string name, Transform parent, string value, float x, float y, float width, float height)
        {
            var image = Box(name,parent,BlackGoldTheme.Surface,x,y,width,height); var button = image.gameObject.AddComponent<Button>(); button.targetGraphic = image;
            Label("Label",image.transform,value,15,6,0,width-12,height,BlackGoldTheme.Text).alignment = TextAnchor.MiddleCenter;
            BlackGoldTheme.Style(button); return button;
        }
        private InputField MakeInput(string name, Transform parent, string placeholder, float x, float y, float width, float height, int limit)
        {
            var image = Box(name,parent,BlackGoldTheme.Ink,x,y,width,height); var field = image.gameObject.AddComponent<InputField>();
            field.targetGraphic = image; field.textComponent = Label("Text",image.transform,"",16,9,0,width-18,height,BlackGoldTheme.Text);
            field.placeholder = Label("Placeholder",image.transform,placeholder,14,9,0,width-18,height,BlackGoldTheme.Muted);
            field.characterLimit = limit; field.lineType = InputField.LineType.SingleLine; BlackGoldTheme.Style(field); return field;
        }
    }
}
