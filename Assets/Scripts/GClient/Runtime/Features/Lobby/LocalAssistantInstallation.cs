using System;
using System.Collections.Concurrent;
using System.Collections.Generic;
using System.IO;
using System.Net.Http;
using System.Threading;
using System.Threading.Tasks;
using OperationBlacktide.Client.Content.Packages;
using UnityEngine;

namespace OperationBlacktide.Client.Features.Lobby
{
    /// <summary>Download lifetime belongs to the game, independently of settings or scene lifetime.</summary>
    public sealed class LocalAssistantInstallation : MonoBehaviour
    {
        public const string SpeechModel = "sherpa-onnx-streaming-zipformer-small-ctc-zh-int8-2025-04-01";
        private static LocalAssistantInstallation instance;
        private static ContentPackageManifest manifest;
        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]
        private static void ResetManifest() { manifest = null; }
        private readonly ConcurrentQueue<Action> updates = new ConcurrentQueue<Action>();
        private CancellationTokenSource cancellation;
        private bool stopping;
        public static string InstallPath => Path.Combine(Application.persistentDataPath, "LocalAssistant");
        public bool IsBusy { get; private set; }
        public bool IsCancelling { get; private set; }
        public float Progress => TotalBytes > 0 ? Mathf.Clamp01((float)DownloadedBytes / TotalBytes) : 0;
        public long DownloadedBytes { get; private set; }
        public long TotalBytes => Manifest != null ? Manifest.downloadBytes : 0;
        public double BytesPerSecond { get; private set; }
        public string Status { get; private set; } = "";
        public string Stage { get; private set; } = "idle";
        public event Action Changed;
        [Serializable] private sealed class Source { public string baseUrl = ""; public long bytesPerSecondLimit = 4194304; }
        public static bool Supported => Application.platform == RuntimePlatform.WindowsPlayer || Application.platform == RuntimePlatform.WindowsEditor;
        public static ContentPackageManifest Manifest
        {
            get
            {
                if (manifest != null) return manifest;
                var asset = Resources.Load<TextAsset>("Config/AssistantPackage");
                if (asset == null) return null;
                try { var value = JsonUtility.FromJson<ContentPackageManifest>(asset.text); value.Validate(); return manifest = value; }
                catch (Exception) { return null; }
            }
        }
        private static Source ReadSource()
        {
            var asset = Resources.Load<TextAsset>("Config/OptionalContentSource");
            try { return asset != null ? JsonUtility.FromJson<Source>(asset.text) ?? new Source() : new Source(); }
            catch (Exception) { return new Source(); }
        }
        public static bool SourceConfigured
        {
            get { try { return Manifest != null && Manifest.DownloadUri(ReadSource().baseUrl) != null; } catch (Exception) { return false; } }
        }
        public static LocalAssistantInstallation Instance
        {
            get
            {
                if (instance == null)
                {
                    instance = new GameObject("LocalAssistantDownloads").AddComponent<LocalAssistantInstallation>();
                    DontDestroyOnLoad(instance.gameObject); instance.RestoreProgress();
                }
                return instance;
            }
        }
        private void RestoreProgress()
        {
            if (Manifest == null) return;
            string archive = Manifest.ArchivePath(InstallPath);
            try
            {
                DownloadedBytes = File.Exists(archive) ? new FileInfo(archive).Length : File.Exists(archive + ".partial") ? new FileInfo(archive + ".partial").Length : 0;
                if (DownloadedBytes > 0) { Stage = "paused"; Status = "下载已暂停"; }
            }
            catch (IOException) { }
        }
        public static bool ModelsInstalled(string path)
        {
            if (string.IsNullOrEmpty(path)) return false;
            try
            {
                return new FileInfo(Path.Combine(path, "dialogue.gguf")).Length == 1117320736L
                    && File.Exists(Path.Combine(path, "llama", "llama-server.exe"))
                    && new FileInfo(Path.Combine(path, SpeechModel, "model.int8.onnx")).Length == 26342340L
                    && File.Exists(Path.Combine(path, SpeechModel, "tokens.txt"));
            }
            catch (IOException) { return false; }
            catch (UnauthorizedAccessException) { return false; }
        }
        private static IEnumerable<string> ModelCandidates()
        {
            yield return InstallPath;
            string configured = Environment.GetEnvironmentVariable("BLACKTIDE_ASSISTANT_HOME");
            if (!string.IsNullOrWhiteSpace(configured)) yield return configured;
            yield return Path.Combine(Path.GetDirectoryName(Application.dataPath), "LocalAssistant");
#if UNITY_EDITOR || DEVELOPMENT_BUILD
            var directory = new DirectoryInfo(Application.dataPath);
            for (int i = 0; directory != null && i < 6; i++, directory = directory.Parent)
                yield return Path.Combine(directory.FullName, "LocalAssistant");
#endif
        }
        public static string FindModels()
        {
            if (Manifest != null && Manifest.IsInstalled(InstallPath)) return Manifest.InstallDirectory(InstallPath);
            foreach (string path in ModelCandidates()) if (ModelsInstalled(path)) return Path.GetFullPath(path);
            return null;
        }
        public static string FindHost(string modelRoot = null)
        {
            const string executable = "Blacktide.LocalAssistant.exe";
            // Developer runtime updates are versioned so a running assistant never has its binaries overwritten.
            if (modelRoot != null && Manifest != null)
            {
                string versioned = Path.Combine(modelRoot, "hosts", Manifest.version, executable);
                if (File.Exists(versioned)) return versioned;
            }
            if (modelRoot != null && File.Exists(Path.Combine(modelRoot, "host", executable))) return Path.Combine(modelRoot, "host", executable);
            string bundled = Path.Combine(Path.GetDirectoryName(Application.dataPath), "AssistantRuntime", executable);
            if (File.Exists(bundled)) return bundled;
            foreach (string path in ModelCandidates())
                if (File.Exists(Path.Combine(path, "host", executable))) return Path.Combine(path, "host", executable);
            return null;
        }
        public void Download()
        {
            if (IsBusy || !Supported || FindModels() != null) return;
            var package = Manifest; var source = ReadSource(); string root = InstallPath;
            if (!SourceConfigured) { Status = "组件尚未发布，暂时无法下载"; Changed?.Invoke(); return; }
            IsBusy = true; IsCancelling = false; Stage = "preparing"; Status = "正在准备下载…";
            cancellation = new CancellationTokenSource(); var token = cancellation.Token;
            Changed?.Invoke();
            Task.Run(async () =>
            {
                try
                {
                    using (var http = new HttpClient { Timeout = Timeout.InfiniteTimeSpan })
                        await new ContentPackageDownloader(http).Install(package, root, source.baseUrl, Math.Max(0, source.bytesPerSecondLimit),
                            progress => updates.Enqueue(() => ApplyProgress(progress)), token);
                    updates.Enqueue(() => Finish("installed", "组件已安装，可开启助手并保存"));
                }
                catch (OperationCanceledException) { updates.Enqueue(() => Finish("paused", "下载已暂停，随时可以继续")); }
                catch (Exception error)
                {
                    string text = error is HttpRequestException ? "网络连接失败，可继续下载" : error is InvalidDataException ? error.Message
                        : error is IOException ? "安装失败，请检查剩余空间或重试" : error is UnauthorizedAccessException ? "无法写入组件目录，请检查磁盘权限" : "组件下载失败，请重试";
                    updates.Enqueue(() => Finish("error", text));
                }
            });
        }
        public void Cancel()
        {
            if (!IsBusy || IsCancelling) return;
            IsCancelling = true; Status = "正在暂停…"; cancellation.Cancel(); Changed?.Invoke();
        }
        private void ApplyProgress(ContentDownloadProgress value)
        {
            if (stopping) return;
            DownloadedBytes = value.downloadedBytes; BytesPerSecond = value.bytesPerSecond;
            if (!IsCancelling)
            {
                Stage = value.stage;
                Status = value.stage == "verifying" ? "正在校验组件…" : value.stage == "installing" ? "正在安装组件…" : "正在下载";
            }
            Changed?.Invoke();
        }
        private void Finish(string stage, string status)
        {
            if (stopping) return;
            IsBusy = IsCancelling = false; Stage = stage; Status = status; BytesPerSecond = 0;
            cancellation?.Dispose(); cancellation = null;
            if (stage != "installed")
            {
                string keptStatus = Status, keptStage = Stage;
                RestoreProgress(); Status = keptStatus; Stage = keptStage;
            }
            Changed?.Invoke();
        }
        private void Update() { while (updates.TryDequeue(out var update)) update(); }
        private void Stop() { stopping = true; cancellation?.Cancel(); }
        private void OnApplicationQuit() { Stop(); }
        private void OnDestroy() { Stop(); if (instance == this) instance = null; }
        public static string Size(double bytes) => bytes >= 1000000000 ? $"{bytes / 1000000000:0.00} GB" : $"{bytes / 1000000:0.0} MB";
    }
}
