# Full local deployment (Windows PowerShell 7)
Run from the cloned repository root after obtaining at least one checkpoint and inputs/test_video.mp4. Keep Docker Desktop running. All published services must remain loopback-only.

## 1. Prepare host migration tools
If training environment already exists, activate it; otherwise:
```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install alembic "SQLAlchemy>=2,<3" "psycopg[binary]>=3.2,<4"
```
```powershell
$env:PYTHONPATH = "src"
$env:POSTGRES_HOST = "127.0.0.1"
$env:POSTGRES_PORT = "5435"
$env:POSTGRES_USER = "analytics"
$env:POSTGRES_DB = "video_analytics"
$env:POSTGRES_PASSWORD = Read-Host "New database password" -MaskInput
$env:GRAFANA_ADMIN_PASSWORD = Read-Host "New Grafana password" -MaskInput
$env:IVA_ADMIN_PASSWORD = Read-Host "New operator password (16+ characters)" -MaskInput
$env:IVA_AUTH_ENABLED = "true"
$env:ANALYTICS_MODEL = "rfdetr"
```
Choose yolo instead if using YOLO weights. Use distinct passwords; retain them securely for future launches.

## 2. Initialize PostgreSQL
```powershell
docker compose -f compose.db.yaml up -d --wait
python -m alembic upgrade head
python -m alembic current
```
Expected migration f32043a41a14 (head). Do not skip this on an empty database.

## 3. Start full stack
```powershell
$files = @("-f","compose.db.yaml","-f","compose.monitoring.yaml","-f","compose.api.yaml","-f","compose.unified.yaml","-f","compose.gpu.yaml","-f","compose.frontend.yaml")
docker compose @files config --quiet
docker compose @files up -d --build --wait --wait-timeout 300
docker compose @files ps
```
For CPU use YOLO and omit compose.gpu.yaml. GPU requires working NVIDIA Docker passthrough. Do not use the older start_stack script for full UI deployment: it omits the frontend.

## 4. Open and demonstrate
| Service | URL |
|---|---|
| Surveillance UI | http://localhost:8088 |
| API readiness | http://localhost:8000/ready |
| Grafana | http://localhost:3000 |
| Prometheus | http://localhost:9090 |
| Alertmanager | http://localhost:9093 |

Sign in with operator password. Grafana uses admin and the configured Grafana password. Open Live monitoring, start webcam, grant permission, draw and save a restricted polygon, walk into it, inspect alert and event evidence after several seconds. Stop webcam to restore file source. Upload a short MP4 in Video analysis; check completion and history. Save runtime settings and refresh.

## 5. Verify
```powershell
Invoke-RestMethod http://localhost:8000/ready
Invoke-RestMethod http://localhost:8000/database/health
$body = @{password=$env:IVA_ADMIN_PASSWORD} | ConvertTo-Json
Invoke-RestMethod http://localhost:8000/auth/login -Method Post -ContentType application/json -Body $body -SessionVariable iva | Out-Null
$before = (Invoke-RestMethod http://localhost:8000/status -WebSession $iva).frames_processed
Start-Sleep 5
$after = (Invoke-RestMethod http://localhost:8000/status -WebSession $iva).frames_processed
if ($after -le $before) { throw "No frame progress" }
Invoke-RestMethod http://localhost:8000/auth/logout -Method Post -WebSession $iva
docker logs --tail 50 iva-api
```
The legacy verify_stack.ps1 uses unauthenticated /status and is not fully compatible with enabled auth. Check Prometheus targets and eight alert rules manually. Unauthenticated /events should return 401.

## 6. Optional regression tests
Install the full Windows requirements using the training guide. Create a separate test database once:
```powershell
docker exec iva-postgres createdb -U analytics video_analytics_test
$env:POSTGRES_DB = "video_analytics_test"
python -m alembic upgrade head
$env:IVA_AUTH_ENABLED = "false"
$env:ANALYTICS_DATABASE_ENABLED = "false"
$env:ANALYTICS_WATCHDOG_ENABLED = "false"
python -m pytest tests/ -v
$env:POSTGRES_DB = "video_analytics"
$env:IVA_AUTH_ENABLED = "true"
$env:ANALYTICS_DATABASE_ENABLED = "true"
$env:ANALYTICS_WATCHDOG_ENABLED = "true"
```
Historical baseline: 131 passed, 3 warnings. Frontend (Node 22):
```powershell
cd frontend
npm install --no-audit --no-fund
npx playwright install chromium
npm run build
npm run test:e2e
cd ..
```
One mocked login/logout browser test. CI pins Ubuntu 24.04.

## 7. Stop and restart
```powershell
docker compose @files stop
docker compose @files up -d --wait --wait-timeout 300
```
Re-enter the same secrets and compose file list in a new shell. Preserve PostgreSQL named volume and outputs directory. Never use down -v or --remove-orphans for routine maintenance. Rotate credentials through their respective services, not merely by changing environment variables.
