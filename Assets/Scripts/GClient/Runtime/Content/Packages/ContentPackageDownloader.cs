#nullable disable
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.IO.Compression;
using System.Net;
using System.Net.Http;
using System.Net.Http.Headers;
using System.Security.Cryptography;
using System.Threading;
using System.Threading.Tasks;

namespace OperationBlacktide.Client.Content.Packages
{
    /// <summary>Engine-independent streaming download/install. Invoke on a worker; progress is immutable per callback.</summary>
    public sealed class ContentPackageDownloader
    {
        private readonly HttpClient http;
        public ContentPackageDownloader(HttpClient http) { this.http = http; }

        public async Task<string> Install(ContentPackageManifest manifest, string root, string baseUrl, long speedLimit,
            Action<ContentDownloadProgress> progress, CancellationToken token)
        {
            manifest.Validate();
            Uri uri = manifest.DownloadUri(baseUrl);
            root = Path.GetFullPath(root); Directory.CreateDirectory(root);
            string archive = manifest.ArchivePath(root), installed = manifest.InstallDirectory(root);
            // The lock and versioned staging directory keep incomplete files out of the active package.
            using (var installLock = new FileStream(Path.Combine(root, manifest.packageId + ".lock"), FileMode.OpenOrCreate, FileAccess.Write, FileShare.None))
            {
                if (manifest.IsInstalled(root)) return installed;
                long cached = File.Exists(archive) ? new FileInfo(archive).Length : File.Exists(archive + ".partial") ? new FileInfo(archive + ".partial").Length : 0;
                long required = Math.Max(0, manifest.downloadBytes - cached) + manifest.installedBytes + 64L * 1024 * 1024;
                if (new DriveInfo(Path.GetPathRoot(root)).AvailableFreeSpace < required) throw new IOException("组件安装空间不足");
                await Download(manifest, root, uri, speedLimit, progress, token);
                Report(progress, "verifying", manifest.downloadBytes, manifest.downloadBytes);
                if (!await Valid(archive, manifest.downloadBytes, manifest.sha256, token))
                { File.Delete(archive); throw new InvalidDataException("组件包校验失败，请重新下载"); }
                string staging = installed + ".staging-" + Guid.NewGuid().ToString("N");
                Directory.CreateDirectory(staging);
                try
                {
                    Report(progress, "installing", manifest.downloadBytes, manifest.downloadBytes);
                    await Extract(manifest, archive, staging, token);
                    token.ThrowIfCancellationRequested();
                    File.WriteAllText(Path.Combine(staging, ".complete"), manifest.sha256);
                    // Never replace a currently installed version. An incomplete same-version directory is retained for diagnosis.
                    if (Directory.Exists(installed)) Directory.Move(installed, installed + ".incomplete-" + Guid.NewGuid().ToString("N"));
                    Directory.Move(staging, installed);
                    // The archive is only a resumable transfer cache, not a second permanent copy of the component.
                    try { File.Delete(archive); } catch (IOException) { } catch (UnauthorizedAccessException) { }
                    Report(progress, "installed", manifest.downloadBytes, manifest.downloadBytes);
                    return installed;
                }
                finally
                {
                    // This uniquely named directory was created by this invocation, never supplied by the player.
                    if (Directory.Exists(staging)) { try { Directory.Delete(staging, true); } catch (IOException) { } }
                }
            }
        }

        public async Task Download(ContentPackageManifest manifest, string root, Uri uri, long speedLimit,
            Action<ContentDownloadProgress> progress, CancellationToken token)
        {
            string path = manifest.ArchivePath(root), partial = path + ".partial";
            Directory.CreateDirectory(Path.GetDirectoryName(path));
            if (File.Exists(path) && new FileInfo(path).Length == manifest.downloadBytes)
            { Report(progress, "verifying", manifest.downloadBytes, manifest.downloadBytes); return; }
            long offset = File.Exists(partial) ? new FileInfo(partial).Length : 0;
            if (offset == manifest.downloadBytes)
            { MoveArchive(partial, path); Report(progress, "verifying", offset, manifest.downloadBytes); return; }
            if (offset > manifest.downloadBytes) { File.Delete(partial); offset = 0; }
            using (var request = new HttpRequestMessage(HttpMethod.Get, uri))
            using (var timeout = CancellationTokenSource.CreateLinkedTokenSource(token))
            {
                if (offset > 0) request.Headers.Range = new RangeHeaderValue(offset, null);
                timeout.CancelAfter(TimeSpan.FromSeconds(45));
                HttpResponseMessage response;
                try { response = await http.SendAsync(request, HttpCompletionOption.ResponseHeadersRead, timeout.Token); }
                catch (OperationCanceledException) when (!token.IsCancellationRequested) { throw new HttpRequestException("下载连接超时"); }
                using (response)
                {
                    response.EnsureSuccessStatusCode();
                    bool resume = offset > 0 && response.StatusCode == HttpStatusCode.PartialContent;
                    if (response.StatusCode == HttpStatusCode.PartialContent && response.Content.Headers.ContentRange?.From != offset)
                        throw new InvalidDataException("下载断点响应无效，请重试");
                    if (!resume) offset = 0;
                    using (var output = new FileStream(partial, resume ? FileMode.Append : FileMode.Create, FileAccess.Write, FileShare.Read, 131072, true))
                    using (var input = await response.Content.ReadAsStreamAsync())
                    {
                        var buffer = new byte[131072]; var elapsed = Stopwatch.StartNew(); var reportWatch = Stopwatch.StartNew();
                        long startingOffset = offset, lastOffset = offset;
                        Report(progress, "downloading", offset, manifest.downloadBytes);
                        while (true)
                        {
                            int count;
                            using (var readTimeout = CancellationTokenSource.CreateLinkedTokenSource(token))
                            {
                                readTimeout.CancelAfter(TimeSpan.FromSeconds(45));
                                try { count = await input.ReadAsync(buffer, 0, buffer.Length, readTimeout.Token); }
                                catch (OperationCanceledException) when (!token.IsCancellationRequested) { throw new HttpRequestException("下载连接中断"); }
                            }
                            if (count == 0) break;
                            if (offset + count > manifest.downloadBytes) throw new InvalidDataException("组件包大小与清单不符");
                            await output.WriteAsync(buffer, 0, count, token); offset += count;
                            if (speedLimit > 0)
                            {
                                double wait = (offset - startingOffset) * 1000.0 / speedLimit - elapsed.Elapsed.TotalMilliseconds;
                                if (wait > 1) await Task.Delay((int)Math.Min(wait, int.MaxValue), token);
                            }
                            if (reportWatch.ElapsedMilliseconds >= 250)
                            {
                                Report(progress, "downloading", offset, manifest.downloadBytes, (offset - lastOffset) / reportWatch.Elapsed.TotalSeconds);
                                lastOffset = offset; reportWatch.Restart();
                            }
                        }
                    }
                }
            }
            if (offset != manifest.downloadBytes) throw new HttpRequestException("组件包尚未下载完整，请继续下载");
            token.ThrowIfCancellationRequested();
            MoveArchive(partial, path);
            Report(progress, "verifying", offset, manifest.downloadBytes);
        }

        private static async Task Extract(ContentPackageManifest manifest, string path, string staging, CancellationToken token)
        {
            var expected = new Dictionary<string, ContentPackageFile>(StringComparer.OrdinalIgnoreCase);
            foreach (var file in manifest.files) expected.Add(file.path, file);
            using (var archive = ZipFile.OpenRead(path))
            {
                foreach (var entry in archive.Entries)
                {
                    token.ThrowIfCancellationRequested();
                    if (!ContentPackageManifest.SafePath(entry.FullName) || !expected.TryGetValue(entry.FullName, out var file) ||
                        entry.Length != file.bytes || ((entry.ExternalAttributes >> 16) & 0xF000) == 0xA000)
                        throw new InvalidDataException("组件包文件与清单不符");
                    string target = Path.Combine(staging, entry.FullName);
                    Directory.CreateDirectory(Path.GetDirectoryName(target));
                    using (var input = entry.Open())
                    using (var output = new FileStream(target, FileMode.CreateNew, FileAccess.Write, FileShare.None, 131072, true))
                        await input.CopyToAsync(output, 131072, token);
                    if (!await Valid(target, file.bytes, file.sha256, token)) throw new InvalidDataException("组件文件校验失败，请重新下载");
                    expected.Remove(entry.FullName);
                }
            }
            if (expected.Count != 0) throw new InvalidDataException("组件包缺少文件");
        }
        private static void MoveArchive(string source, string target)
        { if (File.Exists(target)) File.Delete(target); File.Move(source, target); }
        private static void Report(Action<ContentDownloadProgress> progress, string stage, long downloaded, long total, double speed = 0)
        { progress?.Invoke(new ContentDownloadProgress { stage = stage, downloadedBytes = downloaded, totalBytes = total, bytesPerSecond = speed }); }
        public static async Task<bool> Valid(string path, long length, string hash, CancellationToken token)
        {
            if (!File.Exists(path) || new FileInfo(path).Length != length) return false;
            using (var stream = new FileStream(path, FileMode.Open, FileAccess.Read, FileShare.Read, 131072, true))
            using (var sha = IncrementalHash.CreateHash(HashAlgorithmName.SHA256))
            {
                var buffer = new byte[131072]; int count;
                while ((count = await stream.ReadAsync(buffer, 0, buffer.Length, token)) > 0) sha.AppendData(buffer, 0, count);
                return BitConverter.ToString(sha.GetHashAndReset()).Replace("-", "").Equals(hash, StringComparison.OrdinalIgnoreCase);
            }
        }
    }
}
