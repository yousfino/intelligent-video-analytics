
from dataclasses import dataclass

import numpy as np

from .detectors.base import BaseDetector
from .events import EventLogger
from .tracker import ByteTrackTracker
from .zones import RestrictedZone
from .zone_set import members
import time

from .monitoring import PerformanceMonitor, PerformanceSnapshot


@dataclass
class PipelineResult:
    tracks: object
    inside_ids: set[int]
    events: list[dict]
    performance: PerformanceSnapshot | None = None


class AnalyticsPipeline:
    def __init__(
        self,
        detector: BaseDetector,
        tracker: ByteTrackTracker,
        zone: RestrictedZone,
        logger: EventLogger,
        model_name: str,
    ):
        self.detector = detector
        self.tracker = tracker
        self.zone = zone
        self.logger = logger
        self.model_name = model_name
        self.monitor = PerformanceMonitor(window_size=30)

    
    def process_frame(
        self,
        frame: np.ndarray,
        frame_number: int,
    ) -> PipelineResult:
        height, width = frame.shape[:2]

        # Detection
        start = time.perf_counter()
        detections = self.detector.detect(frame)
        detection_ms = (
            time.perf_counter() - start
        ) * 1000.0

        # Tracking
        start = time.perf_counter()
        tracks = self.tracker.update(detections)
        tracking_ms = (
            time.perf_counter() - start
        ) * 1000.0

        # Zone analytics and event logging
        start = time.perf_counter()

        inside_ids = set()
        events = []
        for zone in members(self.zone):
            if not getattr(zone, "enabled", True):
                continue
            current = set()
            if tracks.tracker_id is not None:
                for box, track_id in zip(tracks.xyxy, tracks.tracker_id):
                    x1, y1, x2, y2 = map(int, box)
                    if zone.contains((int((x1 + x2) / 2), y2), width, height):
                        current.add(int(track_id))
            inside_ids.update(current)
            for track_id in sorted(zone.update(current)):
                events.append(self.logger.log_intrusion(
                    zone=zone.name, track_id=track_id,
                    frame_number=frame_number, model=self.model_name,
                ))

        analytics_ms = (
            time.perf_counter() - start
        ) * 1000.0

        performance = self.monitor.record(
            detection_ms=detection_ms,
            tracking_ms=tracking_ms,
            analytics_ms=analytics_ms,
        )

        return PipelineResult(
            tracks=tracks,
            inside_ids=inside_ids,
            events=events,
            performance=performance,
        )


    def reset(self):
        self.tracker.reset()
        for zone in members(self.zone):
            if hasattr(zone, 'reset'):
                zone.reset()
            else:
                zone.active_ids.clear()
