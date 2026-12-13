$ErrorActionPreference = "Stop"
Set-Location (Join-Path $PSScriptRoot "..")
function Check($condition, $message) {
    if (-not $condition) { throw $message }
    Write-Host "PASS: $message"
}
$ready = Invoke-RestMethod http://localhost:8000/ready -TimeoutSec 15
Check ($ready.status -eq "ready") "API readiness"
$db = Invoke-RestMethod http://localhost:8000/database/health -TimeoutSec 15
Check ($db.enabled -and $db.healthy) "Database writer health"
$null = Invoke-WebRequest http://localhost:9093/-/ready -UseBasicParsing -TimeoutSec 10
$null = Invoke-WebRequest http://localhost:3000/api/health -UseBasicParsing -TimeoutSec 10
$targets = (Invoke-RestMethod http://localhost:9090/api/v1/targets).data.activeTargets
foreach ($job in @("video-analytics","alertmanager")) {
    Check (@($targets | Where-Object { $_.labels.job -eq $job -and $_.health -eq "up" }).Count -gt 0) "$job scrape target"
}
$rules = @((Invoke-RestMethod "http://localhost:9090/api/v1/rules?type=alert").data.groups | ForEach-Object { $_.rules })
Check ($rules.Count -eq 8) "Eight alert rules loaded"
Check (@($rules | Where-Object { $_.health -ne "ok" }).Count -eq 0) "Rule evaluation health"
$managers = (Invoke-RestMethod http://localhost:9090/api/v1/alertmanagers).data.activeAlertmanagers
Check (@($managers).Count -gt 0) "Alertmanager discovery"
$auth = Invoke-RestMethod http://localhost:8000/auth/session -TimeoutSec 10
$statusArgs = @{}
if ($auth.enabled) {
    if (-not $env:IVA_ADMIN_PASSWORD) {
        $env:IVA_ADMIN_PASSWORD = Read-Host "IVA operator password" -MaskInput
    }
    $body = @{password=$env:IVA_ADMIN_PASSWORD} | ConvertTo-Json
    $null = Invoke-RestMethod http://localhost:8000/auth/login -Method Post -ContentType "application/json" -Body $body -SessionVariable iva -TimeoutSec 10
    $statusArgs["WebSession"] = $iva
}
$before = (Invoke-RestMethod http://localhost:8000/status @statusArgs).frames_processed
Start-Sleep -Seconds 5
$after = (Invoke-RestMethod http://localhost:8000/status @statusArgs).frames_processed
Check ($after -gt $before) "Inference frame progress"
$rules | Select-Object name,state,health | Format-Table
