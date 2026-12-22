# Load test results

**NOT RUN.**

No k6 binary and no staging environment were available when these scripts were written, so no
request rate, latency or socket figure exists for this project. Every cell below is empty on
purpose. Do not fill it from memory or from another project. Commands: `loadtest/README.md`.

## Run record (owner fills in, one block per run)

| Field | Value |
|---|---|
| Date | |
| Commit sha | |
| Staging host size (vCPU, RAM) | |
| Load generator size | |
| k6 version | |

## Pass thresholds and measured values

| Scenario | Script | Pass when | Measured | Result |
|---|---|---|---|---|
| Public browse | `deploy/load/catalog.js` | p95 under 800 ms, error rate under 1% | | NOT RUN |
| Search | `deploy/load/search.js` | p95 under 800 ms, error rate under 1% | | NOT RUN |
| Register | `deploy/load/register.js` | p95 under 800 ms, error rate under 1%, checks above 99% | | NOT RUN |
| Login | `deploy/load/auth.js` | p95 under 800 ms, checks above 99% | | NOT RUN |
| Proposal send, fund (mock), chat | `deploy/load/flows.js` | p95 under 800 ms, error rate under 1% | | NOT RUN |
| 500 sockets held 60 s | `loadtest/ws500.js` | at least 99% reach `subscribed`, drops at most 5, handshake p95 under 1000 ms | | NOT RUN |
| 500 sockets, 50 messages per second | `scripts/loadtest/ws_load.py` | delivery p95 under 300 ms, `sockets_connected` at least 495, `throttled` 0 | | NOT RUN |

## What saturated first

Not measured.
