using System;
using System.Collections.Generic;
using System.Linq;
using OperationBlacktide.Client.App;
using OperationBlacktide.Client.Features.Account;
using OperationBlacktide.Client.Network;
using OperationBlacktide.Shared.Protocol;
using UnityEngine;

namespace OperationBlacktide.Client.Features.Lobby
{
    public sealed class LobbyChatLine
    {
        public string Name, Text, Status = "", Recipient = "", MessageId = "";
        public ChatChannel Channel;
        public int RequestId;
        public float SentAt;
        public bool Pending, Mine;
    }
    // Lives with the authenticated connection. Closing the panel does not lose incoming chat.
    public sealed class LobbyChatService : MonoBehaviour
    {
        private TcpGameClient client;
        private AuthClient auth;
        private int nextRequest;
        private readonly List<LobbyChatLine> lines = new List<LobbyChatLine>();
        public event Action<ChatChannel> Changed;
        public event Action SessionReset;
        public bool Connected => client != null && client.IsConnected && auth.Session.IsLoggedIn;
        public static LobbyChatService Get()
        {
            var flow = GameSceneFlow.Instance;
            return flow == null ? null : flow.GetComponent<LobbyChatService>() ?? flow.gameObject.AddComponent<LobbyChatService>();
        }
        private void Awake()
        {
            client = GetComponent<TcpGameClient>(); auth = GetComponent<AuthClient>();
            client.MessageReceived += Receive; client.Disconnected += Disconnected;
            auth.LoginCompleted += Login;
        }
        private void Login(LoginResponse response) { if (response.Code == AuthResultCode.Ok) Clear(); }
        private void Clear()
        {
            lines.Clear(); nextRequest = 0;
            SessionReset?.Invoke();
            foreach (ChatChannel channel in Enum.GetValues(typeof(ChatChannel))) Changed?.Invoke(channel);
        }
        private void Disconnected(string reason) { Clear(); }
        public IEnumerable<LobbyChatLine> History(ChatChannel channel) => lines.Where(line => line.Channel == channel);
        public LobbyChatLine AddLocal(ChatChannel channel, string name, string text, bool mine, bool pending = false)
        {
            var line = new LobbyChatLine { Channel = channel, Name = name, Text = text, Mine = mine, Pending = pending, SentAt = Time.unscaledTime };
            lines.Add(line);
            var oldest = lines.FirstOrDefault(l => l.Channel == channel && !l.Pending);
            if (lines.Count(l => l.Channel == channel) > 100 && oldest != null) lines.Remove(oldest);
            Changed?.Invoke(channel); return line;
        }
        public void Refresh(ChatChannel channel) => Changed?.Invoke(channel);
        public bool Send(ChatChannel channel, string text, string recipient, out string error)
        {
            error = ChatRules.ValidateText(text);
            if (error.Length > 0) return false;
            if (channel == ChatChannel.AI) { error = "AI 对话使用本机助手"; return false; }
            if (!Connected) { error = "账号连接已断开，请重新登录"; return false; }
            if (lines.Any(l => l.Pending && l.Channel != ChatChannel.AI)) { error = "上一条消息仍在发送，请稍候"; return false; }
            if (channel == ChatChannel.Private && !AccountRules.IsUsernameValid((recipient ?? "").Trim())) { error = "请填写对方的完整登录账号名"; return false; }
            var line = AddLocal(channel, auth.Session.Username, text.Trim(), true, true);
            line.RequestId = ++nextRequest; line.Recipient = (recipient ?? "").Trim(); line.Status = "发送中";
            Changed?.Invoke(channel);
            SendAsync(line); return true;
        }
        private async void SendAsync(LobbyChatLine line)
        {
            try { await client.SendAsync(MessageType.ChatSend, new ChatSendRequest { RequestId = line.RequestId, Channel = line.Channel, Text = line.Text, Recipient = line.Recipient }); }
            catch { line.Pending = false; line.Status = "发送失败，请重试"; Changed?.Invoke(line.Channel); }
        }
        private void Receive(NetworkMessage envelope)
        {
            if (!Connected) return;
            if (envelope.Type == MessageType.ChatResult)
            {
                var response = NetworkMessageCodec.DecodePayload<ChatSendResult>(envelope);
                if (response == null) return;
                var line = lines.FirstOrDefault(l => l.RequestId == response.RequestId && l.Channel != ChatChannel.AI);
                if (line == null) return;
                line.Pending = false; line.Status = response.Success ? "" : response.Message;
                if (response.Success && response.Entry != null) {
                    line.MessageId = response.Entry.Id; line.Name = response.Entry.SenderName;
                    line.Text = response.Entry.Text; line.Recipient = response.Entry.RecipientName;
                }
                Changed?.Invoke(line.Channel);
            }
            else if (envelope.Type == MessageType.ChatMessage)
            {
                var entry = NetworkMessageCodec.DecodePayload<ChatEntry>(envelope);
                if (entry == null || entry.Channel < ChatChannel.World || entry.Channel > ChatChannel.Private || string.IsNullOrEmpty(entry.Id) || lines.Any(l => l.MessageId == entry.Id)) return;
                if (entry.Channel == ChatChannel.Private && entry.RecipientId != auth.Session.UserId) return;
                var line = AddLocal(entry.Channel, entry.SenderName, entry.Text, false);
                line.MessageId = entry.Id; line.Recipient = entry.RecipientName; Changed?.Invoke(entry.Channel);
            }
        }
        private void Update()
        {
            foreach (var line in lines.Where(l => l.Pending && l.Channel != ChatChannel.AI && Time.unscaledTime - l.SentAt > 8).ToArray())
            { line.Pending = false; line.Status = "等待回执超时，送达状态未知；请检查服务器版本或连接"; Changed?.Invoke(line.Channel); }
        }
        private void OnDestroy()
        {
            if (client != null) { client.MessageReceived -= Receive; client.Disconnected -= Disconnected; }
            if (auth != null) auth.LoginCompleted -= Login;
        }
    }
}
