# Limitations, security and troubleshooting
- Local-only single operator; no TLS, RBAC, persistent sessions or external notification delivery. Keep ports bound to 127.0.0.1. Protect Docker access, footage, backups and passwords. Use consenting subjects and appropriate retention.
- Missing checkpoints: download trained weights and `SHA256SUMS.txt` from [release v0.7.0](https://github.com/yousfino/intelligent-video-analytics/releases/tag/v0.7.0), then follow [pretrained setup](setup-pretrained.md) for integrity verification. Git does not contain weights, dataset, input videos or original MLflow database.
- API not ready: check inputs/test_video.mp4, selected checkpoint, CUDA compatibility, database migration, and docker logs iva-api. Browser source cannot reliably rescue a blocked startup source.
- Login 503: configure operator password of at least 16 characters and recreate API. Login 429: wait a minute. API restart invalidates sessions.
- UI stale: rebuild frontend and hard refresh. WebSocket origin must be localhost or 127.0.0.1 on supported ports.
- Database failures: verify credentials, port 5435 on host, postgres:5432 inside Compose, Alembic head. Never delete volumes to fix credentials.
- Evidence missing: old events, retention, queue overflow or source switch may explain it. AVI is downloadable; use a compatible player. Clip timing is wall-clock sampled, not original video time.
- Single worker: queued jobs interrupt live monitoring. No durable event replay or interrupted job recovery. Frame counts may be approximate.
- Runtime settings cover entry/exit frames and evidence retention/storage only. Model selection, confidence, clip duration/FPS are not editable through the UI.
- Small pedestrian dataset; native-framework metrics not directly comparable. No guarantee of detection under occlusion, lighting changes or unusual viewpoints.
- Historical warnings: ByteTrack and torch.jit.script deprecations; RF-DETR inference optimization outstanding.
- The fresh-clone restore script was source-reviewed and a synthetic MP4 encoding/decoding test succeeded with available OpenCV, but the full Windows Docker/GPU restore has not been independently executed on a clean laptop. Some Docker/frontend dependencies remain partially unpinned. Original checkpoints are available as published release assets; clean-machine installation acceptance remains open.

- Bootstrap uses a synthetic no-person clip for startup only; intrusion alerts require a real person in a webcam or video. For newly trained weights use bootstrap `-UseLocalWeights` rather than attempting to match the release hashes.
- The bootstrap runs first-time migrations inside the API Docker image. If restarting later, re-enter the existing PostgreSQL/Grafana passwords in a new shell; changing environment variables does not rotate stored database accounts.

- Testing a second clone on the same Docker Desktop engine requires removing the old stack's *containers* first via the original project's `docker compose ... down` **without** `-v`. Explicit `iva-*` container names conflict even when old containers are stopped; named volumes remain intact.
