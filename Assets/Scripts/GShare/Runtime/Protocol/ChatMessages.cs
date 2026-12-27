#nullable disable
using System;

namespace OperationBlacktide.Shared.Protocol
{
    public enum ChatChannel { World = 0, Party = 1, Private = 2, AI = 3 }
    [Serializable] public sealed class ChatSendRequest
    {
        public int RequestId;
        public ChatChannel Channel;
        public string Text = "", Recipient = "";
    }
    [Serializable] public sealed class ChatEntry
    {
        public string Id = "", SenderId = "", SenderName = "", RecipientId = "", RecipientName = "", Text = "";
        public ChatChannel Channel;
        public long TimeMs;
    }
    [Serializable] public sealed class ChatSendResult
    {
        public int RequestId;
        public bool Success;
        public string Message = "";
        public ChatEntry Entry;
    }
    public static class ChatRules
    {
        public const int MaxLength = 300;
        public static string ValidateText(string text)
        {
            if (string.IsNullOrWhiteSpace(text)) return "请输入聊天内容";
            if (text.Length > MaxLength) return "每条消息最多 300 字符";
            foreach (char c in text) if (char.IsControl(c)) return "聊天内容不能包含换行或控制字符";
            return "";
        }
    }
}
