# Fresh installation — original trained models
Target: Windows 11, PowerShell 7, Python 3.11, Docker Desktop with WSL2, NVIDIA GPU with CUDA 12.6-compatible driver (original RTX 4050 6 GB). Install Git, Python, Docker Desktop and optionally Node.js 22 for frontend tests. Start Docker Desktop. Internet access and adequate disk space are required.

## 1. Clone
```powershell
git clone https://github.com/yousfino/intelligent-video-analytics.git
cd intelligent-video-analytics
git switch main
git rev-parse HEAD
```

## 2. Obtain the original trained checkpoints from GitHub Release v0.7.0

The original trained weights are excluded from Git but are now published as release assets. Release: https://github.com/yousfino/intelligent-video-analytics/releases/tag/v0.7.0

Published assets: `best.pt` (YOLO11n), `checkpoint_best_total.pth` (RF-DETR Nano), and `SHA256SUMS.txt` (SHA-256 verification manifest). These are separate from the Git source tree.

From the repository root in PowerShell:

```powershell
$release = "https://github.com/yousfino/intelligent-video-analytics/releases/download/v0.7.0"
New-Item -ItemType Directory -Force outputs/training/yolo-penn-fudan/weights, outputs/training/rfdetr-penn-fudan, inputs | Out-Null
Invoke-WebRequest "$release/best.pt" -OutFile "outputs/training/yolo-penn-fudan/weights/best.pt"
Invoke-WebRequest "$release/checkpoint_best_total.pth" -OutFile "outputs/training/rfdetr-penn-fudan/checkpoint_best_total.pth"
Invoke-WebRequest "$release/SHA256SUMS.txt" -OutFile "SHA256SUMS.txt"
```

### Verify downloaded weights

Check both files against the release manifest before loading any PyTorch checkpoint:

```powershell
$expected = @{}
Get-Content "SHA256SUMS.txt" | ForEach-Object {
    if ($_ -notmatch '^([a-fA-F0-9]{64})\s+\*?(.+?)\s*$') { throw "Invalid checksum entry: $_" }
    $expected[$Matches[2]] = $Matches[1].ToUpperInvariant()
}
$models = @{
    "best.pt" = "outputs/training/yolo-penn-fudan/weights/best.pt"
    "checkpoint_best_total.pth" = "outputs/training/rfdetr-penn-fudan/checkpoint_best_total.pth"
}
foreach ($name in $models.Keys) {
    if (-not $expected.ContainsKey($name)) { throw "Missing checksum entry: $name" }
    if (-not (Test-Path $models[$name])) { throw "Checkpoint file missing: $name" }
    $actual = (Get-FileHash -Algorithm SHA256 -Path $models[$name]).Hash
    if ($actual -ne $expected[$name]) { throw "Checksum mismatch: $name" }
    Write-Host "SHA256 verified: $name"
}
```

Expected output includes `SHA256 verified: best.pt` and `SHA256 verified: checkpoint_best_total.pth`. To install only one model, download its file and the manifest, then remove the other entry from `$models` before running the verification code. Set `ANALYTICS_MODEL` accordingly in the deployment instructions.

**Security:** stop if verification fails. Checksums verify file consistency with the published release manifest, not the independent trustworthiness of the publisher. Never run untrusted PyTorch checkpoints.

The checkpoint paths must be exactly:

```text
outputs/training/yolo-penn-fudan/weights/best.pt
outputs/training/rfdetr-penn-fudan/checkpoint_best_total.pth
```

The locally downloaded `SHA256SUMS.txt` is intentionally excluded from Git with `.gitignore`; the official copy remains attached to the release.

## 3. Supply a startup video
Record a short MP4 of yourself or another consenting person walking across a fixed camera view. Save as inputs/test_video.mp4. This is necessary even for browser webcam use because the configured worker starts with a looping file. No original test video is required.

## 4. Deploy
Follow [deployment](deployment.md) in full, including Python environment and first database migration. No dataset or training is needed for this route.
