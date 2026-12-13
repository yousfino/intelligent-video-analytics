# Fresh installation — original trained models
Target: Windows 11, PowerShell 7, Python 3.11, Docker Desktop with WSL2, NVIDIA GPU with CUDA 12.6-compatible driver (original RTX 4050 6 GB). Install Git, Python, Docker Desktop and optionally Node.js 22 for frontend tests. Start Docker Desktop. Internet access and adequate disk space are required.

## 1. Clone
```powershell
git clone https://github.com/yousfino/intelligent-video-analytics.git
cd intelligent-video-analytics
git switch main
git rev-parse HEAD
```

## 2. Obtain the original weights
**Blocking prerequisite:** the original weights are excluded by Git and no GitHub releases existed at documentation review. A clone alone cannot recover them. If the original files still exist, the maintainer should publish them as trusted release assets (subject to model licensing), with SHA-256 hashes. If lost, follow [training](setup-training.md); retraining does not reproduce identical bytes.

Required paths (only the selected model is needed):
```text
outputs/training/yolo-penn-fudan/weights/best.pt
outputs/training/rfdetr-penn-fudan/checkpoint_best_total.pth
```
Create directories:
```powershell
New-Item -ItemType Directory -Force outputs/training/yolo-penn-fudan/weights, outputs/training/rfdetr-penn-fudan, inputs | Out-Null
```
Once assets are published, download from the repository Releases page and place them at those exact paths. Verify Get-FileHash -Algorithm SHA256 against the published manifest. Never load untrusted PyTorch checkpoints.

Maintainer publishing procedure: create a GitHub release for the Sprint 7 code tag, attach best.pt and checkpoint_best_total.pth (and a checksum manifest), and document provenance and redistribution terms. Do not publish private surveillance footage or credentials.

## 3. Supply a startup video
Record a short MP4 of yourself or another consenting person walking across a fixed camera view. Save as inputs/test_video.mp4. This is necessary even for browser webcam use because the configured worker starts with a looping file. No original test video is required.

## 4. Deploy
Follow [deployment](deployment.md) in full, including Python environment and first database migration. No dataset or training is needed for this route.
