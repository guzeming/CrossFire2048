using System.Globalization;
using OperationBlacktide.Shared.Combat;
using OperationBlacktide.Shared.GameLogic;
using OperationBlacktide.Shared.Modes.Demolition;

namespace OperationBlacktide.Client.Features.Lobby
{
    // Shared by Unity and the web editor so the displayed numeric facts cannot drift.
    public static class AssistantKnowledgeFacts
    {
        private static string N(float value) => value.ToString("0.##", CultureInfo.InvariantCulture);
        public static AssistantFact Weapon(string mode, string name, WeaponInfo w, string source) => new AssistantFact {
            id = mode + ":" + w.id, title = mode + " / " + name, keywords = name + " " + w.id,
            source = source, text = $"{mode}的{name}：基础伤害{N(w.damage)}，弹匣{w.magazineSize}发，备用弹药{w.reserveAmmo}发，换弹{N(w.reloadDuration)}秒，射击间隔{N(w.cycleTime)}秒，射程{N(w.range)}米，弹丸数{w.pelletCount}。基础伤害不代表任意距离和命中部位的最终扣血。"
        };
        public static AssistantFact Timers(DemolitionRules r) => new AssistantFact {
            id = "demolition.timers", title = "爆破回合与经济参数", keywords = "爆破 时间 秒 回合 冻结 准备 购买 C4 炸弹 爆炸 安装 拆除 拆弹器 钳子 金钱 上限",
            text = $"购买准备{N(r.FreezeSeconds)}秒；回合{N(r.RoundSeconds)}秒；C4安装{N(r.PlantSeconds)}秒；安装后{N(r.BombSeconds)}秒爆炸；无拆弹器拆除{N(r.DefuseSeconds)}秒，有拆弹器{N(r.KitSeconds)}秒；结算{N(r.ResultSeconds)}秒；半场{r.HalfRounds}回合；起始金钱{r.StartingMoney}，金钱上限{r.MaxMoney}。",
            source = "Config/DemolitionRules.json"
        };
        public static AssistantFact Supply(string mode, GameLogicInfo m) => new AssistantFact {
            id = mode + ".supply", title = mode == "training" ? "训练场补给" : "联机测试场补给", keywords = mode == "training" ? "训练 无限 弹药 复活 投掷物" : "联机测试场 弹药 复活",
            text = (mode == "training" ? "训练场" : "联机测试场") + $"：备用弹药{(m.infiniteAmmoReserve ? "无限补给" : "有限")}，投掷物{(m.infiniteThrowables ? "无限补给" : "有限")}，复活等待{N(m.respawnDelay)}秒。", source = "Config/Modes.json#" + mode
        };
    }
}
