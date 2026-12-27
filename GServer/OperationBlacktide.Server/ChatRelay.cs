using OperationBlacktide.Server.Chat;
using OperationBlacktide.Server.Network;
using OperationBlacktide.Shared.Protocol;

namespace OperationBlacktide.Server;

public sealed partial class GameServer
{
    bool CurrentSession(ClientConnection connection) => connection.IsAuthenticated &&
        _sessions.TryGetValue(connection.UserId, out var current) && ReferenceEquals(current, connection);

    async Task HandleChatAsync(ClientConnection sender, NetworkMessage envelope)
    {
        var result = new ChatSendResult();
        try
        {
            var request = MessageCodec.DecodePayload<ChatSendRequest>(envelope) ?? throw new ArgumentException("聊天请求为空");
            result.RequestId = request.RequestId;
            if (!CurrentSession(sender)) throw new ArgumentException("请先登录后聊天");
            if (request.RequestId <= sender.LastChatRequestId) throw new ArgumentException("请勿重复发送同一条消息");
            sender.LastChatRequestId = request.RequestId;
            if (DateTime.UtcNow < sender.NextChatAt) throw new ArgumentException("发送太快，请稍后重试");
            sender.NextChatAt = DateTime.UtcNow.AddMilliseconds(800);
            var connections = _sessions.Values.Where(CurrentSession).Distinct().ToArray();
            var peers = connections.Select(c => new ChatPeer(c.UserId, c.Username)).ToArray();
            var recipients = ChatRouter.Select(request, new ChatPeer(sender.UserId, sender.Username), peers, _demolition.PartyChatMembers(sender.UserId));
            var entry = new ChatEntry {
                Id = Guid.NewGuid().ToString("N"), SenderId = sender.UserId, SenderName = sender.Username,
                Channel = request.Channel, Text = request.Text.Trim(), TimeMs = DateTimeOffset.UtcNow.ToUnixTimeMilliseconds()
            };
            if (request.Channel == ChatChannel.Private) { entry.RecipientId = recipients[0].Id; entry.RecipientName = recipients[0].Name; }
            // Don't persist or log message bodies. A failed private delivery is reported, never silently accepted.
            var deliveries = recipients.Where(p => p.Id != sender.UserId).Select(async peer => {
                var target = connections.FirstOrDefault(c => c.UserId == peer.Id);
                if (target == null || !CurrentSession(target)) return false;
                try { await target.SendAsync(MessageType.ChatMessage, entry).WaitAsync(TimeSpan.FromSeconds(3)); return true; }
                catch { target.Close(); return false; }
            });
            bool[] delivered = await Task.WhenAll(deliveries);
            if (request.Channel == ChatChannel.Private && !delivered.All(ok => ok)) throw new ArgumentException("对方已断开，私聊未送达");
            result.Success = true; result.Entry = entry;
        }
        catch (Exception error) when (error is ArgumentException || error is System.Text.Json.JsonException)
        { result.Message = error is System.Text.Json.JsonException ? "聊天请求格式错误" : error.Message; }
        await sender.SendAsync(MessageType.ChatResult, result);
    }
}
