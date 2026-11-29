param([switch]$Gpu)
$ErrorActionPreference = "Stop"
Set-Location (Join-Path $PSScriptRoot "..")
$composeFiles = @("-f","compose.db.yaml","-f","compose.monitoring.yaml","-f","compose.api.yaml","-f","compose.unified.yaml")
if ($Gpu) { $composeFiles += @("-f","compose.gpu.yaml") }
foreach ($name in @("POSTGRES_PASSWORD","GRAFANA_ADMIN_PASSWORD")) {
    if (-not [Environment]::GetEnvironmentVariable($name)) { throw "$name is not set." }
}
docker compose @composeFiles config --quiet
if ($LASTEXITCODE -ne 0) { throw "Invalid Compose configuration" }
docker compose @composeFiles up -d --build --wait --wait-timeout 300
if ($LASTEXITCODE -ne 0) { throw "Deployment failed" }
docker compose @composeFiles ps
