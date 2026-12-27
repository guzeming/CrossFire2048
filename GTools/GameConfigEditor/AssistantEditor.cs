using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using System.Text.RegularExpressions;
using Blacktide.LocalAssistant;
using OperationBlacktide.Client.Features.Lobby;
using OperationBlacktide.Shared.Combat;
using OperationBlacktide.Shared.GameLogic;
using OperationBlacktide.Shared.Modes.Demolition;

internal static class AssistantEditor
{
    static readonly JsonSerializerOptions Json = new() { IncludeFields = true, Encoder = System.Text.Encodings.Web.JavaScriptEncoder.UnsafeRelaxedJsonEscaping };
    static readonly string[] Documents = { "AssistantGuide.json", "DemolitionRules.json" };
    static string Hash(string text) => Convert.ToHexString(SHA256.HashData(Encoding.UTF8.GetBytes(text)));
    static string Read(string root, string name) => File.ReadAllText(Path.Combine(root, "GConfig", name));
    static T Decode<T>(string text) => JsonSerializer.Deserialize<T>(text, Json) ?? throw new ArgumentException("配置不能为空");

    public static void Map(WebApplication app, string root, string token, object gate)
    {
        app.MapGet("/api/assistant", () => {
            try { lock (gate) {
                var facts = Derived(root);
                return Results.Json(new {
                    documents = Documents.Select(name => { string content = Read(root, name); return new { name, content, revision = Hash(content) }; }).ToArray(),
                    facts, requiredIds = AssistantGuideValidation.RequiredIds, persona = GameContextPrompt.Persona,
                    model = "Qwen2.5-1.5B-Instruct · Q4_K_M", bindings = Bindings,
                    flow = "文字资料 + 游戏配置 + 本轮状态 → 精确资料回答 / 检索前 5 条交给本地模型",
                    exported = Documents.All(name => File.Exists(Path.Combine(root, "Assets/Resources/Config", name)) && Read(root, name) == File.ReadAllText(Path.Combine(root, "Assets/Resources/Config", name)))
                }, Json);
            } } catch (Exception e) { return Results.BadRequest(new { error = "读取助手资料失败：" + e.Message }); }
        });
        app.MapPost("/api/assistant/document", (HttpRequest request, SaveRequest value) => {
            if (request.Headers["X-Config-Token"] != token) return Results.StatusCode(403);
            if (!Documents.Contains(value.Name)) return Results.BadRequest(new { error = "未知助手配置文件" });
            try { lock (gate) {
                Validate(value.Name, value.Content);
                string previous = Read(root, value.Name);
                if (Hash(previous) != value.Revision) return Results.Conflict(new { error = "文件已被其他操作修改。请先下载草稿，再重新加载合并，避免覆盖其他修改。" });
                using var doc = JsonDocument.Parse(value.Content);
                string normalized = JsonSerializer.Serialize(doc.RootElement, new JsonSerializerOptions { WriteIndented = true, Encoder = System.Text.Encodings.Web.JavaScriptEncoder.UnsafeRelaxedJsonEscaping }) + "\n";
                string source = Path.Combine(root, "GConfig", value.Name), target = Path.Combine(root, "Assets/Resources/Config", value.Name);
                Directory.CreateDirectory(Path.GetDirectoryName(target));
                string previousTarget = File.Exists(target) ? File.ReadAllText(target) : null;
                Atomic(source, normalized);
                try { Atomic(target, normalized); }
                catch { Atomic(source, previous); if (previousTarget != null) Atomic(target, previousTarget); throw; }
                return Results.Json(new { content = normalized, revision = Hash(normalized), message = "已保存到 GConfig 并导出 Unity 资源。编辑器等待资源导入后开始新一轮对话；已打包客户端需重新构建。" });
            } } catch (Exception e) { return Results.BadRequest(new { error = e.Message }); }
        });
        app.MapPost("/api/assistant/preview", (HttpRequest request, PreviewRequest value) => {
            if (request.Headers["X-Config-Token"] != token) return Results.StatusCode(403);
            try { lock (gate) {
                if (string.IsNullOrWhiteSpace(value.Question) || value.Question.Length > 500) throw new ArgumentException("试问内容须为 1–500 字符");
                string guideText = value.GuideContent ?? Read(root, "AssistantGuide.json");
                string rulesText = value.RulesContent ?? Read(root, "DemolitionRules.json");
                Validate("AssistantGuide.json", guideText); Validate("DemolitionRules.json", rulesText);
                var context = value.Context.Deserialize<AssistantContext>(Json) ?? new AssistantContext();
                foreach (string field in new[] { context.page, context.selectedMode, context.agent, context.loadoutTeam, context.primaryWeapon, context.displayWeapon, context.previewWeapon, context.partyStatus, context.roomStatus })
                    if (field == null || field.Length > 400) throw new ArgumentException("示例状态字段不能为空，且最多 400 字符");
                if (context.equippedWeapons == null || context.equippedWeapons.Length > 32 || context.equippedWeapons.Any(s => s == null || s.Length > 100)) throw new ArgumentException("示例配装无效");
                context.facts = Decode<AssistantGuide>(guideText).facts.Concat(Derived(root, rulesText)).ToArray();
                // Exercise the exact same context limits and answer selection as the offline runtime.
                GameContextPrompt.Parse(JsonSerializer.Serialize(context, Json));
                bool direct = GameFactAnswers.TryAnswer(value.Question, context, out string answer);
                return Results.Json(new {
                    answer = direct ? answer : "这句话会交给本地模型生成回复；此页面只预览资料检索与提示词，不启动模型或语音。",
                    answerSource = direct ? "game_data" : "model_preview", prompt = GameContextPrompt.Build(value.Question, context),
                    matches = GameContextPrompt.Rank(value.Question, context).Take(5).Select(x => new { fact = x.fact, score = x.score }).ToArray()
                }, Json);
            } } catch (Exception e) { return Results.BadRequest(new { error = e.Message }); }
        });
    }

    static void Atomic(string path, string content)
    {
        string temporary = path + ".assistant.tmp";
        try { File.WriteAllText(temporary, content, new UTF8Encoding(false)); File.Move(temporary, path, true); }
        finally { if (File.Exists(temporary)) File.Delete(temporary); }
    }
    static void Validate(string name, string content)
    {
        if (content == null || content.Length > 50000) throw new ArgumentException("配置为空或超过 50000 字符");
        if (name == "AssistantGuide.json") Decode<AssistantGuide>(content).Validate();
        else {
            using var doc = JsonDocument.Parse(content);
            foreach (var field in typeof(DemolitionRules).GetFields())
                if (!doc.RootElement.TryGetProperty(field.Name, out var value) || value.ValueKind != JsonValueKind.Number) throw new ArgumentException("缺少规则数值：" + field.Name);
            Decode<DemolitionRules>(content).Validate();
        }
    }

    // Read the actual Unity catalog, including its serialized display names and teams.
    // It uses a deliberately narrow reader for the repository's one-record-per-line catalog format.
    static (string id, string name, int team)[] Catalog(string root, string section)
    {
        string path = Path.Combine(root, "Assets/Resources/Loadout/EquipmentCatalog.asset");
        string yaml = File.ReadAllText(path);
        var block = Regex.Match(yaml, @"(?ms)^  " + section + @":\r?\n(.*?)(?=^  [a-zA-Z]+:|\z)");
        if (!block.Success) throw new InvalidDataException("找不到角色目录字段：" + section);
        return Regex.Matches(block.Groups[1].Value, @"(?m)^  - id: ([^\r\n]+)\r?\n    displayName: ([^\r\n]+)(?:\r?\n    team: (\d+))?")
            .Select(m => (m.Groups[1].Value.Trim(), Name(m.Groups[2].Value.Trim()), int.TryParse(m.Groups[3].Value, out int team) ? team : 0)).ToArray();
    }
    static string Name(string value) => value.StartsWith('"') ? JsonSerializer.Deserialize<string>(value) : value;
    internal static AssistantFact[] Derived(string root, string rulesText = null)
    {
        var weapons = Decode<WeaponTable>(Read(root, "Weapons.json")); weapons.Validate();
        var modes = Decode<GameLogicTable>(Read(root, "Modes.json")); modes.Validate();
        var catalog = Catalog(root, "weapons"); var agents = Catalog(root, "agents");
        if (catalog.Length == 0 || agents.Length == 0) throw new InvalidDataException("角色目录为空，不能生成资料预览");
        var facts = new List<AssistantFact>();
        foreach (var entry in catalog) {
            var w = weapons.Find(entry.id);
            if (w != null) facts.Add(AssistantKnowledgeFacts.Weapon("训练场", entry.name, w, "Config/Weapons.json"));
        }
        facts.Add(new AssistantFact { id = "agents", title = "可选角色", keywords = "角色 选角 人物 干员 CT T", text = string.Join("；", agents.Select(a => (a.team == 1 ? "CT" : "T") + "：" + a.name)), source = "Loadout/EquipmentCatalog" });
        foreach (string id in new[] { "weapon_rif_ak47", "weapon_rif_m4a1_silencer", "weapon_pist_deagle", "weapon_pist_glock18", "weapon_pist_usp_silencer" })
            facts.Add(AssistantKnowledgeFacts.Weapon("爆破模式", catalog.FirstOrDefault(w => w.id == id).name ?? id, DemolitionEconomyComponent.CreateWeaponInfo(id), "DemolitionEconomyComponent.CreateWeaponInfo"));
        facts.Add(AssistantKnowledgeFacts.Weapon("联机测试场", "测试步枪", weapons.Find("battle_m4") ?? throw new InvalidDataException("缺少联机测试步枪"), "Config/Weapons.json#battle_m4"));
        var rules = Decode<DemolitionRules>(rulesText ?? Read(root, "DemolitionRules.json")); rules.Validate();
        facts.Add(AssistantKnowledgeFacts.Timers(rules));
        foreach (string id in new[] { "training", "battle" }) facts.Add(AssistantKnowledgeFacts.Supply(id, modes.Find(id) ?? throw new InvalidDataException("缺少玩法：" + id)));
        return facts.ToArray();
    }
    static readonly object[] Bindings = {
        new { key = "page", label = "当前页面", source = "LobbyPanel.SelectedTabName", sample = "选角" },
        new { key = "selectedMode", label = "所选模式", source = "LobbyPanel.SelectedModeName", sample = "训练场" },
        new { key = "loadoutTeam", label = "大厅配装阵营", source = "LobbyLoadoutView.Store.Team", sample = "T 恐怖分子" },
        new { key = "agent", label = "已选角色", source = "Store.Current.agentId → EquipmentCatalog", sample = "专业人士" },
        new { key = "primaryWeapon", label = "已装备主武器", source = "Store.Equipped(rifle.main)", sample = "AK-47" },
        new { key = "displayWeapon", label = "大厅展示武器", source = "Store.Current.displayWeaponId", sample = "AK-47" },
        new { key = "previewWeapon", label = "装备页预览武器", source = "LobbyLoadoutView.SelectedWeaponId", sample = "当前不在装备预览页" },
        new { key = "equippedWeapons", label = "已保存配装（用顿号分隔）", source = "Store.Current.slots（不是对局背包）", sample = "AK-47、Glock-18" },
        new { key = "partyStatus", label = "组队与匹配", source = "DemolitionGateway.State（超过 5 秒未更新则未知）", sample = "未取得最新队伍状态，无法确认是否组队或正在匹配" },
        new { key = "roomStatus", label = "房间与分队", source = "DemolitionGateway.State.Room（与大厅配装阵营独立）", sample = "未取得最新房间状态，不能把大厅配装阵营当成房间分队" }
    };
    public record PreviewRequest(string Question, string GuideContent, string RulesContent, JsonElement Context);
}
