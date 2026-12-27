#nullable disable
using System;
using System.Collections.Generic;
using System.IO;
using System.Text.RegularExpressions;

namespace OperationBlacktide.Client.Content.Packages
{
    [Serializable]
    public sealed class ContentPackageFile
    {
        public string path, sha256;
        public long bytes;
    }

    /// <summary>The game ships this small, pinned manifest; the payload lives on the publisher's download server.</summary>
    [Serializable]
    public sealed class ContentPackageManifest
    {
        public int schemaVersion = 1;
        public string packageId, displayName, version, platform, archiveFile, sha256;
        public long downloadBytes, installedBytes;
        public ContentPackageFile[] files;

        public void Validate()
        {
            if (schemaVersion != 1 || !Identifier(packageId) || !Identifier(version) || platform != "win-x64" ||
                string.IsNullOrEmpty(archiveFile) || Path.GetFileName(archiveFile) != archiveFile || archiveFile.Contains("\\") ||
                !archiveFile.EndsWith(".zip", StringComparison.OrdinalIgnoreCase) || !Hash(sha256) || downloadBytes <= 0 ||
                files == null || files.Length == 0 || files.Length > 10000) throw new InvalidDataException("组件清单无效");
            var seen = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
            long size = 0;
            foreach (var file in files)
            {
                if (file == null || !SafePath(file.path) || file.bytes < 0 || !Hash(file.sha256) || !seen.Add(file.path))
                    throw new InvalidDataException("组件文件清单无效");
                size = checked(size + file.bytes);
            }
            if (size != installedBytes) throw new InvalidDataException("组件大小与清单不符");
        }
        public string InstallDirectory(string root) => Path.Combine(root, packageId, version + "-" + sha256.Substring(0, 16));
        public string ArchivePath(string root) => Path.Combine(root, "downloads", sha256 + ".zip");
        public bool IsInstalled(string root)
        {
            try
            {
                string directory = InstallDirectory(root);
                if (!File.Exists(Path.Combine(directory, ".complete")) || File.ReadAllText(Path.Combine(directory, ".complete")) != sha256) return false;
                foreach (var file in files)
                    if (!File.Exists(Path.Combine(directory, file.path)) || new FileInfo(Path.Combine(directory, file.path)).Length != file.bytes) return false;
                return true;
            }
            catch (IOException) { return false; }
            catch (UnauthorizedAccessException) { return false; }
        }
        public static bool SafePath(string path)
        {
            if (string.IsNullOrWhiteSpace(path) || path.StartsWith("/") || path.Contains("\\") || path.Contains(":")) return false;
            foreach (string part in path.Split('/'))
            {
                if (part.Length == 0 || part == "." || part == ".." || part.EndsWith(".") || part.EndsWith(" ") || part.IndexOfAny(new[] { '<', '>', '"', '|', '?', '*' }) >= 0) return false;
                if (Regex.IsMatch(part, @"^(CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9])($|\.)", RegexOptions.IgnoreCase)) return false;
            }
            return true;
        }
        private static bool Identifier(string value) => value != null && Regex.IsMatch(value, @"^[a-zA-Z0-9][a-zA-Z0-9._-]{0,63}$") && !value.Contains("..");
        private static bool Hash(string value) => value != null && Regex.IsMatch(value, "^[a-fA-F0-9]{64}$");
        public Uri DownloadUri(string baseUrl)
        {
            if (!Uri.TryCreate(baseUrl.TrimEnd('/') + "/", UriKind.Absolute, out var uri) ||
                (uri.Scheme != "https" && !(uri.Scheme == "http" && uri.IsLoopback)) || !string.IsNullOrEmpty(uri.UserInfo) ||
                !string.IsNullOrEmpty(uri.Query) || !string.IsNullOrEmpty(uri.Fragment)) throw new InvalidDataException("尚未配置有效的组件下载地址");
            return new Uri(uri, Uri.EscapeDataString(archiveFile));
        }
    }

    public sealed class ContentDownloadProgress
    {
        public string stage;
        public long downloadedBytes, totalBytes;
        public double bytesPerSecond;
        public float Fraction => totalBytes > 0 ? (float)downloadedBytes / totalBytes : 0;
    }
}
