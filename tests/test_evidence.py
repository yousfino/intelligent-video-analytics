import uuid
import time
from video_analytics.api.evidence import EvidenceRecorder

def test_snapshot(tmp_path):
    recorder = EvidenceRecorder(tmp_path)
    recorder.start()
    key = str(uuid.uuid4())
    recorder.observe(b"jpeg", [{"id":key}], now=1)
    recorder.stop()
    assert (tmp_path / (key + ".jpg")).read_bytes() == b"jpeg"

def test_reset(tmp_path):
    recorder = EvidenceRecorder(tmp_path)
    recorder.observe(b"jpeg", [{"id":str(uuid.uuid4())}], now=1)
    assert recorder.pending
    recorder.reset()
    assert not recorder.pending and not recorder.history

def test_retention(tmp_path):
    import os
    path = tmp_path / "old.jpg"
    path.write_bytes(b"old")
    old = time.time() - 8 * 86400
    os.utime(path, (old, old))
    EvidenceRecorder(tmp_path).cleanup()
    assert not path.exists()
