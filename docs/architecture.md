# Architecture and logic
## Runtime components
```mermaid
flowchart TD
  W[Browser webcam] --> S[Source coordinator]
  V[Looping startup MP4] --> S
  J[Uploaded video queue] --> S
  S --> D[YOLO11n or RF-DETR Nano]
  D --> T[ByteTrack]
  T --> Z[Polygon zone analytics]
  Z --> P[Annotated JPEG preview]
  Z --> E[Intrusion event UUID]
  E --> Q[Async database writer]
  Q --> DB[(PostgreSQL)]
  E --> L[JSONL log]
  E --> F[JPEG and AVI evidence]
  E --> A[WebSocket alert buffer]
  P --> API[FastAPI]
  DB --> API
  F --> API
  A --> API
  API --> N[NGINX]
  N --> UI[React dashboard]
  API --> M[Prometheus]
  M --> G[Grafana]
  M --> AM[Alertmanager]
  AM --> H[Local webhook logs]
```
One worker and one selected detector. Jobs take priority over browser frames and the default file. Browser ingestion uses an exclusive expiring lease and latest-frame buffering. Source transitions reset tracking and evidence history. Jobs share zones and event history.

## Intrusion algorithm
```mermaid
flowchart TD
  A[Frame] --> B[Person boxes and confidence]
  B --> C[Associate track IDs]
  C --> D[Bottom center of each box]
  D --> E{Inside enabled polygon?}
  E -->|Yes| F[Count consecutive inside frames]
  F --> G{Entry threshold met and not active?}
  G -->|Yes| H[Emit one entry event and mark active]
  G -->|No| I[Continue tracking]
  E -->|No or missing| J[Count consecutive outside frames]
  J --> K{Exit threshold met?}
  K -->|Yes| L[Clear active state]
  K -->|No| I
```
For box (x1,y1,x2,y2), the ground-point approximation is ((x1+x2)/2,y2). Normalized polygon vertices scale to frame dimensions; OpenCV point-in-polygon includes the boundary. Default entry confirmation 2 frames, exit 5 frames. State is per zone and track, not identity recognition. First appearance inside can count as entry; ID switches can cause duplicates.

## Evidence and jobs
Events have UUIDs shared by JSONL, database and evidence filenames. Evidence recorder samples annotated JPEG frames at 5 FPS, nominally 3 seconds before and after an event; background writer creates MJPEG AVI. Retention defaults to 7 days and 1024 MiB, periodic cleanup rather than a hard quota. Queues are bounded and can drop work.
```mermaid
stateDiagram-v2
  [*] --> queued
  queued --> running
  queued --> cancelled
  running --> completed
  running --> failed
  running --> cancelling
  cancelling --> cancelled
  running --> interrupted
```
Job metadata and settings are local JSON; uploads limited to 100 MiB, three active/queued jobs and 100 history records. Interrupted jobs are not resumed. Alerts are best effort, not a durable message bus.

## Training
```mermaid
flowchart LR
  A[Penn-Fudan images and masks] --> B[Seed 42 split and box conversion]
  B --> C[YOLO format]
  B --> D[COCO format]
  C --> E[YOLO11n fine-tune]
  D --> F[RF-DETR Nano fine-tune]
  E --> G[Held-out evaluation]
  F --> G
  G --> H[GPU benchmark and MLflow]
```
See [model evaluation](model-evaluation.md) for numerical results and caveats.

## Security and persistence
Single operator password from environment, random in-memory session, HttpOnly SameSite Strict cookie, eight-hour expiry, login throttling and local origin checks. Health/metrics remain public on loopback. NGINX proxies REST, MJPEG and WebSockets. PostgreSQL stores intrusion records; outputs/settings, outputs/evidence, outputs/interactive and outputs/events store local state. No TLS or multi-user RBAC.
