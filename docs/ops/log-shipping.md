# Log shipping (Spec 13 task 5)

Status: **off by default.** The app writes JSON lines to stdout. Nothing leaves the server unless
you run a collector and point it at the output. No collector is installed by this repository.

## What every request logs

One line per request from the logger `usam.access`:

| Field | Meaning |
| --- | --- |
| `route` | URL name or view name, for example `consultation-pay`. Never the raw path, so no ids and no query string. |
| `method`, `status` | HTTP method and response status. |
| `latency_ms` | Time spent in the Django stack for this request. |
| `user_hash` | First 16 hex characters of HMAC-SHA256(`SECRET_KEY`, user id). Empty for anonymous requests. The raw id, name and e-mail are never logged. |
| `request_id`, `correlation_id` | Same values as the `X-Request-ID` and `X-Correlation-ID` response headers. |

Switch the access line off with `ACCESS_LOG_ENABLED=false`. Changing `SECRET_KEY` changes every
`user_hash`, so rotate it knowingly.

## Settings

| Variable | Default | Effect |
| --- | --- | --- |
| `LOG_FORMAT` | `json` | `verbose` gives readable text for development. |
| `ACCESS_LOG_ENABLED` | `true` | One `usam.access` line per request. |
| `LOG_FILE_PATH` | empty (off) | When set, the same JSON lines are also written to this file (reopened after logrotate). The directory must exist and be writable by the app user. |

## Option A: stdout to a collector (containers)

Docker keeps stdout of each container. Point a collector at the Docker log driver or at the
container files, for example Vector or Fluent Bit reading `/var/lib/docker/containers/*/*-json.log`,
parse each line as JSON, and send it to your log store. Example Vector source and sink:

```toml
[sources.usam]
type = "docker_logs"
include_containers = ["usam-backend"]

[transforms.parse]
type = "remap"
inputs = ["usam"]
source = '. = parse_json!(.message)'

[sinks.store]
type = "loki"            # or elasticsearch, datadog_logs, ...
inputs = ["parse"]
endpoint = "https://YOUR-LOG-STORE"
encoding.codec = "json"
labels.app = "usam"
```

## Option B: file tailed by an agent (VM)

1. Set `LOG_FILE_PATH=/var/log/usam/app.jsonl` and create the directory for the app user.
2. Add a logrotate rule (daily, keep 14, `copytruncate` not needed: the handler reopens).
3. Point the agent at the file with a JSON parser.

## Needs the owner (BLOCKED-OWNER)

The log store itself (Loki, Elasticsearch, a hosted service), its address, its credentials and the
retention period. Nothing here chooses or pays for one. Keep the retention inside the privacy
policy period: `user_hash` is a pseudonym, not anonymous data.
