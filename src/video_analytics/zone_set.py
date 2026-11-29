"""Runtime collection of independently tracked restricted polygons."""
from dataclasses import dataclass, field
from .zones import RestrictedZone

@dataclass
class ManagedZone(RestrictedZone):
    enabled: bool = True
    missing: dict = field(default_factory=dict)
    entering: dict = field(default_factory=dict)
    exit_frames: int = 5
    entry_frames: int = 2

    def update(self, inside_ids):
        entered = set()
        for tid in list(self.active_ids):
            if tid in inside_ids:
                self.missing.pop(tid, None)
            else:
                self.missing[tid] = self.missing.get(tid, 0) + 1
                if self.missing[tid] >= self.exit_frames:
                    self.active_ids.remove(tid)
                    self.missing.pop(tid)
        for tid in list(self.entering):
            if tid not in inside_ids:
                self.entering.pop(tid)
        for tid in inside_ids - self.active_ids:
            self.entering[tid] = self.entering.get(tid, 0) + 1
            if self.entering[tid] >= self.entry_frames:
                self.active_ids.add(tid)
                self.entering.pop(tid)
                entered.add(tid)
        return entered

    def reset(self):
        self.active_ids.clear()
        self.missing.clear()
        self.entering.clear()

    def payload(self):
        return {"name": self.name, "points": self.normalized_points, "enabled": self.enabled}


@dataclass
class ZoneSet:
    zones: list[ManagedZone]

    def reset(self):
        for zone in self.zones:
            zone.reset()


def members(zone):
    return zone.zones if isinstance(zone, ZoneSet) else [zone]
