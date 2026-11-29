from video_analytics.zone_set import ManagedZone
from video_analytics.api.surveillance import ZoneInput, build_zones, persist_zones, ZoneCollection
import pytest

def test_debounce():
    z = ManagedZone("a", [[0,0],[1,0],[1,1]])
    assert z.update({1}) == set()
    assert z.update({1}) == {1}
    for _ in range(4):
        assert z.update(set()) == set()
    assert z.update({1}) == set()
    for _ in range(5):
        z.update(set())
    assert z.update({1}) == set()
    assert z.update({1}) == {1}

def test_persistence(tmp_path):
    values = [ZoneInput(name="a",points=[(0,0),(1,0),(1,1)],enabled=False)]
    path = tmp_path / "settings" / "zones.json"
    persist_zones(path, build_zones(values))
    assert ZoneCollection.model_validate_json(path.read_text()).zones == values

def test_duplicate_names():
    z = ZoneInput(name="a",points=[(0,0),(1,0),(1,1)])
    with pytest.raises(ValueError):
        build_zones([z,z])

def test_intersection():
    z = ZoneInput(name="a",points=[(0,0),(1,1),(0,1),(.8,0)])
    with pytest.raises(ValueError):
        build_zones([z])
