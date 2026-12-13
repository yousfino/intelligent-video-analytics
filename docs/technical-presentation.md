# Technical presentation (5–7 minutes)
## Opening (30 seconds)
I built a GPU-accelerated pedestrian surveillance system from model fine-tuning through a containerized full-stack application. It detects people, tracks their movement and records restricted-zone entries.

## ML pipeline (1 minute)
Penn-Fudan, 170 images, deterministic seed 42, 118/25/27 split. Convert masks to boxes in YOLO and COCO formats. Fine-tune YOLO11n and RF-DETR Nano; use MLflow for experiment tracking. Historical native-framework test mAP50:95: 74.45% and 84.46%; sequential GPU FPS: 22.03 and 59.25. Different resolutions and evaluators mean these are not a controlled comparison. Show [results](model-evaluation.md).

## Runtime (1 minute)
Explain [architecture](architecture.md): source arbitration, detector adapter, ByteTrack, bottom-center point-in-polygon, per-track/per-zone debounce. UUID links event to database and evidence. Bounded asynchronous writers isolate storage latency; single GPU worker avoids competing models.

## Full stack and operations (1 minute)
React/TypeScript, FastAPI, PostgreSQL, Alembic, NGINX, Docker Compose, Prometheus/Grafana/Alertmanager. REST for configuration and history, MJPEG preview, WebSocket alerts. Local operator authentication and session checks. 131 backend tests, one mocked browser test, two passing PR checks at acceptance.

## Live demo (2 minutes)
Sign in, start webcam, draw zone, walk in, show alert and evidence, show historical event, then upload video and show job progress. Show Grafana throughput and writer health. Prepare a consenting-person video as fallback; test startup before presenting.

## Close (30 seconds)
Discuss tradeoffs: small dataset, no identity recognition, single inference worker, best-effort alerts, no public deployment security. Future work: controlled benchmarking, durable queues, multi-camera scheduling, TLS/RBAC.

## Interview prompts
- Why bottom-center rather than box center? Approximate foot position relative to ground zone.
- Why debounce? Reduce jitter-induced transitions, with frame-dependent latency.
- Why two detectors? Common adapter supports comparing accuracy, speed and size tradeoffs.
- Why asynchronous writes? Avoid blocking inference; bounded queues trade durability for responsiveness.
- Why not Kubernetes? Single-host scope did not justify orchestration complexity.
