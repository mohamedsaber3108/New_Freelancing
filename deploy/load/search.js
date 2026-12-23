// k6: public search. Usage: k6 run -e BASE_URL=http://localhost:8000 deploy/load/search.js
// Two paths: the header search (GET /api/v1/search) and the marketplace search page
// (POST /api/v1/discovery/search). Both share the "search" throttle (30/min per address by
// default): raise THROTTLE_SEARCH and THROTTLE_ANON on STAGING first (docs/perf/RUNBOOK.md), or
// almost every request is a 429 and the run measures the throttle, not the search.
import http from "k6/http";
import { check, sleep } from "k6";
import { baseUrl, thresholds } from "./common.js";

const BASE = baseUrl();
const stages = [
  { duration: "30s", target: 10 },
  { duration: "1m", target: 10 },
  { duration: "15s", target: 0 },
];
export const options = {
  scenarios: {
    header_search: { executor: "ramping-vus", stages, exec: "headerSearch" },
    marketplace_search: { executor: "ramping-vus", stages, exec: "marketplaceSearch" },
  },
  thresholds,
};

const QUERIES = ["design", "logo", "website", "translation", "accounting", "data"];
const MODES = ["talent", "services", "teams", "solutions"];
const pick = (xs) => xs[Math.floor(Math.random() * xs.length)];

export function headerSearch() {
  const res = http.get(`${BASE}/api/v1/search?q=${pick(QUERIES)}`);
  check(res, { "search is 200": (r) => r.status === 200 });
  sleep(1);
}

export function marketplaceSearch() {
  const res = http.post(
    `${BASE}/api/v1/discovery/search`,
    JSON.stringify({ mode: pick(MODES), query: pick(QUERIES), sort: "match" }),
    { headers: { "Content-Type": "application/json" } },
  );
  check(res, { "discovery search is 200": (r) => r.status === 200 });
  sleep(1);
}
