"""Local development notification sink; not an external delivery service."""
import json
import logging
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger("alert-webhook")


class Handler(BaseHTTPRequestHandler):
    def setup(self):
        super().setup()
        self.connection.settimeout(10)

    def respond(self, code, payload):
        body = json.dumps(payload).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path == "/health":
            self.respond(200, {"status": "healthy"})
        else:
            self.respond(404, {"error": "Not found"})

    def do_POST(self):
        if self.path not in {"/critical", "/warning", "/default"}:
            self.respond(404, {"error": "Unknown receiver"})
            return
        try:
            size = int(self.headers.get("Content-Length", "0"))
            if not 0 < size <= 1048576:
                raise ValueError("Invalid size")
            payload = json.loads(self.rfile.read(size))
            if not isinstance(payload, dict):
                raise ValueError("Expected object")
            alerts = payload.get("alerts")
            if not isinstance(alerts, list) or not all(isinstance(a, dict) for a in alerts):
                raise ValueError("Invalid alerts")
            if payload.get("status") not in {"firing", "resolved"}:
                raise ValueError("Invalid status")
        except (ValueError, TypeError, TimeoutError):
            self.respond(400, {"error": "Invalid notification"})
            return
        logger.info("ALERT_NOTIFICATION %s", json.dumps({
            "route": self.path, "receiver": payload.get("receiver"),
            "status": payload["status"], "alerts": alerts,
            "alert_count": len(alerts),
        }))
        self.respond(200, {"status": "accepted", "alert_count": len(alerts)})


if __name__ == "__main__":
    with ThreadingHTTPServer(("0.0.0.0", 8080), Handler) as server:
        server.serve_forever()
