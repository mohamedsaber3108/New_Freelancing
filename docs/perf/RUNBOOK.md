# Load test runbook (staging only)

Status: **NOT RUN.** Nothing in this runbook has been run yet: the build host has no k6 and no
staging stack. Results go in `loadtest/RESULTS.md`, and stay `NOT RUN` until a real run is
recorded there.

> **Never run any of this against the live site** (`freelancing-platform.usamif.com`). The k6
> scripts refuse any `BASE_URL` that is not `localhost`, `127.0.0.1` or a host name containing
> `staging`. `scripts/loadtest/ws_load.py` refuses the production host and needs
> `--staging-confirmed`. Do not edit those guards to get past them.

## Targets (pass when)

| Check | Target | Where it is enforced |
|---|---|---|
| HTTP p95, every k6 scenario | under 800 ms | `deploy/load/common.js` `thresholds` |
| HTTP error rate | under 1% | `deploy/load/common.js` `thresholds` |
| Concurrent sockets | 500 held 60 s, at least 99% reach `subscribed`, at most 5 drops | `loadtest/ws500.js` |
| WebSocket handshake p95 | under 1000 ms | `loadtest/ws500.js` |
| Chat messages | 50 messages per second for 60 s across 500 sockets, delivery p95 under 300 ms | `scripts/loadtest/ws_load.py` |

k6 exits with code 99 when a threshold is crossed. That is a failed run, not a tool error.

## Scenarios

| Scenario | Script | What it needs |
|---|---|---|
| Public browse | `deploy/load/catalog.js` | `BASE_URL` |
| Search (header `GET /api/v1/search` and marketplace `POST /api/v1/discovery/search`) | `deploy/load/search.js` | `BASE_URL` |
| Register | `deploy/load/register.js` | `BASE_URL`; creates 12 test accounts `load-...@example.test` |
| Login | `deploy/load/auth.js` | a staging test user |
| Proposal send, fund (mock gateway), chat over HTTP | `deploy/load/flows.js` | a staging test user and seeded ids, see Step 3 |
| 500 sockets | `loadtest/ws500.js` | a staging test user and a conversation id |
| 500 sockets plus 50 messages per second | `scripts/loadtest/ws_load.py` | a tokens file and a conversation id |

## Step 0. Tools on the load generator (not on the server)

k6 is one binary with no extra packages: `ws500.js` uses only the built-in modules `k6/http`,
`k6/ws` and `k6/metrics`, so nothing is installed with npm. Install k6 from the official page
(https://grafana.com/docs/k6/latest/set-up/install-k6/), or use the Docker image
`grafana/k6` instead of a local binary. `ws_load.py` needs Python 3.11 or newer and only the
standard library.

```bash
k6 version
```
Write the version into `loadtest/RESULTS.md`. Raise the open-file limit before the socket runs:

```bash
ulimit -n 4096
```

## Step 1. Staging host: payments on mock, throttles raised

On the **staging** host only, check the gateway is the mock one. The fund scenario must never
reach a real payment gateway:

```bash
grep -E '^PAYMENT_GATEWAY=' .env || echo "PAYMENT_GATEWAY not set: compose default is mock"
```
Expected: `PAYMENT_GATEWAY=mock` or the "not set" line. Anything else: stop.

The default throttles (30 a minute per address for search and anonymous reads, 10 logins a minute,
30 chat posts a minute) turn a load run from one generator into a run of 429 answers. On staging,
start web and asgi with the throttle override:

```bash
docker compose -f docker-compose.yml -f deploy/load/staging-throttles.override.yml up -d web asgi
```
`THROTTLE_AUTH_REGISTER` is not raised on purpose: `register.js` stays under 5 a minute.
After the run, put the normal throttles back:

```bash
docker compose -f docker-compose.yml up -d web asgi
```

## Step 2. Public scenarios

From the repository root on the load generator. Replace the address with the staging address.

```bash
k6 run -e BASE_URL=https://staging.example.com deploy/load/catalog.js
```

```bash
k6 run -e BASE_URL=https://staging.example.com deploy/load/search.js
```

```bash
k6 run -e BASE_URL=https://staging.example.com deploy/load/register.js
```
`register.js` takes about 3 minutes (one account every 13 seconds).

## Step 3. Signed-in scenarios

Create a staging test user (or use the ones `scripts/loadtest/local_setup.py` makes on a local
stack). Do not use a real person's account. Seed the ids `flows.js` needs: draft proposals owned
by the user (`PROPOSAL_IDS`), unfunded checkouts (`CHECKOUT_IDS`, mock gateway only) and a
conversation the user belongs to (`THREAD_ID`). A scenario whose ids are not given is skipped,
not faked.

```bash
k6 run -e BASE_URL=https://staging.example.com -e LOAD_EMAIL=load@example.test -e LOAD_PASSWORD=TYPE_IT_HERE deploy/load/auth.js
```

```bash
k6 run -e BASE_URL=https://staging.example.com -e LOAD_EMAIL=load@example.test -e LOAD_PASSWORD=TYPE_IT_HERE -e PROPOSAL_IDS=id1,id2 -e CHECKOUT_IDS=id1,id2 -e THREAD_ID=uuid deploy/load/flows.js
```
Each proposal id is sent once and each checkout id is funded once, so a second run needs new ids.

## Step 4. 500 sockets

```bash
k6 run -e BASE_URL=https://staging.example.com -e LOAD_EMAIL=load@example.test -e LOAD_PASSWORD=TYPE_IT_HERE -e CONVERSATION_ID=uuid -e SOCKETS=500 -e HOLD_SECONDS=60 loadtest/ws500.js
```
The access token lasts 15 minutes: keep the run shorter.

## Step 5. 500 sockets plus 50 messages per second

`tokens.txt` holds one access token per line (members of the conversation). Throttles must be
raised (Step 1), or the senders get 429.

```bash
python3 scripts/loadtest/ws_load.py --base https://staging.example.com --conversation uuid --tokens-file tokens.txt --sockets 500 --rate 50 --duration 60 --staging-confirmed
```

## Step 6. Write the results

Fill one run block in `loadtest/RESULTS.md`: date, commit sha, staging host size, generator
size, k6 version, and for each scenario the measured p95, error rate (or socket counts) and
PASS or FAIL. Copy the numbers from the k6 end-of-run summary; do not round them into a pass.
Add the requests-per-second at the threshold to `docs/perf/capacity.md`. A scenario that was not
run stays `NOT RUN`.

## Not verified

None of the commands above has been run by the assistant: no k6 and no staging host on the build
host. Checked only: `node --check` on every k6 script, `py_compile` on the Python scripts, and
the backend tests that read these files.
