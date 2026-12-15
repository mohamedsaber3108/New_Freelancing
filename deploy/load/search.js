// k6: public search. Usage: k6 run -e BASE_URL=http://localhost:8000 deploy/load/search.js
import http from "k6/http";
import { check, sleep } from "k6";
import { baseUrl, thresholds } from "./common.js";

const BASE = baseUrl();
export const options = {
  stages: [
    { duration: "30s", target: 10 },
    { duration: "1m", target: 10 },
    { duration: "15s", target: 0 },
  ],
  thresholds,
};

const QUERIES = ["design", "logo", "website", "translation", "accounting", "data"];

export default function () {
  const q = QUERIES[Math.floor(Math.random() * QUERIES.length)];
  const res = http.get(`${BASE}/api/v1/search?q=${q}`);
  check(res, { "search is 200": (r) => r.status === 200 });
  sleep(1);
}
