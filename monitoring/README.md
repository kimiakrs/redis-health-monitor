# Prometheus lab

Run from the repository root:

```bash
docker compose -f compose.yaml -f compose.api.yaml config --quiet
docker compose -f compose.yaml -f compose.api.yaml run --rm --no-deps --entrypoint promtool prometheus check config /etc/prometheus/prometheus.yaml
docker compose -f compose.yaml -f compose.api.yaml up -d redis monitor prometheus
curl -fsS http://127.0.0.1:9091/-/ready
```

Open http://VM_IP:9091 from a machine that can reach the VM. The port is published on VM interfaces for this local lab; this is not an authenticated public Internet deployment.

The active configuration is monitoring/prometheus.yaml. Prometheus scrapes monitor:8081/metrics every 5 seconds with a 3-second timeout. The Docker hostname monitor is resolved inside the Compose network, not by the Mac browser.

In Targets, redis-monitor should be UP. Query `up{job="redis-monitor"}` to check scraping and `redis_monitor_redis_up{job="redis-monitor"}` to check Redis. Choose local/browser time, a recent graph range, and automatic refresh if desired. During a Redis outage, the former remains 1 while the latter becomes 0.

Metrics are stored in the prometheus_data named volume at /prometheus. Retention is 7 days or the size threshold, whichever applies first. The 512MB retention size is not a hard cap on all disk usage; WAL and other files also consume space.

To check persistence, note a historical sample, recreate only Prometheus, then query a time range containing the old sample:

```bash
docker compose -f compose.yaml -f compose.api.yaml up -d --force-recreate prometheus
```

Stop the stack with `docker compose -f compose.yaml -f compose.api.yaml down`. Do not add `-v` if you want to retain historical metrics. Inspect logs with `docker compose -f compose.yaml -f compose.api.yaml logs --tail=50 prometheus`.
