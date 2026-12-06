# Sprint 7 initial frontend acceptance

This is an initial local-only UI, not the full Sprint 7 roadmap. It includes overview, annotated MJPEG preview, single runtime polygon editing, event filtering/pagination, and read-only source/settings pages. No browser upload, clip recording, authentication, WebSocket notifications, persistent zone edits or multiple zones yet.

Use the existing five GPU compose files plus compose.frontend.yaml. Set existing passwords and ANALYTICS_MODEL=rfdetr. Run docker compose with these files up -d --build --wait. Open http://localhost:8088. Verify live preview, redraw polygon, apply and inspect live overlay, filter events, and run existing verify_stack.ps1 and Python regression tests. Restart restores configs/zones.json. Do not expose this unauthenticated service beyond localhost. Preview encoding is throttled to approximately 6.7 FPS; measure inference overhead locally.
