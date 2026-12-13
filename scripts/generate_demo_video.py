"""Generate a synthetic starter MP4, not real surveillance footage."""
import argparse
from pathlib import Path
import cv2
import numpy as np

def make_video(output: Path, frames: int = 90, fps: int = 15) -> None:
    output.parent.mkdir(parents=True, exist_ok=True)
    writer = cv2.VideoWriter(str(output), cv2.VideoWriter_fourcc(*"mp4v"),
                             fps, (640, 360))
    if not writer.isOpened():
        raise RuntimeError("OpenCV cannot create MP4")
    try:
        for index in range(frames):
            img = np.full((360, 640, 3), (32, 42, 57), dtype=np.uint8)
            cv2.rectangle(img, (90 + index * 2, 120),
                          (150 + index * 2, 290), (100, 180, 230), -1)
            cv2.rectangle(img, (390, 75), (580, 315), (60, 80, 125), 2)
            cv2.putText(img, "SYNTHETIC STARTUP TEST - NO PEOPLE",
                        (16, 36), cv2.FONT_HERSHEY_SIMPLEX, .62,
                        (245, 245, 245), 2)
            writer.write(img)
    finally:
        writer.release()
    reader = cv2.VideoCapture(str(output))
    try:
        ok, _ = reader.read()
        if not ok:
            raise RuntimeError(f"Cannot read generated video: {output}")
    finally:
        reader.release()
    print(f"Validated {output}: {frames} frames at {fps} FPS")

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    make_video(parser.parse_args().output)
