"""Single-worker local surveillance interface."""
import threading
import time
import math
import json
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
    points: list[tuple[float, float]] = Field(min_length=3, max_length=64)


def validate_zone(value):
    points = value.points
    if any(not math.isfinite(v) or not 0 <= v <= 1 for p in points for v in p):
        raise ValueError("Coordinates must be between zero and one")
    if len(set(points)) != len(points):
        raise ValueError("Vertices must be distinct")
    if abs(cv2.contourArea(np.array(points, dtype=np.float32))) < 0.0001:
        raise ValueError("Polygon area is too small")
    return RestrictedZone(value.name, [list(p) for p in points])


class Preview:
    def __init__(self):
        self.lock = threading.Lock()
        self.jpeg = None
        self.raw = None
        self.updated = 0.0
        self.zone = None
        self.pending = None
        self.last_publish = 0.0

    def configure(self, zone):
        with self.lock:
            self.zone = zone
            self.pending = None

    def apply(self, pipeline):
        with self.lock:
            if self.pending is not None:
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
        cv2.polylines(image, [zone.polygon(w, h)], True, (0, 0, 255), 2)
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


@router.get("/zone")
def get_zone(request: Request):
    state = preview(request)
    with state.lock:
        zone = state.pending or state.zone
        if zone is None:
            raise HTTPException(503, "Zone unavailable")
        return {"name": zone.name, "points": zone.normalized_points, "pending": state.pending is not None}


@router.put("/zone")
def put_zone(value: ZoneInput, request: Request):
    state = preview(request)
    try:
        zone = validate_zone(value)
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
    with state.lock:
        if state.zone is None:
            raise HTTPException(503, "Zone unavailable")
        state.pending = zone
    return {"name": zone.name, "points": zone.normalized_points, "pending": True}
