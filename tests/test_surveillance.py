import pytest
from video_analytics.api.surveillance import Preview, ZoneInput, validate_zone

def test_zone_validation():
    zone = validate_zone(ZoneInput(name="test", points=[(0,0), (1,0), (1,1)]))
    assert zone.contains((50, 20), 100, 100)

@pytest.mark.parametrize("points", [[(0,0),(0,0),(1,1)], [(0,0),(2,0),(1,1)], [(0,0),(.5,.5),(1,1)]])
def test_invalid_zone(points):
    with pytest.raises(ValueError):
        validate_zone(ZoneInput(name="test", points=points))

def test_empty_preview():
    assert Preview().frame() is None
