# Capacity (spec 13 task 10)

Status: **not measured yet.** k6 is not installed on the build host and the scripts must never
run against the live site, so no requests-per-second figure is claimed here. The run before each
release is an owner step against staging: `DEPLOY.md` Step 3b.

## Scenarios (all under `deploy/load/`)

| Script | Covers | Needs |
|---|---|---|
| `catalog.js` | public browse (lists, health) | `BASE_URL` |
| `search.js` | public search | `BASE_URL` |
| `auth.js` | login (2 VUs, the endpoint is throttled) | staging test user |
| `register.js` | sign-up (one account every 13 s, below the 5 per minute throttle) | staging only |
| `flows.js` | proposal send, fund (mock gateway), chat | staging test user and seeded ids |

`BASE_URL` must be localhost or a host containing `staging`; any other value stops the script.
Thresholds in every script: p95 under 800 ms, error rate under 1%.

## How to record a run

```
k6 run -e BASE_URL=http://localhost:8000 deploy/load/search.js
```

Add a dated section below per run: commit sha, host size (vCPU, RAM), script, peak VUs,
measured RPS at the p95 threshold, and what saturated first (CPU, db connections, workers).

## Next scaling step (a plan, not a measurement)

1. Enable the `pooling` profile (pgbouncer) when `pg_stat_activity` approaches `max_connections`.
2. Raise the web worker count before adding hosts.
3. Move Postgres and Redis to managed services when one host's RAM is the limit.

## Results

None recorded.
