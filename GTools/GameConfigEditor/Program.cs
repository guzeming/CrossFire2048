using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using OperationBlacktide.Shared.Combat;
using OperationBlacktide.Shared.GameLogic;

var builder = WebApplication.CreateBuilder(args);
string root = Path.GetFullPath(builder.Configuration["project-root"] ?? Path.Combine(builder.Environment.ContentRootPath, "../.."));
if (!Directory.Exists(Path.Combine(root, "GConfig"))) throw new DirectoryNotFoundException("Pass --project-root pointing to the game repository.");
int port = int.TryParse(builder.Configuration["port"], out var configuredPort) ? configuredPort : 8094;
builder.WebHost.UseUrls("http://127.0.0.1:" + port);
builder.WebHost.ConfigureKestrel(options => options.Limits.MaxRequestBodySize = 512 * 1024);
var app = builder.Build();
var json = new JsonSerializerOptions { IncludeFields = true };
var files = new[] { "Weapons.json", "Modes.json" };
string token = Convert.ToHexString(RandomNumberGenerator.GetBytes(24));
var gate = new object();
string Read(string file) => File.ReadAllText(Path.Combine(root, "GConfig", file));
string Hash(string value) => Convert.ToHexString(SHA256.HashData(Encoding.UTF8.GetBytes(value)));
var weaponNames = new Dictionary<string, string>();
string manifestPath = Path.Combine(root, "Assets/Art/Loadout/manifest.json");
if (File.Exists(manifestPath))
{
    using var manifest = JsonDocument.Parse(File.ReadAllText(manifestPath));
    foreach (var weapon in manifest.RootElement.GetProperty("weapons").EnumerateArray())
        weaponNames[weapon.GetProperty("id").GetString()] = weapon.GetProperty("name").GetString();
}

Dictionary<string, int> ReadIdentities(JsonElement rootElement, string file)
{
    var entries = rootElement.GetProperty(file == "Weapons.json" ? "weapons" : "modes").EnumerateArray();
    var identities = new Dictionary<string, int>();
    var numbers = new HashSet<int>();
    foreach (var entry in entries)
    {
        string resourceId = entry.GetProperty("id").GetString();
        if (!entry.TryGetProperty("configId", out var value) || !value.TryGetInt32(out int configId) || configId < 1)
            throw new ArgumentException("每条配置必须有从 1 开始的正整数 ID（configId）");
        if (!numbers.Add(configId)) throw new ArgumentException("同一张表内的 ID 不能重复：" + configId);
        if (!identities.TryAdd(resourceId, configId)) throw new ArgumentException("配置标识不能重复：" + resourceId);
    }
    return identities;
}

app.Use(async (context, next) =>
{
    if (!System.Net.IPAddress.IsLoopback(context.Connection.RemoteIpAddress)) { context.Response.StatusCode = 403; return; }
    // Restrict Host as well as binding, so external sites cannot use DNS rebinding to edit local files.
    if (context.Request.Host.Host != "127.0.0.1" && context.Request.Host.Host != "localhost") { context.Response.StatusCode = 403; return; }
    context.Response.Headers["X-Content-Type-Options"] = "nosniff";
    context.Response.Headers["Cache-Control"] = "no-store";
    context.Response.Headers["Content-Security-Policy"] = "default-src 'self'; script-src 'self'; style-src 'self'; frame-ancestors 'none'";
    await next();
});
app.UseDefaultFiles(); app.UseStaticFiles();
app.MapGet("/api/health", () => Results.Json(new { service = "Blacktide.GameConfigEditor", projectRoot = root, processId = Environment.ProcessId }));
app.MapGet("/api/catalog", () => Results.Json(new { files, token, weaponNames }));
app.MapGet("/api/document", (string name) =>
{
    if (!files.Contains(name)) return Results.NotFound();
    lock (gate) { string content = Read(name); return Results.Json(new { name, content, revision = Hash(content) }); }
});
app.MapPost("/api/document", (HttpRequest request, SaveRequest value) =>
{
    if (request.Headers["X-Config-Token"] != token) return Results.StatusCode(403);
    if (!files.Contains(value.Name) || value.Content == null) return Results.BadRequest(new { error = "未知配置文件" });
    try
    {
        using var document = JsonDocument.Parse(value.Content);
        if (value.Name == "Modes.json")
            (JsonSerializer.Deserialize<GameLogicTable>(value.Content, json) ?? throw new ArgumentException("玩法表不能为空")).Validate();
        else
            (JsonSerializer.Deserialize<WeaponTable>(value.Content, json) ?? throw new ArgumentException("武器表不能为空")).Validate();
        var identities = ReadIdentities(document.RootElement, value.Name);
        string normalized = JsonSerializer.Serialize(document.RootElement, new JsonSerializerOptions { WriteIndented = true }) + "\n";
        lock (gate)
        {
            string existingContent = Read(value.Name);
            if (Hash(existingContent) != value.Revision) return Results.Conflict(new { error = "文件已被其他操作修改，请重新加载后编辑。" });
            using var existing = JsonDocument.Parse(existingContent);
            var expected = ReadIdentities(existing.RootElement, value.Name);
            // IDs are persistent keys, never visual row numbers. Sorting must not reassign them.
            if (!identities.Keys.ToHashSet().SetEquals(expected.Keys))
                throw new ArgumentException("此面板仅编辑已有配置；新增、删除或更改配置标识需要同时维护资源映射");
            foreach (var identity in identities)
                if (identity.Value != expected[identity.Key]) throw new ArgumentException("已有配置的 ID 不可更改：" + identity.Key);
            string target = Path.Combine(root, "GConfig", value.Name);
            File.WriteAllText(target + ".tmp", normalized, new UTF8Encoding(false)); File.Move(target + ".tmp", target, true);
            string generated = Path.Combine(root, "Assets/Resources/Config", value.Name);
            Directory.CreateDirectory(Path.GetDirectoryName(generated));
            File.WriteAllText(generated + ".tmp", normalized, new UTF8Encoding(false)); File.Move(generated + ".tmp", generated, true);
            return Results.Json(new { revision = Hash(normalized), content = normalized, message = "已保存配置并导出 Unity 资源。重新进入玩法后生效。" });
        }
    }
    catch (Exception error) when (error is JsonException || error is ArgumentException || error is InvalidOperationException || error is KeyNotFoundException)
    { return Results.BadRequest(new { error = error.Message }); }
});
AssistantEditor.Map(app, root, token, gate);
app.Run();
record SaveRequest(string Name, string Content, string Revision);
