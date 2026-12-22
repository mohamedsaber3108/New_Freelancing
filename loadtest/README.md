# Load tests

Status: **nothing here has been run.** The build host has no k6 and there is no staging stack
attached to it. See `RESULTS.md`, which says NOT RUN and holds the table the owner fills in.
Step-by-step commands for a staging run: `docs/perf/RUNBOOK.md`.

Run these against a local stack or a staging copy only. The k6 scripts refuse any `BASE_URL`
that is not `localhost`, `127.0.0.1` or a host containing `staging`. `ws_load.py` refuses the
production host and needs `--staging-confirmed`.

## What is where

| File | What it does |
|---|---|
| `deploy/load/catalog.js` | public read paths: lists, health |
| `deploy/load/search.js` | public search |
| `deploy/load/auth.js` | login (2 VUs, the endpoint is throttled) |
| `deploy/load/register.js`, `deploy/load/flows.js` | sign-up, proposal, fund (mock gateway), chat over HTTP |
| `loadtest/ws500.js` | k6: 500 sockets on `/ws/`, held 60 s, counts drops |
| `scripts/loadtest/ws_load.py` | Python (standard library): 500 sockets plus 50 messages per second, reports p50/p95/p99 delivery time |
| `scripts/loadtest/local_setup.py` | creates users and a conversation for a local run |

## Install k6

Use the official package for your OS (https://grafana.com/docs/k6/latest/set-up/install-k6/).
Check with `k6 version`. Record the version in `RESULTS.md`.

## Commands

Replace the host with your staging host. `LOAD_EMAIL` and `LOAD_PASSWORD` are a staging test user.

```
k6 run -e BASE_URL=https://staging.example.com deploy/load/catalog.js
k6 run -e BASE_URL=https://staging.example.com deploy/load/search.js
k6 run -e BASE_URL=https://staging.example.com -e LOAD_EMAIL=load@example.com -e LOAD_PASSWORD=... deploy/load/auth.js
```

500 sockets (k6), held 60 s after a 20 s ramp:

```
k6 run -e BASE_URL=https://staging.example.com -e LOAD_EMAIL=load@example.com -e LOAD_PASSWORD=... -e CONVERSATION_ID=<uuid> -e SOCKETS=500 -e HOLD_SECONDS=60 loadtest/ws500.js
```

500 sockets plus message delivery time (Python). The tokens file has one access token per line;
tokens last 15 minutes. Raise the throttles on staging first with
`deploy/load/staging-throttles.override.yml`, or the senders get 429 (full steps: `docs/perf/RUNBOOK.md`):

```
python scripts/loadtest/ws_load.py --base https://staging.example.com --conversation <uuid> --tokens-file tokens.txt --sockets 500 --rate 50 --duration 60 --staging-confirmed
```

## Pass thresholds

Same numbers as in `RESULTS.md`. k6 fails the run (exit code 99) when a threshold in the script is crossed.

| Check | Pass when |
|---|---|
| HTTP p95 (catalog, search, login) | under 800 ms |
| HTTP error rate | under 1% |
| Sockets reaching `subscribed` | at least 99% of 500 |
| Socket drops during the hold | at most 5 of 500 |
| WebSocket handshake p95 | under 1000 ms |
| Message delivery p95 (`ws_load.py`) | under 300 ms |

## Notes

- A drop is a socket that closes or errors before the hold time ends.
- Login is throttled. `ws500.js` logs in once and shares the token, so keep a run under 15 minutes.
- One generator machine may run out of file descriptors or CPU before the server does. Run
  `ulimit -n 4096` first and note the generator size in `RESULTS.md`.
