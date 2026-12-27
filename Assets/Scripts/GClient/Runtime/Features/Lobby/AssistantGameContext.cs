using System;
using System.Collections.Generic;
using System.Linq;
using OperationBlacktide.Client.App;
using OperationBlacktide.Client.Content;
using OperationBlacktide.Client.Features.Demolition;
using OperationBlacktide.Shared.Combat;
using OperationBlacktide.Shared.Modes.Demolition;
using OperationBlacktide.Simulation;
using UnityEngine;

namespace OperationBlacktide.Client.Features.Lobby
{
    public static class AssistantGameContext
    {
        public static AssistantContext Capture(LobbyPanel panel)
        {
            var view = panel != null ? panel.LoadoutView : null;
            var catalog = view != null ? view.catalog : Resources.Load<EquipmentCatalog>("Loadout/EquipmentCatalog");
            var store = view != null ? view.Store : null;
            var context = new AssistantContext {
                page = panel != null ? panel.SelectedTabName : "大厅页面暂不可用",
                selectedMode = panel != null ? panel.SelectedModeName : "未知",
                loadoutTeam = store != null ? store.Team + (store.Team == EquipmentTeam.CT ? " 反恐精英" : " 恐怖分子") : "未读取",
                agent = store != null ? catalog.Agent(store.Current.agentId)?.displayName ?? "未读取" : "未读取",
                displayWeapon = store != null ? Name(catalog, store.Current.displayWeaponId) : "未读取",
                primaryWeapon = store != null ? Name(catalog, store.Equipped(store.Team, "rifle.main")?.id) : "未读取",
                previewWeapon = panel != null && panel.SelectedTabIndex == 1 ? Name(catalog, view?.SelectedWeaponId) : "当前不在装备预览页",
                equippedWeapons = store != null ? store.Current.slots.Select(s => Name(catalog, s.weaponId)).ToArray() : Array.Empty<string>()
            };
            var flow = GameSceneFlow.Instance;
            var gateway = flow != null ? flow.GetComponent<DemolitionGateway>() : null; // Read only: never create a network service here.
            FillTeamState(context, gateway != null ? gateway.State : null,
                flow != null && flow.Auth != null ? flow.Auth.Session.UserId : "",
                gateway == null || gateway.StateAt <= 0 || Time.unscaledTime - gateway.StateAt > 5);
            context.facts = Knowledge(catalog).ToArray();
            return context;
        }

        public static void FillTeamState(AssistantContext context, DemolitionResponse state, string userId, bool stale)
        {
            if (stale || state == null)
            {
                context.partyStatus = "未取得最新队伍状态，无法确认是否组队或正在匹配";
                context.roomStatus = "未取得最新房间状态，不能把大厅配装阵营当成房间分队";
                return;
            }
            var party = state.Party ?? Array.Empty<LobbyMember>();
            context.partyStatus = (string.IsNullOrEmpty(state.PartyCode) ? "当前未加入队伍" :
                $"当前队伍 {party.Length} 人；" + (state.LeaderId == userId ? "你是队长；" : "你不是队长；") +
                "成员：" + string.Join("、", party.Select(m => Label(m.Name) + (m.Online ? "" : "（离线）")))) +
                "；匹配阶段：" + Phase(state.Phase) + "；AI补齐：" + (state.AllowAI ? "开启" : "关闭");
            var room = state.Room;
            if (room == null || string.IsNullOrEmpty(room.Code)) { context.roomStatus = "当前未加入自定义房间"; return; }
            var members = room.Members ?? Array.Empty<LobbyMember>();
            var self = members.FirstOrDefault(m => m.UserId == userId);
            context.roomStatus = $"房间名：{Label(room.Name)}；人数 {members.Length}/10；" +
                (room.HostId == userId ? "你是房主；" : "你不是房主；") +
                (self == null ? "你的房间分队未知" : $"你的房间分队：{(self.Team == 0 ? "T 进攻方" : self.Team == 1 ? "CT 防守方" : "未分配")}；{(self.Ready ? "已准备" : "未准备")}") +
                "；AI补齐：" + (room.AllowAI ? "开启" : "关闭");
        }

        private static string Phase(LobbyPhase phase)
        {
            switch (phase) {
                case LobbyPhase.Idle: return "空闲";
                case LobbyPhase.Queued: return "匹配排队中";
                case LobbyPhase.Confirming: return "等待接受对局";
                case LobbyPhase.Allocating: return "分配对局中";
                case LobbyPhase.Loading: return "加载对局中";
                case LobbyPhase.Playing: return "对局中";
                default: return "未知";
            }
        }
        private static string Label(string value) => (value ?? "").Replace('\n', ' ').Replace('\r', ' ').Substring(0, Math.Min((value ?? "").Length, 40));
        private static string Name(EquipmentCatalog catalog, string id) => catalog != null ? catalog.Weapon(id)?.displayName ?? id ?? "未读取" : id ?? "未读取";
        private static IEnumerable<AssistantFact> Knowledge(EquipmentCatalog catalog)
        {
            var guide = Resources.Load<TextAsset>("Config/AssistantGuide");
            if (guide != null) foreach (var fact in JsonUtility.FromJson<AssistantGuide>(guide.text).facts) yield return fact;
            if (catalog != null)
            {
                foreach (var item in catalog.weapons)
                {
                    var info = GameConfig.FindWeapon(item.id);
                    if (info != null) yield return AssistantKnowledgeFacts.Weapon("训练场", item.displayName, info, "Config/Weapons.json");
                }
                yield return new AssistantFact { id = "agents", title = "可选角色", keywords = "角色 选角 人物 干员 CT T",
                    text = string.Join("；", catalog.agents.Select(a => a.team + "：" + a.displayName)), source = "Loadout/EquipmentCatalog" };
            }
            foreach (string id in new[] { "weapon_rif_ak47", "weapon_rif_m4a1_silencer", "weapon_pist_deagle", "weapon_pist_glock18", "weapon_pist_usp_silencer" })
                yield return AssistantKnowledgeFacts.Weapon("爆破模式", Name(catalog, id), DemolitionEconomyComponent.CreateWeaponInfo(id), "DemolitionEconomyComponent.CreateWeaponInfo");
            yield return AssistantKnowledgeFacts.Weapon("联机测试场", "测试步枪", GameConfig.LoadBattleWeapon(), "Config/Weapons.json#battle_m4");
            var rulesAsset = Resources.Load<TextAsset>("Config/DemolitionRules");
            if (rulesAsset != null)
            {
                var r = JsonUtility.FromJson<DemolitionRules>(rulesAsset.text); r.Validate();
                yield return AssistantKnowledgeFacts.Timers(r);
            }
            foreach (string mode in new[] { "training", "battle" })
            {
                var m = GameConfig.LoadMode(mode);
                yield return AssistantKnowledgeFacts.Supply(mode, m);
            }
        }
    }
}
