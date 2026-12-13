# Restore local IVA from GitHub plus the v0.7.0 model release.
# Requirements: PowerShell 7, Docker Desktop (Linux containers), internet.
param(
    [ValidateSet("yolo", "rfdetr")]
    [string]$Model = "rfdetr",
    [switch]$Cpu,
    [switch]$UseLocalWeights
)
$ErrorActionPreference = "Stop"
Set-StrictMode -Version Latest
if ($PSVersionTable.PSVersion.Major -lt 7) {
    throw "PowerShell 7 or newer is required."
}
if ($Cpu -and $Model -ne "yolo") {
    throw "CPU setup supports YOLO only: -Cpu -Model yolo."
}
$root = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
Set-Location $root

function Run-Docker {
    param([string[]]$Commands)
    & docker @Commands
    if ($LASTEXITCODE -ne 0) {
        throw "Docker failed (exit $LASTEXITCODE): $($Commands -join ' ')"
    }
}

if (-not (Get-Command docker -ErrorAction SilentlyContinue)) {
    throw "Install Docker Desktop and start its Linux engine first."
}
Run-Docker -Commands @("info", "--format", "{{.ServerVersion}}")
# Allow retries in this checkout, but never take over another checkout's containers.
$names = @("iva-api", "iva-frontend", "iva-postgres", "iva-grafana",
           "iva-prometheus", "iva-alertmanager", "iva-alert-webhook")
$existing = @(Run-Docker -Commands @("ps", "-a", "--format", "{{.Names}}"))
$conflicts = @()
foreach ($container in $names) {
    if ($existing -contains $container) {
        $owner = Run-Docker -Commands @("inspect", "--format",
            '{{ index .Config.Labels "com.docker.compose.project.working_dir" }}', $container)
        if ($owner -ne $root) { $conflicts += $container }
    }
}
if ($conflicts.Count -gt 0) {
    throw "Existing containers belong to another checkout: $($conflicts -join ', '). See docs/setup-pretrained.md for safe removal without deleting volumes."
}
$name = if ($Model -eq "yolo") { "best.pt" } else { "checkpoint_best_total.pth" }
$relative = if ($Model -eq "yolo") {
    "outputs/training/yolo-penn-fudan/weights/best.pt"
} else {
    "outputs/training/rfdetr-penn-fudan/checkpoint_best_total.pth"
}
$checkpoint = Join-Path $root $relative
New-Item -ItemType Directory -Force (Split-Path $checkpoint -Parent) | Out-Null
if ($UseLocalWeights) {
    if (-not (Test-Path -LiteralPath $checkpoint)) {
        throw "Your locally trained checkpoint does not exist: $checkpoint"
    }
    Write-Host "Using local trained checkpoint (no release checksum applies)."
    Write-Host "Local SHA256: $((Get-FileHash -LiteralPath $checkpoint -Algorithm SHA256).Hash)"
} else {
    Write-Host "Restoring $Model from release v0.7.0"
    $release = "https://github.com/yousfino/intelligent-video-analytics/releases/download/v0.7.0"
    $manifest = Join-Path $root "SHA256SUMS.txt"
    Invoke-WebRequest "$release/SHA256SUMS.txt" -OutFile $manifest
    $expected = @{}
    foreach ($line in (Get-Content -LiteralPath $manifest)) {
        if ($line -notmatch '^([0-9A-Fa-f]{64})\s+\*?(.+?)\s*$') {
            throw "Invalid SHA256SUMS entry: $line"
        }
        $expected[$Matches[2]] = $Matches[1].ToUpperInvariant()
    }
    if (-not $expected.ContainsKey($name)) { throw "Missing checksum for $name" }
    if (-not (Test-Path -LiteralPath $checkpoint)) {
        Invoke-WebRequest "$release/$name" -OutFile $checkpoint
    }
    $actual = (Get-FileHash -LiteralPath $checkpoint -Algorithm SHA256).Hash
    if ($actual -ne $expected[$name]) {
        throw "Release checkpoint SHA-256 mismatch: $checkpoint. If this is a freshly trained model, rerun with -UseLocalWeights. Otherwise remove the file and download again."
    }
    Write-Host "SHA256 verified: $name"
}

function Ensure-Password {
    param([string]$VariableName, [string]$Prompt)
    $value = [Environment]::GetEnvironmentVariable($VariableName)
    if ([string]::IsNullOrWhiteSpace($value)) {
        $value = Read-Host $Prompt -MaskInput
        [Environment]::SetEnvironmentVariable($VariableName, $value, "Process")
    }
}
Ensure-Password -VariableName "POSTGRES_PASSWORD" -Prompt "PostgreSQL password (save securely)"
Ensure-Password -VariableName "GRAFANA_ADMIN_PASSWORD" -Prompt "Grafana password (save securely)"
Ensure-Password -VariableName "IVA_ADMIN_PASSWORD" -Prompt "IVA password (16+ characters)"
if ($env:IVA_ADMIN_PASSWORD.Length -lt 16) {
    throw "IVA_ADMIN_PASSWORD requires at least 16 characters."
}
$env:IVA_AUTH_ENABLED = "true"
$env:ANALYTICS_MODEL = $Model
$files = @("-f", "compose.db.yaml",
           "-f", "compose.monitoring.yaml",
           "-f", "compose.api.yaml",
           "-f", "compose.unified.yaml")
if (-not $Cpu) { $files += @("-f", "compose.gpu.yaml") }
$files += @("-f", "compose.frontend.yaml")
Run-Docker -Commands (@("compose") + $files + @("config", "--quiet"))
Run-Docker -Commands (@("compose") + $files + @("build", "api"))

$inputDir = Join-Path $root "inputs"
New-Item -ItemType Directory -Force $inputDir | Out-Null
$inputVideo = Join-Path $inputDir "test_video.mp4"
if (-not (Test-Path -LiteralPath $inputVideo)) {
    $image = if ($Cpu) { "intelligent-video-analytics:cpu-api" } else {
        "intelligent-video-analytics:gpu-api"
    }
    Run-Docker -Commands @("run", "--rm", "--mount",
        "type=bind,source=$inputDir,target=/video",
        $image, "python", "/app/scripts/generate_demo_video.py",
        "--output", "/video/test_video.mp4")
    Write-Host "Generated a synthetic startup MP4; it contains NO people."
}

Run-Docker -Commands @("compose", "-f", "compose.db.yaml", "up", "-d", "--wait")
Run-Docker -Commands (@("compose") + $files + @("run", "--rm", "--no-deps",
    "api", "python", "-m", "alembic", "upgrade", "head"))
Run-Docker -Commands (@("compose") + $files + @("up", "-d", "--build",
    "--wait", "--wait-timeout", "300"))
$ready = Invoke-RestMethod "http://127.0.0.1:8000/ready" -TimeoutSec 15
if ($ready.status -ne "ready") { throw "API not ready: docker logs iva-api" }
Write-Host "RESTORE COMPLETE: http://localhost:8088"
Write-Host "Grafana: http://localhost:3000"
Write-Host "Start webcam or replace the demo MP4 to see real person detections."
Write-Host "See docs/deployment.md for verification, shutdown, and troubleshooting."
