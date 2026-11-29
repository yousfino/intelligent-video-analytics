# Sprint 6 final acceptance (Windows PowerShell)

Run from the repository root. Keep existing PostgreSQL and Grafana passwords; do not reset volumes. Ensure the input video, trained weights and migrated production/test databases exist.

1. Set POSTGRES_PASSWORD and GRAFANA_ADMIN_PASSWORD in your shell using Read-Host. Set ANALYTICS_MODEL=rfdetr (or yolo). Run scripts/start_stack.ps1 -Gpu. Omit -Gpu for CPU YOLO.
2. Run scripts/verify_stack.ps1. All checks must pass. Inspect both Grafana dashboards at localhost:3000, Prometheus at localhost:9090/alerts and Alertmanager at localhost:9093.
3. Run promtool check config on both monitoring configurations, promtool test rules on monitoring/tests/analytics-alerts.test.yml and amtool check-config on monitoring/alertmanager/alertmanager.yml using the pinned images.
4. Test critical and warning synthetic alerts via POST /api/v2/alerts, inspect docker logs iva-alert-webhook, resubmit identical labels and verify no duplicate firing notification. Resolve by posting identical labels with endsAt set to current UTC time. Verify resolved notifications. Test inhibition with DatabaseWriterDead and DatabaseWriterUnhealthy sharing application, environment and instance labels.
5. Stop only iva-api in the local development stack; wait 60 seconds and verify AnalyticsAPIDown firing in Prometheus, Alertmanager and webhook logs. Always restart iva-api afterwards. Verify readiness and resolved notification. Avoid a repeat PostgreSQL outage because events can be lost.
6. Run the Python suite with PYTHONPATH=src, POSTGRES_HOST=127.0.0.1, POSTGRES_PORT=5435, POSTGRES_USER=analytics, POSTGRES_DB=video_analytics_test, POSTGRES_PASSWORD set, ANALYTICS_DATABASE_ENABLED=false and ANALYTICS_WATCHDOG_ENABLED=false. Expect at least the existing 111 passing tests. Restore deployment environment afterwards.
7. Inspect Docker published ports, container security options, GPU availability and git diff. Do not merge if any required check fails.

See deployment-security.md for limitations. The webhook is a local log sink; no external notification delivery or durable event replay is implemented.
