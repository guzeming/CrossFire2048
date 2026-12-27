param([ValidateSet('Open', 'Start', 'Stop')][string]$Target = 'Open')
$ErrorActionPreference = 'Stop'
$root = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '../..')).TrimEnd([IO.Path]::DirectorySeparatorChar)
$url = 'http://127.0.0.1:8094'
$executable = Join-Path $PSScriptRoot 'bin/Release/net8.0/GameConfigEditor.exe'
$state = Join-Path $root 'UserSettings/config-editor-process.json'

function Get-ConfigHealth {
    try { Invoke-RestMethod -Uri ($url + '/api/health') -TimeoutSec 1 -UseBasicParsing }
    catch { return $null }
}
function Test-ConfigHealth($Health) {
    return $null -ne $Health -and $Health.service -eq 'Blacktide.GameConfigEditor' -and $Health.projectRoot -is [string] -and
        [string]::Equals($Health.projectRoot.TrimEnd([IO.Path]::DirectorySeparatorChar), $root, [StringComparison]::OrdinalIgnoreCase)
}
function Get-ManagedConfigProcess {
    if (!(Test-Path -LiteralPath $state)) { return $null }
    $record = Get-Content -LiteralPath $state -Raw | ConvertFrom-Json
    $process = Get-Process -Id $record.Id -ErrorAction SilentlyContinue
    if ($null -ne $process -and $record.Path -eq $executable -and $process.Path -eq $executable -and
        $process.StartTime.ToUniversalTime().Ticks -eq $record.Started) { return $process }
    if ($null -ne $process) { $process.Dispose() }
    return $null
}

$mutex = New-Object Threading.Mutex($false, 'Local\BlacktideConfigEditor-8094')
$locked = $false
try {
    try { $locked = $mutex.WaitOne(0) } catch [Threading.AbandonedMutexException] { $locked = $true }
    if (!$locked) { throw '配置服务正在启动或停止，请稍后再试。' }
    if ($Target -eq 'Stop') {
        $managed = Get-ManagedConfigProcess
        if ($null -eq $managed) { Write-Output '没有由启动面板管理的配置服务。手动启动的服务请在原终端退出。' }
        else {
            try {
                $managed.Kill()
                if (!$managed.WaitForExit(5000)) { throw '配置服务尚未退出，请稍后重试。' }
                Write-Output '配置服务已停止。'
            } finally { $managed.Dispose() }
        }
        if (Test-Path -LiteralPath $state) { Remove-Item -LiteralPath $state }
        Write-Output '[进度] 99 配置服务停止操作完成'
        return
    }

    Write-Output '[进度] 5 检查网页配置服务'
    $health = Get-ConfigHealth
    if (Test-ConfigHealth $health) { Write-Output "配置工作台已运行，复用当前服务：$url" }
    else {
        if ([Net.NetworkInformation.IPGlobalProperties]::GetIPGlobalProperties().GetActiveTcpListeners() | Where-Object { $_.Port -eq 8094 }) {
            throw '端口 8094 已被其他服务、旧版配置工具或另一份工程占用。请先关闭对应服务，再打开网页配置。'
        }
        $managed = Get-ManagedConfigProcess
        if ($null -ne $managed) {
            $managed.Dispose()
            throw '配置服务进程仍在运行但未就绪，请先点击“停止配置服务”，再重新打开。'
        }
        if (!(Get-Command dotnet -ErrorAction SilentlyContinue)) { throw '构建配置工具需要 .NET 8 SDK。' }
        Write-Output '[进度] 10 编译网页配置工具'
        dotnet build (Join-Path $PSScriptRoot 'GameConfigEditor.csproj') -c Release --nologo
        if ($LASTEXITCODE -ne 0) { throw '配置工具编译失败，请查看上方输出。' }
        $logs = Join-Path $root 'Logs/GameConfigEditor'
        New-Item -ItemType Directory -Path $logs, (Split-Path -Parent $state) -Force | Out-Null
        $stamp = Get-Date -Format 'yyyyMMdd-HHmmss-fff'
        $stdout = Join-Path $logs ($stamp + '-output.log')
        $stderr = Join-Path $logs ($stamp + '-error.log')
        $arguments = @('--contentRoot', ('"' + $PSScriptRoot + '"'), '--project-root', ('"' + $root + '"'), '--port', '8094')
        Write-Output '[进度] 70 启动配置服务，等待网页就绪'
        $process = Start-Process -FilePath $executable -ArgumentList $arguments -WorkingDirectory $PSScriptRoot -WindowStyle Hidden -PassThru -RedirectStandardOutput $stdout -RedirectStandardError $stderr
        try {
            $clock = [Diagnostics.Stopwatch]::StartNew()
            do {
                if ($process.HasExited) { throw "配置服务启动失败。日志：$stderr" }
                $health = Get-ConfigHealth
                if ((Test-ConfigHealth $health) -and $health.processId -eq $process.Id) { break }
                if ($clock.Elapsed.TotalSeconds -ge 20) { throw "配置服务启动超时。日志：$stdout" }
                Start-Sleep -Milliseconds 150
            } while ($true)
            @{ Id = $process.Id; Started = $process.StartTime.ToUniversalTime().Ticks; Path = $executable } |
                ConvertTo-Json | Set-Content -LiteralPath $state -Encoding UTF8
            Write-Output "配置服务已就绪：$url；日志：$logs"
        }
        catch { if (!$process.HasExited) { $process.Kill(); [void]$process.WaitForExit(5000) }; throw }
        finally { $process.Dispose() }
    }
    if ($Target -eq 'Open') {
        # The user requested an interactive browser; the service itself stays hidden.
        Start-Process -FilePath $url | Out-Null
        Write-Output "已打开网页配置：$url"
    }
    Write-Output '[进度] 99 网页配置已就绪'
}
finally { if ($locked) { $mutex.ReleaseMutex() }; $mutex.Dispose() }
