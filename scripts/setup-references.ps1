param(
    [string]$RefsDir = (Join-Path (Split-Path -Parent $PSScriptRoot) "references")
)

$ErrorActionPreference = "Stop"
New-Item -ItemType Directory -Force -Path $RefsDir | Out-Null

$CookbookDir = Join-Path $RefsDir "cookbook"
if (-not (Test-Path $CookbookDir)) {
    Write-Host "Shallow-cloning google-gemini/cookbook ..."
    git clone --depth 1 https://github.com/google-gemini/cookbook.git $CookbookDir
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
} else {
    Write-Host "cookbook already present at $CookbookDir"
}

$GenAiDir = Join-Path $RefsDir "generative-ai"
if (-not (Test-Path $GenAiDir)) {
    Write-Host "Shallow-cloning GoogleCloudPlatform/generative-ai ..."
    git clone --depth 1 https://github.com/GoogleCloudPlatform/generative-ai.git $GenAiDir
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
} else {
    Write-Host "generative-ai already present at $GenAiDir"
}
