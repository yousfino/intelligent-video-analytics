"""Bounded local evidence storage. Clips are sampled MJPEG AVI."""
import logging
import os
import time
import uuid
from collections import deque
from pathlib import Path
from queue import Queue, Full
from threading import Thread, Event
import cv2
import numpy as np

logger = logging.getLogger(__name__)

def root():
    return Path(os.getenv("ANALYTICS_EVIDENCE_DIR", "outputs/evidence"))

class EvidenceRecorder:
    def __init__(self, directory=None, fps=5, pre_seconds=3, post_seconds=3):
        self.directory = Path(directory) if directory is not None else root()
        self.retention_days = 7
        self.storage_mib = 1024
        self.fps = fps
        self.pre_seconds = pre_seconds
        self.post_seconds = post_seconds
        self.history = deque(maxlen=fps * pre_seconds)
        self.pending = {}
        self.last_sample = -1e9
        self.queue = Queue(maxsize=8)
        self.stopping = Event()
        self.thread = Thread(target=self._write_loop, daemon=True)

    def start(self):
        self.directory.mkdir(parents=True, exist_ok=True)
        self.thread.start()

    def reset(self):
        self.history.clear()
        self.pending.clear()
        self.last_sample = -1e9

    def observe(self, jpeg, events, now=None):
        now = time.monotonic() if now is None else now
        if not jpeg:
            return
        sampled = now - self.last_sample >= 1 / self.fps
        if sampled:
            self.last_sample = now
            for key, (deadline, frames) in list(self.pending.items()):
                frames.append(jpeg)
                if now >= deadline or len(frames) >= self.fps * (self.pre_seconds + self.post_seconds + 1):
                    self._enqueue(("clip", key, frames))
                    del self.pending[key]
            self.history.append(jpeg)
        for event in events:
            key = str(uuid.UUID(event["id"]))
            self._enqueue(("snapshot", key, jpeg))
            if len(self.pending) < 8:
                self.pending[key] = (now + self.post_seconds, list(self.history) or [jpeg])

    def _enqueue(self, item):
        try:
            self.queue.put_nowait(item)
        except Full:
            logger.warning("Evidence queue full; dropping %s", item[0])

    def _write_loop(self):
        from queue import Empty
        last_cleanup = -1e9
        while not self.stopping.is_set() or not self.queue.empty():
            try:
                if time.monotonic() - last_cleanup > 300:
                    self.cleanup()
                    last_cleanup = time.monotonic()
                kind, key, data = self.queue.get(timeout=.2)
            except Empty:
                continue
            except Exception:
                logger.exception("Evidence cleanup failed")
                self.stopping.wait(1)
                continue
            try:
                if kind == "snapshot":
                    tmp = self.directory / (key + ".tmp")
                    tmp.write_bytes(data)
                    tmp.replace(self.directory / (key + ".jpg"))
                else:
                    self.write_clip(key, data)
            except Exception:
                logger.exception("Evidence write failed")
            finally:
                self.queue.task_done()

    def write_clip(self, key, frames):
        first = cv2.imdecode(np.frombuffer(frames[0], np.uint8), cv2.IMREAD_COLOR)
        if first is None:
            return
        h, w = first.shape[:2]
        tmp = self.directory / (key + ".partial.avi")
        writer = cv2.VideoWriter(str(tmp), cv2.VideoWriter_fourcc(*"MJPG"), self.fps, (w,h))
        try:
            if not writer.isOpened():
                raise RuntimeError("MJPEG encoder unavailable")
            for jpeg in frames:
                image = cv2.imdecode(np.frombuffer(jpeg, np.uint8), cv2.IMREAD_COLOR)
                if image is not None:
                    writer.write(cv2.resize(image, (w,h)))
        finally:
            writer.release()
        tmp.replace(self.directory / (key + ".avi"))

    def cleanup(self):
        cutoff = time.time() - self.retention_days * 86400
        entries = []
        for path in self.directory.iterdir():
            if path.is_file() and path.suffix in (".jpg", ".avi", ".tmp"):
                stat = path.stat()
                if stat.st_mtime < cutoff:
                    path.unlink(missing_ok=True)
                else:
                    entries.append((stat.st_mtime, stat.st_size, path))
        total = sum(x[1] for x in entries)
        for _, size, path in sorted(entries):
            if total <= self.storage_mib * 1024 ** 2:
                break
            path.unlink(missing_ok=True)
            total -= size

    def stop(self):
        self.pending.clear()
        self.stopping.set()
        if self.thread.is_alive():
            self.thread.join(5)
