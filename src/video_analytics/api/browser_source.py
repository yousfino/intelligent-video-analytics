"""Bounded, leased browser frame source; one active browser at a time."""
import secrets
import threading
import time

class BrowserSource:
    def __init__(self, timeout=5):
        self.lock = threading.Lock()
        self.timeout = timeout
        self.token = None
        self.deadline = 0
        self.latest = None

    def start(self):
        with self.lock:
            if self.token and time.monotonic() < self.deadline:
                raise ValueError("Browser source already active")
            self.token = secrets.token_urlsafe(24)
            self.deadline = time.monotonic() + self.timeout
            self.latest = None
            return self.token

    def submit(self, token, frame):
        with self.lock:
            if not self.token or token != self.token or time.monotonic() >= self.deadline:
                return False
            self.latest = frame
            self.deadline = time.monotonic() + self.timeout
            return True

    def stop(self, token):
        with self.lock:
            if not self.token or token != self.token:
                return False
            self.token = None
            self.latest = None
            return True

    def take(self):
        with self.lock:
            if not self.token or time.monotonic() >= self.deadline:
                self.token = None
                self.latest = None
                return False, None
            frame, self.latest = self.latest, None
            return True, frame
