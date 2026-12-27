#nullable disable
using System;
using System.Collections.Generic;
using System.Text.RegularExpressions;

namespace OperationBlacktide.Client.Features.Lobby
{
    [Serializable] public sealed class AssistantFact
    {
        public string id, title, keywords, text, source;
    }

    // Plain data shared with the offline host. Never include session tokens, passwords or connection tickets.
    [Serializable] public sealed class AssistantContext
    {
        public int version = 1;
        public string page, selectedMode, loadoutTeam, agent, displayWeapon, previewWeapon, primaryWeapon;
        public string[] equippedWeapons = Array.Empty<string>();
        public string partyStatus, roomStatus;
        public AssistantFact[] facts = Array.Empty<AssistantFact>();
    }

    public static class AssistantGuideValidation
    {
        public static readonly string[] RequiredIds = { "controls.training", "grenades", "demolition.entry", "demolition.rules", "demolition.controls", "battle.mode", "loadout", "settings", "menu", "menu.training", "menu.demolition", "demolition.win" };
        public static void Validate(this AssistantGuide guide)
        {
            if (guide?.facts == null || guide.facts.Length > 64) throw new ArgumentException("知识条目最多 64 条");
            var ids = new HashSet<string>();
            int length = 0;
            foreach (var fact in guide.facts)
            {
                if (fact == null || !Regex.IsMatch(fact.id ?? "", @"^[a-z][a-z0-9._-]{0,79}$") || !ids.Add(fact.id))
                    throw new ArgumentException("知识 ID 必须唯一，由小写字母、数字、点、下划线或短横线组成");
                if (fact.id == "agents" || fact.id == "demolition.timers" || fact.id.EndsWith(".supply"))
                    throw new ArgumentException("此 ID 由游戏配置生成，不能在文字资料中覆盖：" + fact.id);
                Check(fact.title, 80, "标题"); Check(fact.keywords, 400, "关键词"); Check(fact.text, 2500, "正文"); Check(fact.source, 240, "来源");
                length += fact.id.Length + fact.title.Length + fact.keywords.Length + fact.text.Length + fact.source.Length;
            }
            if (length > 32000) throw new ArgumentException("全部知识内容合计不能超过 32000 字符");
            foreach (string id in RequiredIds) if (!ids.Contains(id)) throw new ArgumentException("不能删除内置知识条目：" + id);
        }
        private static void Check(string value, int maximum, string label)
        {
            if (string.IsNullOrWhiteSpace(value) || value.Length > maximum) throw new ArgumentException(label + "不能为空且最多 " + maximum + " 字符");
        }
    }

    [Serializable] public sealed class AssistantGuide
    {
        public AssistantFact[] facts = Array.Empty<AssistantFact>();
    }
}
