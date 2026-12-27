// Run in an isolated Unity editor project. Reads the actual prefab/config; does not enter Play Mode or connect to a server.
using System;
using System.IO;
using System.Linq;
using System.Reflection;
using OperationBlacktide.Client.Features.Lobby;
using OperationBlacktide.Client.Content;
using OperationBlacktide.Shared.Modes.Demolition;
using UnityEditor;
using UnityEngine;

public static class ExportAssistantContextChecks
{
    public static void Run()
    {
        string output = Environment.GetEnvironmentVariable("BLACKTIDE_CONTEXT_CHECK_OUTPUT");
        Directory.CreateDirectory(output);
        var root = PrefabUtility.LoadPrefabContents("Assets/Resources/UI/Panels/LobbyPanel.prefab");
        string account = "assistant-context-check-" + Guid.NewGuid().ToString("N");
        LobbyLoadoutStore store = null;
        try
        {
            var panel = root.GetComponent<LobbyPanel>(); var view = panel.LoadoutView;
            store = new LobbyLoadoutStore(view.catalog, account);
            Set(view, "<Store>k__BackingField", store);
            var ct = AssistantGameContext.Capture(panel); Save("ct", ct);
            Check(ct.loadoutTeam.StartsWith("CT") && ct.agent == "SAS" && ct.primaryWeapon == "M4A1-S", "CT source state");
            Check(ct.partyStatus.Contains("无法确认"), "Unavailable team must not become solo");
            Check(ct.facts.First(f => f.id == "训练场:weapon_rif_ak47").text.Contains("基础伤害36"), "Training configuration");
            Check(ct.facts.First(f => f.id == "爆破模式:weapon_rif_ak47").text.Contains("基础伤害30"), "Authoritative demolition weapon factory");
            Check(ct.facts.First(f => f.id == "demolition.timers").text.Contains("无拆弹器拆除10秒，有拆弹器5秒"), "Demolition rules");
            store.SelectTeam(EquipmentTeam.T); Check(store.EquipAgent("tm_professional_varf"), "Agent change");
            Set(panel, "<SelectedTabIndex>k__BackingField", 1);
            Set(view, "selectedWeapon", "weapon_pist_cz75a");
            var preview = AssistantGameContext.Capture(panel); Save("t-preview", preview);
            Check(preview.page == "装备" && preview.agent == "专业人士" && preview.primaryWeapon == "AK-47", "Updated page, team, agent");
            Check(preview.previewWeapon == "CZ75-Auto" && preview.displayWeapon == "AK-47" && !preview.equippedWeapons.Contains("CZ75-Auto"), "Preview separate from equipped display");
            Check(store.EquipWeapon("weapon_pist_cz75a") && store.SetDisplayWeapon("weapon_pist_cz75a"), "Equip display change");
            var equipped = AssistantGameContext.Capture(panel); Save("t-equipped", equipped);
            Check(equipped.displayWeapon == "CZ75-Auto", "Display reflects saved change");
            var server = new DemolitionResponse { PartyCode = "test-only", LeaderId = "self", Phase = LobbyPhase.Queued, AllowAI = true,
                Party = new[] { new LobbyMember { UserId = "self", Name = "玩家甲" }, new LobbyMember { UserId = "other", Name = "玩家乙" } },
                Room = new RoomView { Code = "test-only", Name = "验证房间", HostId = "other", Members = new[] { new LobbyMember { UserId = "self", Team = 1, Ready = true } } } };
            AssistantGameContext.FillTeamState(equipped, server, "self", false); Save("room", equipped);
            Check(equipped.partyStatus.Contains("2 人") && equipped.partyStatus.Contains("你是队长"), "Actual party response");
            Check(equipped.roomStatus.Contains("CT 防守方") && equipped.loadoutTeam.StartsWith("T"), "Room team is independent of loadout team");
            AssistantGameContext.FillTeamState(equipped, server, "self", true); Save("stale", equipped);
            Check(!equipped.roomStatus.Contains("CT 防守方") && equipped.partyStatus.Contains("未取得最新"), "Stale data cleared");
            AssistantGameContext.FillTeamState(equipped, new DemolitionResponse(), "self", false); Save("solo", equipped);
            Check(equipped.partyStatus.Contains("未加入队伍") && equipped.roomStatus.Contains("未加入自定义房间"), "Confirmed empty state");
            File.WriteAllText(Path.Combine(output, "unity-result.json"), "{\"passed\":true,\"checks\":\"prefab, config, mode-specific weapons, saved loadout, preview, party, room, stale/empty state\"}");
            Debug.Log("ASSISTANT_CONTEXT_SOURCE_CHECKS_PASS");
        }
        finally
        {
            if (store != null) { PlayerPrefs.DeleteKey(store.StorageKey); PlayerPrefs.Save(); }
            PrefabUtility.UnloadPrefabContents(root);
        }
        void Save(string name, AssistantContext context) => File.WriteAllText(Path.Combine(output, name + ".json"), JsonUtility.ToJson(context, true));
    }
    private static void Set(object value, string field, object data) => value.GetType().GetField(field, BindingFlags.Instance | BindingFlags.NonPublic).SetValue(value, data);
    private static void Check(bool condition, string name) { if (!condition) throw new Exception("Context check failed: " + name); }
}
