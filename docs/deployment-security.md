# Local deployment security

The supported deployment is single-host and loopback-only. API, PostgreSQL, Prometheus, Grafana and Alertmanager publish only to 127.0.0.1. The webhook has no published port. Do not expose these endpoints to the Internet or LAN without an authenticated TLS reverse proxy and access controls. The API, Prometheus and Alertmanager do not provide application-level authentication in this configuration.

API and monitoring services drop Linux capabilities and disallow privilege escalation. The webhook runs as a non-root user with a read-only filesystem and bounded Docker logs. PostgreSQL retains its image defaults for initialization. GPU compatibility must be verified locally.

Set POSTGRES_PASSWORD and GRAFANA_ADMIN_PASSWORD in the launching shell; never commit credentials. Environment variables remain visible to Docker administrators. Changing these variables does not rotate existing database or Grafana credentials. Use unique passwords and rotate through the corresponding service.

Protect Docker access, local video files, event logs and database backups. Use encrypted storage and a retention policy appropriate to your deployment. Do not use docker compose down -v or --remove-orphans during normal maintenance.

This is a development baseline, not a security certification. TLS, remote authentication, image vulnerability scanning, secret management, durable event replay and external notification delivery require additional work before public deployment.
