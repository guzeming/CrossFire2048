param([string]$Version = '1.2.0', [string]$Source = '', [string]$Output = '')
$ErrorActionPreference = 'Stop'
$projectRoot = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '../..'))
if ($Version -notmatch '^[0-9]+\.[0-9]+\.[0-9]+([.-][a-zA-Z0-9-]+)?$') { throw 'Use a version such as 1.0.0 or 1.0.1-beta1.' }
if (!$Source) { $Source = Join-Path $projectRoot 'LocalAssistant' }
if (!$Output) { $Output = Join-Path $projectRoot ('Builds/OptionalContent/ai-voice/' + $Version) }
$Source = [IO.Path]::GetFullPath($Source)
$Output = [IO.Path]::GetFullPath($Output)
$runtimeOutput = Join-Path $Source ('hosts/' + $Version)
& dotnet publish (Join-Path $PSScriptRoot 'Blacktide.LocalAssistant.csproj') -c Release -r win-x64 --self-contained true -o $runtimeOutput --nologo
if ($LASTEXITCODE -ne 0) { throw 'Assistant runtime build failed.' }
& (Join-Path $runtimeOutput 'Blacktide.LocalAssistant.exe') --pack $Source $Output $Version $runtimeOutput
if ($LASTEXITCODE -ne 0) { throw 'Component packaging failed.' }
Copy-Item -LiteralPath (Join-Path $Output 'manifest.json') -Destination (Join-Path $projectRoot 'Assets/Resources/Config/AssistantPackage.json') -Force
Write-Output ('COMPONENT_MANIFEST_INSTALLED: ' + (Join-Path $projectRoot 'Assets/Resources/Config/AssistantPackage.json'))
