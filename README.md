# Intelligent Video Analytics
A local, GPU-accelerated pedestrian surveillance platform that detects and tracks people, identifies restricted-zone entries, records evidence and presents live alerts in an authenticated web console.

## Features
- YOLO11n or RF-DETR Nano person detection; ByteTrack tracking.
- Browser webcam, prerecorded video and queued server-side video analysis.
- Persistent polygon zones, entry/exit confirmation, event history and JPEG/AVI evidence.
- React/TypeScript dashboard, FastAPI REST/WebSocket API, PostgreSQL, NGINX.
- Docker Compose, Prometheus, Grafana, Alertmanager, pytest and Playwright CI.

## Quick start from an empty laptop

With Git, PowerShell 7 and Docker Desktop installed (and NVIDIA GPU support for RF-DETR), run:

```powershell
git clone https://github.com/yousfino/intelligent-video-analytics.git
cd intelligent-video-analytics
pwsh -NoProfile -ExecutionPolicy Bypass -File .\scripts\bootstrap.ps1 -Model rfdetr
```

The script downloads and verifies the released model, prompts for credentials, creates a synthetic startup clip, initializes PostgreSQL, builds Docker services and checks readiness. Open **http://localhost:8088**. See [pretrained setup](docs/setup-pretrained.md) for requirements and CPU fallback. For retraining, follow [training setup](docs/setup-training.md) and use `-UseLocalWeights` when deploying newly trained weights.

## Start here
| Goal | Guide |
|---|---|
| Run with original trained checkpoints | [Pretrained setup](docs/setup-pretrained.md) |
| Recreate trained checkpoints | [Training setup](docs/setup-training.md) |
| Launch the full stack | [Deployment](docs/deployment.md) |
| Understand design and algorithms | [Architecture](docs/architecture.md) |
| Review measured results | [Model evaluation](docs/model-evaluation.md) |
| Present to engineers | [Technical presentation](docs/technical-presentation.md) |
| Present to nontechnical audiences | [Nontechnical presentation](docs/nontechnical-presentation.md) |
| Understand risks and troubleshoot | [Limitations](docs/limitations.md) |

**Model assets:** The [v0.7.0 GitHub Release](https://github.com/yousfino/intelligent-video-analytics/releases/tag/v0.7.0) now includes both trained checkpoints and `SHA256SUMS.txt`. Download and verify them by following [pretrained setup](docs/setup-pretrained.md).

**Restoration validation:** RF-DETR fresh-source deployment and all five functional acceptance checks passed on Windows on 2026-12-13 using cached Docker layers. See [deployment](docs/deployment.md) for scope and limitations.

**Release status:** Sprint 7 local prototype. 131 backend tests and one mocked browser test passed during acceptance; both PR checks passed according to the developer's validation. Not certified for public deployment. Original weights are available as release assets, not tracked Git files; example input videos are not supplied. See setup guides. No segmentation, vision-language model, TensorRT or multi-camera implementation is claimed.
