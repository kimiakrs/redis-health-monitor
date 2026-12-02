# Redis Health Monitor

A Python service that monitors Redis availability and exposes its latest observations over HTTP. It sends Redis `PING` commands, raises an alert after three consecutive failures, and logs recovery when Redis responds again. Docker Compose runs Redis and the monitor locally.

## Quick start

Requirements: Docker with the Compose plugin and `curl`. Running the Python tests also requires Python 3.10 or later on the host.

```bash
git clone https://github.com/kimiakrs/redis-health-monitor.git
cd redis-health-monitor

docker compose -f compose.yaml -f compose.api.yaml up -d redis monitor
curl -fsS http://127.0.0.1:8081/healthz
curl -fsS http://127.0.0.1:8081/status
```

`compose.yaml` defines the services. The `compose.api.yaml` override publishes the monitor's HTTP port on `127.0.0.1:8081`. Reuse both files when managing this stack.

## HTTP endpoints

| Method and path | Response |
| --- | --- |
| `GET /healthz` | HTTP 200 with `{"status":"ok"}` while the HTTP server is responding, including during a Redis outage. |
| `GET /status` | HTTP 200 with the monitor's latest Redis observation. Read the JSON `status` field to determine Redis availability. |
| Other GET paths | HTTP 404. |

`/status` reports `unknown` before the first check, `up` after a successful check, `down` after a failed check, or `stale` when the last check is older than the configured freshness limit.

The response includes the Redis host and port, UTC timestamps for the last check and last successful check, `consecutive_failures`, `alert_active`, and `current_outage_seconds`. The outage duration starts at the first observed failure. A successful check resets the failure count to zero, clears the alert, and sets the duration back to JSON `null`.

## Observe an outage and recovery

Use a local test stack. In one terminal, follow the monitor logs.

```bash
docker compose -f compose.yaml -f compose.api.yaml logs -f monitor
```

In another terminal, stop Redis and query the API once an `ALERT` appears in the logs.

```bash
docker compose -f compose.yaml -f compose.api.yaml stop redis
# Wait for the ALERT log before reading /status.
curl -fsS http://127.0.0.1:8081/status
curl -fsS http://127.0.0.1:8081/healthz
docker compose -f compose.yaml -f compose.api.yaml start redis
```

After the `RECOVERED` log, query `/status` again to see the reset fields. The monitor waits two seconds between checks. Connection attempts can add to the time needed to reach the alert threshold.

## Configuration

| Environment variable | Default | Purpose |
| --- | --- | --- |
| `REDIS_HOST` | `redis` | Redis hostname. |
| `REDIS_PORT` | `6379` | Redis TCP port. |
| `API_PORT` | `8081` | HTTP listen port inside the monitor container. |
| `STATUS_STALE_AFTER` | `30` | Seconds after which the latest check is considered stale. |
| `WEBHOOK_URL` | Empty | Optional HTTP endpoint for outage and recovery events. |

The Compose file supplies the Redis address, API port, and freshness limit directly. Update the service configuration and the port mapping together if you change the API port.

To enable notifications, set `WEBHOOK_URL` to an endpoint reachable from the monitor container before running Compose. The monitor sends JSON POST requests with event names `redis_unavailable` and `redis_recovered`. Delivery errors are logged and monitoring continues.

## Tests

Run commands from the repository root.

| Test | What it verifies |
| --- | --- |
| [Webhook unit tests](tests/test_notifications.py) | Notifications can be disabled, successful delivery uses the expected request, and delivery errors are logged. |
| [Status API integration tests](tests/test_status_api.py) | The API responds, healthy Redis has reset outage fields, and stopping Redis triggers an alert at the failure threshold. Test cleanup starts Redis again. |
| [Shell outage scenario](scripts/test-outage.sh) | An isolated Compose stack logs the initial healthy state, raises an alert during an outage, and logs recovery after Redis restarts. |

```bash
python3 -m unittest discover -s tests -p 'test_notifications.py' -v

# Start the Quick start stack first. This suite briefly stops its Redis service.
python3 -m unittest discover -s tests -p 'test_status_api.py' -v

# Creates and cleans up its own Compose stack.
bash scripts/test-outage.sh
```

[GitHub Actions](.github/workflows/check.yaml) checks Python and Bash syntax, validates the base Compose configuration, and runs the shell outage scenario. Run the Python suites locally with the commands above.

## Stop the local stack

```bash
docker compose -f compose.yaml -f compose.api.yaml down
```
