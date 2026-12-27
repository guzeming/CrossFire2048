using System.Diagnostics;
using System.IO.Compression;
using System.Net;
using System.Net.Http.Headers;
using System.Security.Cryptography;
using OperationBlacktide.Client.Content.Packages;

string parent = Path.GetFullPath(Path.Combine(".build-check", "assistant-download-tests", Guid.NewGuid().ToString("N")));
Directory.CreateDirectory(parent);
byte[] payload = new byte[600000]; new Random(17).NextBytes(payload);
byte[] bytes;
using (var buffer = new MemoryStream())
{
    using (var zip = new ZipArchive(buffer, ZipArchiveMode.Create, true))
    using (var entry = zip.CreateEntry("host/fixture.bin", CompressionLevel.NoCompression).Open()) entry.Write(payload);
    bytes = buffer.ToArray();
}
var package = new ContentPackageManifest { packageId = "ai-voice", version = "1.0.0", platform = "win-x64", archiveFile = "fixture.zip",
    downloadBytes = bytes.Length, installedBytes = payload.Length, sha256 = Convert.ToHexString(SHA256.HashData(bytes)),
    files = new[] { new ContentPackageFile { path = "host/fixture.bin", bytes = payload.Length, sha256 = Convert.ToHexString(SHA256.HashData(payload)) } } };
var handler = new FixtureHandler(bytes); using var http = new HttpClient(handler);
var installer = new ContentPackageDownloader(http);
string root = Path.Combine(parent, "resume"), target = package.ArchivePath(root), partial = target + ".partial";
var samples = new List<ContentDownloadProgress>();
Task<string> Install(string at, CancellationToken token = default, long limit = 0) => installer.Install(package, at, "https://fixture.invalid/", limit, samples.Add, token);
void Check(bool value, string message) { if (!value) throw new Exception(message); }
try
{
    using (var cancellation = new CancellationTokenSource())
    {
        handler.Interrupt = cancellation;
        try { await Install(root, cancellation.Token); throw new Exception("Pause ignored"); } catch (OperationCanceledException) { }
        Check(File.Exists(partial) && new FileInfo(partial).Length > 0 && !package.IsInstalled(root), "Pause lost data or exposed an incomplete component");
    }
    long offset = new FileInfo(partial).Length;
    handler.Interrupt = null;
    string installed = await Install(root);
    Check(handler.LastOffset == offset && File.ReadAllBytes(Path.Combine(installed, "host/fixture.bin")).SequenceEqual(payload), "Range resume or extraction corrupted component");
    Check(package.IsInstalled(root) && samples.Any(p => p.stage == "verifying") && samples.Any(p => p.stage == "installing"), "Install marker/stages missing");
    int requests = handler.Requests; await Install(root); Check(handler.Requests == requests, "Installed package triggered network");
    string previous = installed; package.version = "1.0.1"; await Install(root);
    Check(Directory.Exists(previous) && package.IsInstalled(root), "Version switch modified previous install");
    Check(!File.Exists(package.ArchivePath(root)), "Successful install retained a second archive copy");
    root = Path.Combine(parent, "ignored-range"); target = package.ArchivePath(root); partial = target + ".partial";
    Directory.CreateDirectory(Path.GetDirectoryName(partial)!); File.WriteAllBytes(partial, bytes.Take(500).ToArray()); handler.IgnoreRange = true;
    installed = await Install(root); Check(File.ReadAllBytes(Path.Combine(installed, "host/fixture.bin")).SequenceEqual(payload), "Ignored Range appended duplicate bytes");
    root = Path.Combine(parent, "corrupt"); handler.IgnoreRange = false; handler.Corrupt = true;
    try { await Install(root); throw new Exception("Corrupt archive accepted"); } catch (InvalidDataException) { }
    Check(!package.IsInstalled(root) && !File.Exists(package.ArchivePath(root)), "Bad hash became installed or cached as valid");
    handler.Corrupt = false; handler.Error = true;
    root = Path.Combine(parent, "network"); partial = package.ArchivePath(root) + ".partial";
    Directory.CreateDirectory(Path.GetDirectoryName(partial)!); File.WriteAllBytes(partial, bytes.Take(200).ToArray());
    try { await Install(root); throw new Exception("HTTP failure ignored"); } catch (HttpRequestException) { }
    Check(new FileInfo(partial).Length == 200 && !package.IsInstalled(root), "Network failure lost resumable file"); handler.Error = false;
    package.files[0].path = "../escape.bin";
    try { package.Validate(); throw new Exception("Unsafe path accepted"); } catch (InvalidDataException) { }
    package.files[0].path = "host/fixture.bin";
    string correctHash = package.files[0].sha256; package.files[0].sha256 = new string('0', 64);
    root = Path.Combine(parent, "file-hash");
    try { await Install(root); throw new Exception("Bad file checksum accepted"); } catch (InvalidDataException) { }
    Check(!package.IsInstalled(root), "Partial install visible after file checksum failure"); package.files[0].sha256 = correctHash;
    try { package.DownloadUri(""); throw new Exception("Unconfigured endpoint accepted"); } catch (InvalidDataException) { }
    var watch = Stopwatch.StartNew(); await Install(Path.Combine(parent, "throttled"), limit: 1500000);
    Check(watch.Elapsed.TotalSeconds >= .35 && samples.Any(p => p.bytesPerSecond > 0), "Background limit/speed reporting missing");
    Check(samples.All(p => p.downloadedBytes <= p.totalBytes), "Progress exceeds known package size");
    Console.WriteLine("COMPONENT_DOWNLOAD_TESTS_PASS: pause, Range resume, cache, ignored Range, archive/file hashes, network failure, safe paths, version isolation, configured source, bandwidth limit, real byte progress.");
}
finally { Directory.Delete(parent, true); }

sealed class FixtureHandler(byte[] bytes) : HttpMessageHandler
{
    public int Requests; public long LastOffset;
    public bool IgnoreRange, Corrupt, Error; public CancellationTokenSource? Interrupt;
    protected override Task<HttpResponseMessage> SendAsync(HttpRequestMessage request, CancellationToken token)
    {
        Requests++; LastOffset = request.Headers.Range?.Ranges.First().From ?? 0;
        if (Error) return Task.FromResult(new HttpResponseMessage(HttpStatusCode.ServiceUnavailable));
        int start = IgnoreRange ? 0 : (int)LastOffset;
        byte[] data = bytes.Skip(start).ToArray(); if (Corrupt) data[0] ^= 255;
        var response = new HttpResponseMessage(start == 0 ? HttpStatusCode.OK : HttpStatusCode.PartialContent)
        { Content = new StreamContent(new InterruptStream(data, Interrupt)) };
        if (start > 0) response.Content.Headers.ContentRange = new ContentRangeHeaderValue(start, bytes.Length - 1, bytes.Length);
        return Task.FromResult(response);
    }
}
sealed class InterruptStream(byte[] bytes, CancellationTokenSource? cancellation) : MemoryStream(bytes)
{
    private int reads;
    public override Task<int> ReadAsync(byte[] buffer, int offset, int count, CancellationToken token)
    { if (++reads == 2 && cancellation != null) cancellation.Cancel(); return base.ReadAsync(buffer, offset, count, token); }
}
