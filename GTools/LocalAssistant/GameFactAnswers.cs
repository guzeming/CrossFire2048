#nullable enable
using System.Text.RegularExpressions;
using OperationBlacktide.Client.Features.Lobby;

namespace Blacktide.LocalAssistant;

/// <summary>Exact state/numeric questions use game facts; the language model handles conversation.</summary>
internal static class GameFactAnswers
{
    private const string Missing = "目前没有这项游戏资料，无法确认，请以游戏内实际显示为准。";
    public static bool TryAnswer(string question, AssistantContext? context, out string answer)
    {
        answer = "";
        if (context == null) return false;
        bool Has(string pattern) => Regex.IsMatch(question, pattern, RegexOptions.IgnoreCase);
        var state = new List<string>();
        bool current = Has("我|当前|现在|这把|本页|目前|刚才|这里");
        if (current)
        {
            if (Has("角色|人物|干员")) state.Add("当前已选角色是" + context.agent);
            if (Has("主武器") && !Has("伤害|弹匣|换弹|射速|射程|参数")) state.Add("已装备的主武器是" + context.primaryWeapon);
            if (Has("预览") && !Has("伤害|弹匣|换弹|射速|射程|参数"))
                state.Add("装备页当前预览的是" + context.previewWeapon + (context.equippedWeapons.Contains(context.previewWeapon) ? "，已在保存的配装中" : "，尚未装备"));
            if (Has("展示") && !Has("伤害|弹匣|换弹|射速|射程|参数")) state.Add("已保存的大厅展示武器是" + context.displayWeapon);
            if (Has("手里|手上|拿着|拿的") && state.Count == 0 && !Has("伤害|弹匣|换弹|参数"))
                state.Add(context.page == "装备" ? "当前画面预览的是" + context.previewWeapon + "，已保存的大厅展示武器是" + context.displayWeapon : "大厅展示武器是" + context.displayWeapon);
            if (Has("页面|界面|哪页")) state.Add("当前在" + context.page + "页面");
            if (Has("模式|玩法") && Has("选|什么|哪个")) state.Add("大厅所选模式是" + context.selectedMode);
            if (Has("配装阵营|大厅阵营|选择.*阵营")) state.Add("大厅配装阵营是" + context.loadoutTeam);
            if (Has("队伍|队长|队友|队里|组队|匹配|排队")) state.Add(context.partyStatus);
            if (Has("房间|分队|分在|准备了|准备好|准备状态")) state.Add(context.roomStatus);
            if (Has("阵营|CT还是T|T还是CT") && !Has("大厅|配装") && !state.Contains(context.roomStatus))
                state.Add("大厅配装阵营是" + context.loadoutTeam + "；" + context.roomStatus);
            if (Has("(装备|配装|带了).*(哪些|什么|列表)|我.*装备了") && !Has("预览|主武器|角色|展示|伤害|参数"))
                state.Add("大厅已保存的配装槽位包括：" + string.Join("、", context.equippedWeapons) + "；这不代表对局中已购买或携带全部物品");
            if (state.Count > 0) { answer = string.Join("。", state) + "。"; return true; }
            if (Has("KD|战绩|击杀|胜率|段位|血量|敌人|背包|余额")) { answer = "目前没有读取这项玩家或对局状态，无法确认。"; return true; }
        }

        string query = question;
        if (current && Has("这把|主武器|手里|手上|拿着|当前武器|展示|预览"))
            query += Has("主武器") ? context.primaryWeapon : Has("预览") || context.page == "装备" ? context.previewWeapon : context.displayWeapon;
        var selected = GameContextPrompt.Rank(query, context);
        if (Has("价格|多少钱|售价|购买.*钱") && !Has("开局|起始|上限")) { answer = Missing; return true; }
        var weapons = selected.Where(x => x.fact.id.Contains(":")).ToArray();
        if (weapons.Length > 0)
        {
            answer = string.Join("；", weapons.Take(2).Select(x => SelectWeaponParts(x.fact, question))) + "。";
            return true;
        }
        string Fact(string id) => context.facts.FirstOrDefault(f => f.id == id)?.text ?? Missing;
        if (Has("训练场") && Has("(怎么|如何).*(进|去)|进入|入口|哪里|在哪|打开"))
        { answer = Fact("menu.training"); return true; }
        if (Has("爆破") && Has("怎么进|如何进|进入|哪里进"))
        { answer = Fact("menu.demolition"); return true; }
        if (Has("爆破") && Has("怎么玩|玩法|规则|怎么赢|胜利|获胜|胜负|平局|换边"))
        { answer = Fact("demolition.win"); return true; }
        if (Has("C4|炸弹|拆弹|拆除|安装|爆炸|起始金钱|开局.*钱|多少钱开局|金钱上限|回合.*时间|购买.*时间|准备.*多久"))
        {
            string[] timers = Fact("demolition.timers").TrimEnd('。').Split('；');
            var parts = timers.Where(p =>
                Has("拆弹|拆除") && (p.Contains("无拆弹器") || p.Contains("有拆弹器")) ||
                Has("爆炸|引爆|装好") && p.StartsWith("安装后") ||
                Has("安装|下包|埋包") && !Has("安装后|装好") && p.StartsWith("C4安装") ||
                Has("起始金钱|多少钱开局|开局.*钱") && p.Contains("起始金钱") ||
                Has("金钱上限") && p.Contains("金钱上限") ||
                Has("回合") && p.StartsWith("回合") ||
                Has("购买|准备") && p.StartsWith("购买准备")).ToArray();
            if (parts.Length > 0) { answer = "爆破模式：" + string.Join("；", parts) + "。"; return true; }
        }
        if (Has("按.*键|按键|切换.*视角|(怎么|如何).*(移动|疾跑|跳跃|开火|攻击|换弹|切枪|切换武器|第一人称|俯视|视角)"))
        {
            if (Has("爆破|购买|拆弹|观战|战绩")) answer = Fact("demolition.controls");
            else
            {
                string controls = Fact("controls.training");
                string prefix = Has("旋转|缩放") ? "中键" : Has("视角|第一人称|俯视") ? "P：" : Has("换弹|开火|攻击") ? "鼠标" :
                    Has("移动|疾跑|跳跃|跑步") ? "WASD" : Has("切枪|切换武器") ? "1 /" : Has("菜单|返回大厅") ? "Esc" : "";
                string line = prefix.Length > 0 ? controls.Replace("训练场操作：", "").Split('；').FirstOrDefault(p => p.StartsWith(prefix)) ?? "" : "";
                answer = line.Length > 0 ? "训练场操作：" + line + "。" : controls;
            }
            return true;
        }
        if (Has("伤害|弹匣|射速|射程|换弹.*秒|价格|多少钱|售价|购买.*钱|武器参数"))
        { answer = Missing; return true; }
        if (selected.Length > 0 && selected[0].score >= 9)
        { answer = selected[0].fact.text; return true; }
        if (Has("游戏|玩法|爆破|训练场|装备|武器|枪|房间|匹配|角色|商城|排位|赛季"))
        { answer = Missing; return true; }
        return false;
    }

    private static string SelectWeaponParts(AssistantFact fact, string question)
    {
        string[] parts = fact.text.Split('：', 2).Last().Split('，');
        var chosen = parts.Where(p =>
            Regex.IsMatch(question, "伤害|威力") && p.StartsWith("基础伤害") ||
            Regex.IsMatch(question, "弹匣|容量|几发|多少发") && p.StartsWith("弹匣") ||
            Regex.IsMatch(question, "备用|备弹") && p.StartsWith("备用") ||
            question.Contains("换弹") && p.StartsWith("换弹") ||
            Regex.IsMatch(question, "射速|射击间隔") && p.StartsWith("射击间隔") ||
            question.Contains("射程") && p.StartsWith("射程")).ToArray();
        if (chosen.Length == 0) return fact.text.TrimEnd('。');
        return fact.title.Replace(" / ", "的") + "：" + string.Join("，", chosen);
    }
}
