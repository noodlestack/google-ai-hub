param(
    [string]$TargetDir = (Join-Path (Split-Path -Parent $PSScriptRoot) "apps\langgraph-research")
)

$ErrorActionPreference = "Stop"
$RepoRoot = Split-Path -Parent $PSScriptRoot
$RootEnv = Join-Path $RepoRoot ".env"

if (-not (Test-Path $TargetDir)) {
    Write-Host "Cloning gemini-fullstack-langgraph-quickstart into $TargetDir ..."
    git clone --depth 1 https://github.com/google-gemini/gemini-fullstack-langgraph-quickstart.git $TargetDir
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
} else {
    Write-Host "Already cloned at $TargetDir"
}

$BackendEnv = Join-Path $TargetDir "backend\.env"
if ((Test-Path $RootEnv) -and -not (Test-Path $BackendEnv)) {
    $keyLine = Get-Content $RootEnv | Where-Object { $_ -match "^GEMINI_API_KEY=" } | Select-Object -First 1
    if ($keyLine) {
        New-Item -ItemType Directory -Force -Path (Split-Path -Parent $BackendEnv) | Out-Null
        Set-Content -Path $BackendEnv -Value $keyLine -Encoding UTF8
        Write-Host "Copied GEMINI_API_KEY into $BackendEnv"
    }
}

Write-Host ""
Write-Host "Next steps to run LangGraph Research UI:"
Write-Host "  1. Ensure backend\.env has GEMINI_API_KEY set"
Write-Host "  2. Backend: cd $TargetDir\backend ; uv sync ; langgraph dev"
Write-Host "  3. Frontend: cd $TargetDir\frontend ; npm install ; npm run dev"
