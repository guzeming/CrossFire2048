using OperationBlacktide.Shared.Protocol;

namespace OperationBlacktide.Server.Chat;

public sealed record ChatPeer(string Id, string Name);
public static class ChatRouter
{
    // Recipient sets are computed from server-owned sessions and party membership only.
    public static ChatPeer[] Select(ChatSendRequest request, ChatPeer sender, ChatPeer[] online, string[] party)
    {
        string error = ChatRules.ValidateText(request.Text);
        if (error.Length > 0) throw new ArgumentException(error);
        switch (request.Channel)
        {
            case ChatChannel.World: return online;
            case ChatChannel.Party:
                if (!party.Contains(sender.Id)) throw new ArgumentException("你还没有加入队伍，请先在爆破部署面板创建或加入队伍");
                return online.Where(peer => party.Contains(peer.Id)).ToArray();
            case ChatChannel.Private:
                string name = (request.Recipient ?? "").Trim();
                if (!AccountRules.IsUsernameValid(name)) throw new ArgumentException("请输入对方的完整登录账号名");
                var target = online.FirstOrDefault(peer => string.Equals(peer.Name, name, StringComparison.OrdinalIgnoreCase));
                if (target == null) throw new ArgumentException("对方不在线，或账号名不正确");
                if (target.Id == sender.Id) throw new ArgumentException("不能给自己发送私聊");
                return new[] { target };
            default: throw new ArgumentException("无效聊天频道；AI 对话只在本机进行");
        }
    }
}
