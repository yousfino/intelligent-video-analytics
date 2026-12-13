# Local deployment and verification (Windows / PowerShell 7)

This application is a **single-host, localhost-only prototype**, not a publicly hardened security service. Start Docker Desktop in Linux-container mode. For restoration from a blank laptop, follow [pretrained setup](setup-pretrained.md) first.

## Recommended: automatic first-time setup

```powershell
git clone https://github.com/yousfino/intelligent-video-analytics.git
cd intelligent-video-analytics
pwsh -NoProfile -ExecutionPolicy Bypass -File .\scripts\bootstrap.ps1 -Model rfdetr
```

The bootstrap script handles release weights and SHA-256 verification, credential prompts, first-time database schema migration, Docker image builds, synthetic startup MP4, launching and readiness. Use `-Model yolo -Cpu` for CPU-only operation or `-Model yolo` for YOLO with GPU. If **you just trained your own model**, use `-UseLocalWeights` to retain its newly generated checkpoint rather than verifying against the original release.

The script needs to run in a Windows PowerShell 7 terminal with Git, Docker Desktop and (for GPU mode) a compatible NVIDIA driver. It does not require host Python, a local dataset, or a manually downloaded sample video.

## Manual first-time procedure (optional)

If you prefer individual commands, download and verify model weights per [pretrained setup](setup-pretrained.md). Put an MP4 at `inputs/test_video.mp4`; alternatively let the bootstrap script generate a synthetic placeholder.

Set passwords and model **in the current PowerShell window**, keeping passwords out of source files:

```powershell
$env:POSTGRES_PASSWORD = Read-Host "PostgreSQL password" -MaskInput
$env:GRAFANA_ADMIN_PASSWORD = Read-Host "Grafana password" -MaskInput
$env:IVA_ADMIN_PASSWORD = Read-Host "IVA operator password (16+ chars)" -MaskInput
$env:IVA_AUTH_ENABLED = "true"
$env:ANALYTICS_MODEL = "rfdetr"
$files = @("-f","compose.db.yaml","-f","compose.monitoring.yaml","-f","compose.api.yaml","-f","compose.unified.yaml","-f","compose.gpu.yaml","-f","compose.frontend.yaml")
docker compose @files config --quiet
docker compose @files build api
docker compose -f compose.db.yaml up -d --wait
docker compose @files run --rm --no-deps api python -m alembic upgrade head
docker compose @files up -d --build --wait --wait-timeout 300
docker compose @files ps
```

The API Docker image includes `alembic.ini` and `migrations/`. No local Python installation is needed for this procedure. The first-run schema revision is `f32043a41a14`. **Apply migration before starting the API**. For CPU-only YOLO, select `ANALYTICS_MODEL=yolo` and omit the `compose.gpu.yaml` pair from `$files`. Never use `down -v` or `--remove-orphans` during normal maintenance.

## Access services

| Service | Local address |
|---|---|
| Authenticated surveillance UI | http://localhost:8088 |
| Readiness | http://localhost:8000/ready |
| Grafana (admin login) | http://localhost:3000 |
| Prometheus | http://localhost:9090 |
| Alertmanager | http://localhost:9093 |

The synthetic startup video is generated from geometric shapes. It is **not a person-detection test**. To demonstrate actual detections, use Live monitoring → Start webcam or submit a consented MP4 video. In Restricted zone draw and save a polygon; step inside, inspect WebSocket alerts, recent intrusion events and their evidence. In Video analysis upload a video and inspect the job history.

## Verification

First check container health and database readiness:

```powershell
docker compose @files ps
Invoke-RestMethod http://localhost:8000/ready
Invoke-RestMethod http://localhost:8000/database/health
```

An optional automated validation script now supports authenticated deployments:

```powershell
.\scripts\verify_stack.ps1
```

It asks for the IVA password if the environment variable is absent. It checks health, Prometheus targets, eight alerting rules and inference frame progress. The full application can return HTTP 401 to unauthenticated requests; that is expected.

If you want to inspect the API with a PowerShell session:

```powershell
$env:IVA_ADMIN_PASSWORD = Read-Host "IVA operator password" -MaskInput
$body = @{ password = $env:IVA_ADMIN_PASSWORD } | ConvertTo-Json
Invoke-RestMethod http://localhost:8000/auth/login -Method Post -ContentType application/json -Body $body -SessionVariable iva | Out-Null
Invoke-RestMethod http://localhost:8000/status -WebSession $iva
Invoke-RestMethod http://localhost:8000/auth/logout -Method Post -WebSession $iva
```

## Recorded restoration acceptance

On 2026-12-13, the developer restored RF-DETR from a fresh source clone and a new PostgreSQL volume on Windows with PowerShell 7.7.1 and Docker Engine 29.1.3. The release checksum, synthetic video, migration, locked frontend build, all seven container health checks and API readiness passed. The developer also confirmed authentication, webcam person detection, restricted-zone detection, uploaded video analysis and monitoring. Docker build layers were reused. A fully uncached installation, YOLO restoration and retraining were not independently validated. The later container preflight change requires a separate smoke test.

## Optional automated tests

The **already-trained deployment does not require** running Python tests on the host. If you want all Python tests, install the Python training environment described in [training setup](setup-training.md), then create and migrate a separate test DB:

```powershell
docker exec iva-postgres createdb -U analytics video_analytics_test
docker compose @files run --rm --no-deps -e POSTGRES_DB=video_analytics_test api python -m alembic upgrade head
$env:PYTHONPATH = "src"
$env:POSTGRES_HOST = "127.0.0.1"
$env:POSTGRES_PORT = "5435"
$env:POSTGRES_USER = "analytics"
$env:POSTGRES_DB = "video_analytics_test"
$env:IVA_AUTH_ENABLED = "false"
$env:ANALYTICS_DATABASE_ENABLED = "false"
$env:ANALYTICS_WATCHDOG_ENABLED = "false"
python -m pytest tests/ -v
```

Supply the same `POSTGRES_PASSWORD` used for the running DB, and retain your source environment setup. Historical local acceptance: 131 passed with three dependency warnings. Frontend tests require Node.js 22, `cd frontend`, `npm ci`, `npx playwright install chromium`, `npm run build`, `npm run test:e2e`. Browser tests use mocked API responses, not a real end-to-end surveillance feed.

## Stop, restart and preserve state

From a new PowerShell terminal, re-enter the same `POSTGRES_PASSWORD` and `GRAFANA_ADMIN_PASSWORD` values and recreate `$files` as above, then:

```powershell
docker compose @files stop
docker compose @files up -d --wait --wait-timeout 300
```

The PostgreSQL Docker volume and `outputs/` folder persist separately from containers; preserve them if you want historical events, evidence, zones and queued-job history. Model weights remain in `outputs/training/`. Docker Desktop passwords stored in the original bootstrap process do not automatically carry into future PowerShell sessions. **Deleting the entire project directory or Docker volumes loses local runtime data and settings**, even though GitHub can restore the code and release checkpoints.

If a step fails, inspect `docker logs --tail 100 iva-api`, `docker compose @files ps`, and [troubleshooting](limitations.md). Do not reset volumes simply to solve a password mismatch.
