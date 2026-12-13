# Fresh installation — use original trained models (no training required)

This guide assumes **the entire project folder was deleted**. Everything needed for source code and trained weights is in the GitHub repository and the [v0.7.0 release](https://github.com/yousfino/intelligent-video-analytics/releases/tag/v0.7.0). It does **not** restore prior footage, events, custom zones, database records or the original MLflow database.

## Prerequisites

- Windows 11 with PowerShell 7 and Git.
- Docker Desktop running Linux containers through WSL2 and Docker Compose v2.
- For the recommended RF-DETR GPU path: an NVIDIA GPU, recent compatible driver and working Docker GPU access. The original system was validated with an RTX 4050 (6 GB) and CUDA 12.6-compatible PyTorch.
- Internet access for container images and release downloads; enough free storage for Docker images and local recordings.
- **Python is not required to run the already-trained models** using Docker. Python 3.11 is needed only if you want to train/evaluate models locally.

Install PowerShell 7 if `pwsh --version` fails:

```powershell
winget install --id Microsoft.PowerShell --source winget
```

Open a new terminal and verify with `pwsh --version`. Windows PowerShell 5.1 is not sufficient.

## Quick start — clone and restore

In PowerShell 7, choose a new working directory and run:

```powershell
git clone https://github.com/yousfino/intelligent-video-analytics.git
cd intelligent-video-analytics
pwsh -NoProfile -ExecutionPolicy Bypass -File .\scripts\bootstrap.ps1 -Model rfdetr
```

The one-time bootstrap prompts for **three distinct passwords**: PostgreSQL, Grafana and IVA operator (minimum 16 characters). Save them securely; existing PostgreSQL/Grafana volumes require the same credentials on future launches. No credentials are committed.

The script will automatically:
1. Download `checkpoint_best_total.pth` and `SHA256SUMS.txt` from GitHub Release v0.7.0.
2. Compare the checkpoint SHA-256 with the release manifest and stop if mismatched.
3. Build the GPU-enabled API Docker image.
4. Create a **synthetic startup MP4** only when `inputs/test_video.mp4` does not exist.
5. Start PostgreSQL, apply Alembic migration `f32043a41a14` from inside Docker, then launch API, frontend and monitoring services.
6. Check API readiness.

The synthetic clip has **no real people**, so it produces no meaningful intrusions. It exists only to verify first boot. To demonstrate detection, open **http://localhost:8088**, sign in, then start a browser webcam or analyze a real MP4 containing consenting subjects.

For the lighter CPU-only YOLO route:

```powershell
pwsh -NoProfile -ExecutionPolicy Bypass -File .\scripts\bootstrap.ps1 -Model yolo -Cpu
```

This downloads `best.pt`, skips NVIDIA container GPU requirements and runs CPU inference (slower). To run YOLO on your GPU, omit `-Cpu`.

****Existing installation on the same Docker engine:** the bootstrap checks for IVA containers owned by another checkout before downloading weights. Stop the old stack using its original Compose files and credentials, then remove its containers with Compose down (without `-v`). If the old checkout is unavailable, inspect the containers with `docker ps -a --filter "name=iva-"`. After confirming they are the old IVA stack and all stopped, remove them explicitly:

```powershell
docker rm iva-api iva-frontend iva-grafana iva-prometheus iva-alertmanager iva-alert-webhook iva-postgres
```

Only remove names that actually exist. Named volumes are retained; container writable-layer data is not. Never prune volumes. A retry from the same checkout is allowed. Use the same database password on retries.

To test these instructions today, clone the `docs/final-project-guide` branch specifically:

```powershell
git clone --branch docs/final-project-guide https://github.com/yousfino/intelligent-video-analytics.git iva-restore-test
cd iva-restore-test
pwsh -NoProfile -ExecutionPolicy Bypass -File .\scripts\bootstrap.ps1 -Model rfdetr
```

After the PR is merged, the default `main` clone includes these scripts and no branch selection is needed.

## Manual restore and checksum verification

Release assets are stored separately from Git-tracked source files:

| Release asset | Destination after download |
|---|---|
| `best.pt` | `outputs/training/yolo-penn-fudan/weights/best.pt` |
| `checkpoint_best_total.pth` | `outputs/training/rfdetr-penn-fudan/checkpoint_best_total.pth` |
| `SHA256SUMS.txt` | Project root (ignored by Git) |

The following manual commands download and verify **both** models if you prefer not to use the bootstrap script.

```powershell
$release = "https://github.com/yousfino/intelligent-video-analytics/releases/download/v0.7.0"
New-Item -ItemType Directory -Force outputs/training/yolo-penn-fudan/weights, outputs/training/rfdetr-penn-fudan, inputs | Out-Null
Invoke-WebRequest "$release/best.pt" -OutFile "outputs/training/yolo-penn-fudan/weights/best.pt"
Invoke-WebRequest "$release/checkpoint_best_total.pth" -OutFile "outputs/training/rfdetr-penn-fudan/checkpoint_best_total.pth"
Invoke-WebRequest "$release/SHA256SUMS.txt" -OutFile "SHA256SUMS.txt"
$expected = @{}
Get-Content "SHA256SUMS.txt" | ForEach-Object {
    if ($_ -notmatch '^([a-fA-F0-9]{64})\s+\*?(.+?)\s*$') { throw "Invalid SHA256 line: $_" }
    $expected[$Matches[2]] = $Matches[1].ToUpperInvariant()
}
$models = @{
    "best.pt" = "outputs/training/yolo-penn-fudan/weights/best.pt"
    "checkpoint_best_total.pth" = "outputs/training/rfdetr-penn-fudan/checkpoint_best_total.pth"
}
foreach ($name in $models.Keys) {
    if (-not $expected.ContainsKey($name)) { throw "Missing manifest entry: $name" }
    $hash = (Get-FileHash -Algorithm SHA256 -Path $models[$name]).Hash
    if ($hash -ne $expected[$name]) { throw "Checksum mismatch: $name" }
    Write-Host "SHA256 verified: $name"
}
```

A matching hash establishes consistency with the published release manifest, **not independent authenticity**. Never load untrusted serialized PyTorch checkpoints.

For manual database/container setup use [deployment](deployment.md); for model fine-tuning rather than downloading release weights use [training setup](setup-training.md).
