$ErrorActionPreference = "Stop"
$RepoRoot = (Resolve-Path (Split-Path -Parent $PSScriptRoot)).Path
$SourcePlugin = Join-Path $RepoRoot "plugin\google-ai-stack"
$TargetPlugin = Join-Path $HOME ".gemini\config\plugins\google-ai-stack"

if (-not (Test-Path $SourcePlugin)) {
    throw "Plugin source not found at $SourcePlugin"
}

New-Item -ItemType Directory -Force -Path (Split-Path -Parent $TargetPlugin) | Out-Null
if (Test-Path $TargetPlugin) {
    Remove-Item -Path $TargetPlugin -Recurse -Force
}
Copy-Item -Path $SourcePlugin -Destination $TargetPlugin -Recurse -Force

Get-ChildItem -Path $TargetPlugin -Recurse -Filter "*.md" | ForEach-Object {
    $content = Get-Content -Path $_.FullName -Raw -Encoding UTF8
    $updated = $content.Replace("__GOOGLE_AI_HUB_PATH__", $RepoRoot)
    Set-Content -Path $_.FullName -Value $updated -Encoding UTF8 -NoNewline
}

Write-Host "Installed google-ai-stack plugin to $TargetPlugin"
Write-Host "Configured hub path: $RepoRoot"
