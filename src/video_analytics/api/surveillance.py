"""Single-worker local surveillance interface."""
import threading
import time
import math
import json
import os
import tempfile
from video_analytics.zone_set import ManagedZone, ZoneSet, members
from pathlib import Path

import cv2
import numpy as np
from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import Response, StreamingResponse
from pydantic import BaseModel, Field
from video_analytics.zones import RestrictedZone

router = APIRouter(prefix="/surveillance")


class ZoneInput(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    enabled: bool = True
    points: list[tuple[float, float]] = Field(min_length=3, max_length=64)


def validate_zone(value):
    points = value.points
    if any(not math.isfinite(v) or not 0 <= v <= 1 for p in points for v in p):
        raise ValueError("Coordinates must be between zero and one")
    if len(set(points)) != len(points):
        raise ValueError("Vertices must be distinct")
    if abs(cv2.contourArea(np.array(points, dtype=np.float32))) < 0.0001:
        raise ValueError("Polygon area is too small")
    def cross(a,b,c):
        return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
    def intersects(a,b,c,d):
        return (max(min(a[0],b[0]),min(c[0],d[0])) <= min(max(a[0],b[0]),max(c[0],d[0]))
                and max(min(a[1],b[1]),min(c[1],d[1])) <= min(max(a[1],b[1]),max(c[1],d[1]))
                and cross(a,b,c)*cross(a,b,d) <= 0 and cross(c,d,a)*cross(c,d,b) <= 0)
    n = len(points)
    for i in range(n):
        for j in range(i+1,n):
            if j == i+1 or (i == 0 and j == n-1):
                continue
            if intersects(points[i],points[(i+1)%n],points[j],points[(j+1)%n]):
                raise ValueError("Polygon edges intersect")
    return ManagedZone(value.name, [list(p) for p in points], enabled=value.enabled)


class ZoneCollection(BaseModel):
    zones: list[ZoneInput] = Field(max_length=32)


def build_zones(values):
    zones = [validate_zone(value) for value in values]
    if len({z.name for z in zones}) != len(zones):
        raise ValueError("Zone names must be unique")
    return ZoneSet(zones)


def persist_zones(path, zones):
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump({"zones": [z.payload() for z in zones.zones]}, f)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)



class Preview:
    def __init__(self):
        self.lock = threading.Lock()
        self.jpeg = None
        self.raw = None
        self.updated = 0.0
        self.zone = None
        self.pending = None
        self.last_publish = 0.0
        self.zone_path = Path(os.getenv('ANALYTICS_ZONE_STORE', 'outputs/settings/zones.json'))

    def configure(self, zone):
        with self.lock:
            if self.zone_path.exists():
                self.zone = build_zones(ZoneCollection.model_validate_json(self.zone_path.read_text()).zones)
            else:
                self.zone = ZoneSet([ManagedZone(zone.name, zone.normalized_points)])
            self.pending = self.zone

    def apply(self, pipeline):
        with self.lock:
            if self.pending is not None:
                previous = {z.name: z for z in members(pipeline.zone)}
                self.pending.zones = [previous[z.name] if isinstance(previous.get(z.name), ManagedZone) and previous[z.name].payload() == z.payload() else z for z in self.pending.zones]
                pipeline.zone = self.pending
                self.zone = self.pending
                self.pending = None

    def publish(self, frame, result, zone):
        now = time.monotonic()
        if now - self.last_publish < 0.15 and not result.events:
            return
        self.last_publish = now
        image = frame.copy()
        h, w = image.shape[:2]
        for item in members(zone):
            if getattr(item, 'enabled', True):
                cv2.polylines(image, [item.polygon(w, h)], True, (0, 0, 255), 2)
                x, y = item.polygon(w, h)[0]
                cv2.putText(image, item.name, (int(x), max(15, int(y))), cv2.FONT_HERSHEY_SIMPLEX, .5, (0, 0, 255), 1)
        if result.tracks.tracker_id is not None:
            for box, tid in zip(result.tracks.xyxy, result.tracks.tracker_id):
                x1, y1, x2, y2 = map(int, box)
                color = (0, 0, 255) if int(tid) in result.inside_ids else (0, 200, 0)
                cv2.rectangle(image, (x1, y1), (x2, y2), color, 2)
                cv2.putText(image, str(tid), (x1, max(15, y1)), cv2.FONT_HERSHEY_SIMPLEX, .6, color, 2)
        ok, encoded = cv2.imencode(".jpg", image)
        raw_ok, raw = cv2.imencode(".jpg", frame)
        if ok and raw_ok:
            with self.lock:
                self.jpeg = encoded.tobytes()
                self.raw = raw.tobytes()
                self.updated = now

    def frame(self, raw=False):
        with self.lock:
            if time.monotonic() - self.updated > 15:
                return None
            return self.raw if raw else self.jpeg


def preview(request):
    worker = getattr(request.app.state, "analytics_worker", None)
    if worker is None or not hasattr(worker, "preview"):
        raise HTTPException(503, "Worker unavailable")
    return worker.preview


@router.get("/frame")
def frame(request: Request, raw: bool = False):
    data = preview(request).frame(raw)
    if data is None:
        raise HTTPException(503, "No recent frame")
    return Response(data, media_type="image/jpeg", headers={"Cache-Control": "no-store"})


@router.get("/stream")
def stream(request: Request):
    state = preview(request)
    def generate():
        while True:
            data = state.frame()
            if data is None:
                return
            yield b"--frame\r\nContent-Type: image/jpeg\r\n\r\n" + data + b"\r\n"
            time.sleep(.15)
    return StreamingResponse(generate(), media_type="multipart/x-mixed-replace; boundary=frame")


@router.get("/zones")
def get_zones(request: Request):
    state = preview(request)
    with state.lock:
        zone = state.pending or state.zone
        if zone is None:
            raise HTTPException(503, "Zones unavailable")
        return {"zones": [z.payload() for z in zone.zones], "pending": state.pending is not None}


@router.put("/zones")
def put_zones(value: ZoneCollection, request: Request):
    state = preview(request)
    try:
        zones = build_zones(value.zones)
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
    with state.lock:
        if state.zone is None:
            raise HTTPException(503, "Zones unavailable")
        try:
            persist_zones(state.zone_path, zones)
        except OSError as exc:
            raise HTTPException(503, "Cannot persist zones") from exc
        state.pending = zones
    return {"zones": [z.payload() for z in zones.zones], "pending": True}


@router.get("/zone")
def get_zone(request: Request):
    result = get_zones(request)
    if not result["zones"]:
        raise HTTPException(404, "No zones configured")
    return {**result["zones"][0], "pending": result["pending"]}


@router.put("/zone")
def put_zone(value: ZoneInput, request: Request):
    result = put_zones(ZoneCollection(zones=[value]), request)
    return {**result["zones"][0], "pending": True}


def browser_source(request):
    worker = getattr(request.app.state, "analytics_worker", None)
    if worker is None:
        raise HTTPException(503, "Worker unavailable")
    return worker.browser_source


@router.post("/browser/start")
def start_browser(request: Request):
    try:
        return {"token": browser_source(request).start()}
    except ValueError as exc:
        raise HTTPException(409, str(exc)) from exc


@router.post("/browser/frame")
async def browser_frame(request: Request):
    from starlette.concurrency import run_in_threadpool
    token = request.headers.get("X-Source-Token", "")
    data = bytearray()
    async for chunk in request.stream():
        data.extend(chunk)
        if len(data) > 1024 * 1024:
            raise HTTPException(413, "Frame too large")
    if not data or data[:2] != b"\xff\xd8":
        raise HTTPException(422, "JPEG required")
    def decode():
        try:
            frame = cv2.imdecode(np.frombuffer(data, dtype=np.uint8), cv2.IMREAD_REDUCED_COLOR_2)
        except cv2.error:
            frame = None
        if frame is None or frame.shape[0] * frame.shape[1] > 1920 * 1080:
            raise HTTPException(422, "Invalid frame dimensions")
        if not browser_source(request).submit(token, frame):
            raise HTTPException(409, "Browser session expired")
    await run_in_threadpool(decode)
    return Response(status_code=204)


@router.post("/browser/stop")
def stop_browser(request: Request):
    if not browser_source(request).stop(request.headers.get("X-Source-Token", "")):
        raise HTTPException(409, "Browser session expired")
    return Response(status_code=204)


@router.get("/evidence/{event_id}")
def evidence_status(event_id: __import__("uuid").UUID):
    from video_analytics.api.evidence import root
    return {"snapshot": (root() / f"{event_id}.jpg").is_file(),
            "clip": (root() / f"{event_id}.avi").is_file()}


@router.get("/evidence/{event_id}/{kind}")
def evidence_file(event_id: __import__("uuid").UUID, kind: str):
    from video_analytics.api.evidence import root
    from fastapi.responses import FileResponse
    if kind not in ("snapshot", "clip"):
        raise HTTPException(404, "Unknown evidence type")
    ext = "jpg" if kind == "snapshot" else "avi"
    path = root() / f"{event_id}.{ext}"
    if not path.is_file():
        raise HTTPException(404, "Evidence unavailable or expired")
    return FileResponse(path, media_type="image/jpeg" if kind == "snapshot" else "video/x-msvideo",
                        filename=f"{event_id}.{ext}" if kind == "clip" else None,
                        headers={"Cache-Control": "no-store"})
