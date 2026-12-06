"""Local single-worker jobs, settings and notification feed."""
import asyncio
import json
import os
import threading
import uuid
from collections import deque
from pathlib import Path
import cv2
from fastapi import APIRouter, HTTPException, Request, WebSocket, WebSocketDisconnect
from pydantic import BaseModel, Field

router = APIRouter(prefix="/interactive")
MAX_UPLOAD = 100 * 1024 * 1024

class Settings(BaseModel):
    entry_frames: int = Field(2, ge=1, le=30)
    exit_frames: int = Field(5, ge=1, le=120)
    retention_days: int = Field(7, ge=1, le=90)
    storage_mib: int = Field(1024, ge=64, le=10240)

def atomic(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data), encoding="utf-8")
    os.replace(tmp, path)

class Interactive:
    def __init__(self, directory=None):
        self.directory = Path(directory or "outputs/interactive")
        self.lock = threading.RLock()
        self.jobs = {}
        self.active = None
        self.capture = None
        self.alerts = deque(maxlen=100)
        self.sequence = 0
        self.settings = Settings()
        self.uploading = False

    def load(self):
        with self.lock:
            self.directory.mkdir(parents=True, exist_ok=True)
            p = self.directory / "settings.json"
            if p.exists():
                self.settings = Settings.model_validate_json(p.read_text())
            p = self.directory / "jobs.json"
            if p.exists():
                self.jobs = json.loads(p.read_text())
                for j in self.jobs.values():
                    if j["status"] == "running":
                        j["status"] = "interrupted"
                self.save()
            for p in self.directory.glob("*.upload"):
                p.unlink(missing_ok=True)

    def save(self):
        atomic(self.directory / "jobs.json", self.jobs)

    def configure(self, settings):
        with self.lock:
            atomic(self.directory / "settings.json", settings.model_dump())
            self.settings = settings

    def register(self, key, name):
        with self.lock:
            self.jobs[key] = dict(id=key, name=name, status="queued", frames=0, total=0, intrusions=0, event_ids=[])
            self.save()
            return dict(self.jobs[key])

    def finish(self, status):
        with self.lock:
            if self.capture is not None:
                self.capture.release()
                self.capture = None
            if self.active:
                self.jobs[self.active]["status"] = status
                (self.directory / (self.active + ".video")).unlink(missing_ok=True)
                self.active = None
                self.save()

    def take(self):
        with self.lock:
            if self.active and self.jobs[self.active]["status"] == "cancelling":
                self.finish("cancelled")
            if not self.active:
                key = next((k for k,j in self.jobs.items() if j["status"] == "queued"), None)
                if key is None:
                    return None, None
                self.active = key
                self.capture = cv2.VideoCapture(str(self.directory / (key + ".video")))
                if not self.capture.isOpened():
                    self.finish("failed")
                    return None, None
                self.jobs[key]["status"] = "running"
                self.jobs[key]["total"] = max(0, int(self.capture.get(cv2.CAP_PROP_FRAME_COUNT)))
                self.save()
            ok, frame = self.capture.read()
            if not ok:
                self.finish("completed" if self.jobs[self.active]["frames"] else "failed")
                return None, None
            return self.active, frame

    def record(self, key, events):
        with self.lock:
            if key:
                job = self.jobs[key]
                job["frames"] += 1
                job["intrusions"] += len(events)
                job["event_ids"].extend(e["id"] for e in events)
                if job["frames"] % 30 == 0 or events:
                    self.save()
            for event in events:
                self.sequence += 1
                self.alerts.append({"sequence":self.sequence, **event})

def state(request):
    worker = getattr(request.app.state, "analytics_worker", None)
    if worker is None or not hasattr(worker, "interactive"):
        raise HTTPException(503, "Worker unavailable")
    return worker.interactive

@router.get("/settings")
def get_settings(request: Request):
    return state(request).settings

@router.put("/settings")
def put_settings(value: Settings, request: Request):
    state(request).configure(value)
    return value

@router.get("/jobs")
def jobs(request: Request):
    s = state(request)
    with s.lock:
        return list(reversed(list(s.jobs.values())))

@router.post("/jobs", status_code=201)
async def upload(request: Request, name: str = "video"):
    s = state(request)
    with s.lock:
        if s.uploading or sum(j["status"] in ("queued","running","cancelling") for j in s.jobs.values()) >= 3 or len(s.jobs) >= 100:
            raise HTTPException(409, "Job capacity reached")
        s.uploading = True
    key = str(uuid.uuid4())
    tmp = s.directory / (key + ".upload")
    target = s.directory / (key + ".video")
    size = 0
    try:
        s.directory.mkdir(parents=True, exist_ok=True)
        with tmp.open("wb") as f:
            async for chunk in request.stream():
                size += len(chunk)
                if size > MAX_UPLOAD:
                    raise HTTPException(413, "Maximum upload is 100 MiB")
                f.write(chunk)
        if not size:
            raise HTTPException(422, "Empty video")
        tmp.replace(target)
        return s.register(key, Path(name).name[:200])
    finally:
        tmp.unlink(missing_ok=True)
        with s.lock:
            s.uploading = False

@router.post("/jobs/{key}/cancel")
def cancel(key: uuid.UUID, request: Request):
    s = state(request)
    with s.lock:
        j = s.jobs.get(str(key))
        if not j:
            raise HTTPException(404, "Unknown job")
        if j["status"] == "queued":
            j["status"] = "cancelled"
            (s.directory / (str(key)+".video")).unlink(missing_ok=True)
        elif j["status"] == "running":
            j["status"] = "cancelling"
        s.save()
        return j

@router.delete("/jobs/{key}")
def delete(key: uuid.UUID, request: Request):
    s = state(request)
    with s.lock:
        j = s.jobs.get(str(key))
        if not j:
            raise HTTPException(404, "Unknown job")
        if j["status"] in ("queued","running","cancelling"):
            raise HTTPException(409, "Cancel active job first")
        del s.jobs[str(key)]
        (s.directory / (str(key)+".video")).unlink(missing_ok=True)
        s.save()
        return {"deleted":True}

@router.websocket("/alerts")
async def alerts(ws: WebSocket):
    await ws.accept()
    worker = getattr(ws.app.state, "analytics_worker", None)
    if worker is None:
        await ws.close(code=1013)
        return
    s = worker.interactive
    with s.lock:
        cursor = s.sequence
    try:
        while True:
            with s.lock:
                batch = [a for a in s.alerts if a["sequence"] > cursor]
            for a in batch:
                await ws.send_json(a)
                cursor = a["sequence"]
            try:
                await asyncio.wait_for(ws.receive_text(), timeout=.5)
            except asyncio.TimeoutError:
                pass
    except (WebSocketDisconnect, RuntimeError):
        return
