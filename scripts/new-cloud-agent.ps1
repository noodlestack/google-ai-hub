param(
    [Parameter(Mandatory = $true)]
    [string]$ProjectName,
    [ValidateSet("adk", "adk_a2a", "agentic_rag", "langgraph", "adk_live", "adk_java")]
    [string]$Template = "adk",
    [ValidateSet("cloud_run", "agent_engine")]
    [string]$DeploymentTarget = "cloud_run",
    [string]$Region = "us-central1"
)

$ErrorActionPreference = "Stop"
uvx agent-starter-pack create $ProjectName -a $Template -d $DeploymentTarget --region $Region
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
