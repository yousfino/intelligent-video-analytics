import pytest
from pydantic import ValidationError
from video_analytics.api.interactive import Interactive, Settings

def test_settings_persist(tmp_path):
    s = Interactive(tmp_path)
    s.load()
    s.configure(Settings(entry_frames=4))
    other = Interactive(tmp_path)
    other.load()
    assert other.settings.entry_frames == 4

def test_invalid_settings():
    with pytest.raises(ValidationError):
        Settings(exit_frames=0)

def test_job_history(tmp_path):
    s = Interactive(tmp_path)
    s.load()
    s.register("test", "video.mp4")
    s.record("test", [{"id":"event"}])
    other = Interactive(tmp_path)
    other.load()
    assert other.jobs["test"]["intrusions"] == 1

def test_alert_buffer(tmp_path):
    s = Interactive(tmp_path)
    for i in range(110):
        s.record(None, [{"id":str(i)}])
    assert len(s.alerts) == 100
    assert s.alerts[-1]["sequence"] == 110
