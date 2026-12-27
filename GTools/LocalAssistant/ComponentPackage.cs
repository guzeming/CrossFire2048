using System.IO.Compression;
using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using OperationBlacktide.Client.Content.Packages;

namespace Blacktide.LocalAssistant;

internal static class ComponentPackage
{
    internal static readonly JsonSerializerOptions Json = new() { IncludeFields = true, WriteIndented = true };
    private const string Speech = "sherpa-onnx-streaming-zipformer-small-ctc-zh-int8-2025-04-01";

    public static async Task<int> Build(string source, string output, string version, string? hostDirectory = null)
    {
        if (!System.Text.RegularExpressions.Regex.IsMatch(version, @"^[0-9]+\.[0-9]+\.[0-9]+([.-][a-zA-Z0-9-]+)?$")) throw new ArgumentException("组件版本号无效");
        source = Path.GetFullPath(source); output = Path.GetFullPath(output);
        hostDirectory = Path.GetFullPath(hostDirectory ?? Path.Combine(source, "host"));
        if (!File.Exists(Path.Combine(hostDirectory, "Blacktide.LocalAssistant.exe"))) throw new FileNotFoundException("缺少组件运行程序");
        if (Directory.Exists(output) && Directory.EnumerateFileSystemEntries(output).Any()) throw new IOException("组件输出目录已存在，请使用新的版本目录。");
        foreach (string file in new[] { "dialogue.gguf", "llama/llama-server.exe", Speech + "/model.int8.onnx", Speech + "/tokens.txt" })
            if (!File.Exists(Path.Combine(source, file))) throw new FileNotFoundException("缺少组件文件: " + file);
        Directory.CreateDirectory(output);
        string archiveName = "blacktide-ai-voice-win-x64-" + version + ".zip";
        var manifest = new ContentPackageManifest { packageId = "ai-voice", displayName = "黑潮 AI 语音组件", platform = "win-x64", version = version, archiveFile = archiveName };
        var files = new List<ContentPackageFile>();
        var paths = new List<string> { "dialogue.gguf" };
        paths.AddRange(Directory.GetFiles(hostDirectory, "*", SearchOption.AllDirectories)
            .Where(path => !path.EndsWith(".pdb", StringComparison.OrdinalIgnoreCase))
            .Select(path => "host/" + Path.GetRelativePath(hostDirectory, path).Replace('\\', '/')));
        foreach (string directory in new[] { "llama", Speech })
            paths.AddRange(Directory.GetFiles(Path.Combine(source, directory), "*", SearchOption.AllDirectories)
                .Select(path => Path.GetRelativePath(source, path).Replace('\\', '/'))
                .Where(path => !path.EndsWith(".pdb", StringComparison.OrdinalIgnoreCase) && !path.Contains("/test_wavs/")));
        string archivePath = Path.Combine(output, archiveName);
        using (var archive = ZipFile.Open(archivePath + ".partial", ZipArchiveMode.Create))
        {
            foreach (string relative in paths.OrderBy(p => p, StringComparer.Ordinal))
            {
                string path = relative.StartsWith("host/") ? Path.Combine(hostDirectory, relative.Substring(5)) : Path.Combine(source, relative);
                if ((File.GetAttributes(path) & FileAttributes.ReparsePoint) != 0) throw new IOException("组件源文件不能是目录链接");
                var file = new ContentPackageFile { path = relative, bytes = new FileInfo(path).Length, sha256 = await Hash(path) };
                files.Add(file); manifest.installedBytes += file.bytes;
                var entry = archive.CreateEntry(relative, CompressionLevel.Fastest);
                entry.LastWriteTime = new DateTimeOffset(2026, 1, 1, 0, 0, 0, TimeSpan.Zero);
                using var input = File.OpenRead(path); using var stream = entry.Open(); await input.CopyToAsync(stream);
            }
            const string notice = "Blacktide optional AI voice component\nQwen2.5-1.5B-Instruct Q4_K_M: https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct-GGUF (Apache-2.0)\nsherpa-onnx 1.13.8 and Chinese streaming Zipformer model: https://github.com/k2-fsa/sherpa-onnx (Apache-2.0)\nllama.cpp b11811: https://github.com/ggml-org/llama.cpp (MIT)\n.NET 8 / System.Speech: https://github.com/dotnet/runtime (MIT)\nWindows Chinese speech voices are provided by the installed operating system, not redistributed in this package.\n";
            byte[] data = Encoding.UTF8.GetBytes(notice);
            var notices = archive.CreateEntry("THIRD-PARTY-NOTICES.txt");
            using (var stream = notices.Open()) await stream.WriteAsync(data);
            files.Add(new ContentPackageFile { path = notices.FullName, bytes = data.Length, sha256 = Convert.ToHexString(SHA256.HashData(data)).ToLowerInvariant() });
            manifest.installedBytes += data.Length;
        }
        File.Move(archivePath + ".partial", archivePath);
        manifest.files = files.ToArray(); manifest.downloadBytes = new FileInfo(archivePath).Length; manifest.sha256 = await Hash(archivePath);
        manifest.Validate();
        await File.WriteAllTextAsync(Path.Combine(output, "manifest.json"), JsonSerializer.Serialize(manifest, Json));
        await File.WriteAllTextAsync(Path.Combine(output, "README.txt"), $"黑潮 AI 语音组件 {version}\n\n将此目录中的 {archiveName} 与 manifest.json 上传到自己的静态文件服务器 / Releases / CDN。\n在游戏的 Resources/Config/OptionalContentSource.json 配置 baseUrl 为该目录的 HTTPS 地址，末尾不带文件名。\n支持 HTTP Range 可断点续传；不支持时客户端会安全重下。请提供原始 ZIP 文件，不要返回下载网页。\n\n下载大小：{manifest.downloadBytes:N0} 字节\n安装大小：{manifest.installedBytes:N0} 字节\nSHA-256：{manifest.sha256}\n\nWindows 中文系统语音须在玩家系统中已安装。此包不包含用户录音、对话、下载缓存或开发调试文件。\n");
        Console.WriteLine(JsonSerializer.Serialize(new { result = "COMPONENT_PACKAGE_READY", output, manifest.downloadBytes, manifest.installedBytes, manifest.sha256 }));
        return 0;
    }
    public static async Task<int> Install(string root, string manifestPath, string baseUrl)
    {
        using var cancel = new CancellationTokenSource();
        _ = Task.Run(async () => { try { while (await Console.In.ReadLineAsync() is { } line) { if (line.Contains("cancel")) break; } cancel.Cancel(); } catch (ObjectDisposedException) { } });
        using var http = new HttpClient { Timeout = Timeout.InfiniteTimeSpan };
        try
        {
            var manifest = JsonSerializer.Deserialize<ContentPackageManifest>(await File.ReadAllTextAsync(manifestPath), Json)!;
            string installed = await new ContentPackageDownloader(http).Install(manifest, root, baseUrl, 0,
                p => Console.WriteLine(JsonSerializer.Serialize(new { type = "progress", p.stage, p.downloadedBytes, p.totalBytes, p.bytesPerSecond })), cancel.Token);
            Console.WriteLine(JsonSerializer.Serialize(new { type = "installed", path = installed })); return 0;
        }
        catch (OperationCanceledException) { Console.WriteLine("{\"type\":\"cancelled\"}"); return 2; }
        catch (Exception error) { Console.Error.WriteLine(error); Console.WriteLine(JsonSerializer.Serialize(new { type = "error", text = error.Message })); return 1; }
    }
    private static async Task<string> Hash(string path)
    { using var input = File.OpenRead(path); return Convert.ToHexString(await SHA256.HashDataAsync(input)).ToLowerInvariant(); }
}
