import pytest
from video_analytics.api.browser_source import BrowserSource

def test_latest_frame_and_stop():
    source = BrowserSource()
    token = source.start()
    assert source.submit(token, "first")
    assert source.submit(token, "second")
    assert source.take() == (True, "second")
    assert source.take() == (True, None)
    assert source.stop(token)
    assert source.take() == (False, None)

def test_exclusive_lease():
    source = BrowserSource()
    token = source.start()
    with pytest.raises(ValueError):
        source.start()
    assert not source.submit("wrong", "frame")
    assert not source.stop("wrong")
    assert source.stop(token)

def test_expiry():
    source = BrowserSource(timeout=0)
    token = source.start()
    assert not source.submit(token, "frame")
    assert source.take() == (False, None)
