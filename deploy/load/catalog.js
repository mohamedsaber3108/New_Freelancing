// k6 load test for the public read paths. DO NOT run against the live site.
// Usage: k6 run -e BASE_URL=http://localhost:8000 deploy/load/catalog.js
import http from "k6/http";
import { check, sleep } from "k6";
import { baseUrl, thresholds } from "./common.js";

// baseUrl() refuses any host that is not localhost or a staging host.
const BASE_URL = baseUrl();

export const options = {
  stages: [
    { duration: "30s", target: 10 },
    { duration: "1m", target: 10 },
    { duration: "15s", target: 0 },
  ],
  thresholds,
};

const PATHS = [
  "/health/live/",
  "/health/ready/",
  "/api/v1/services",
  "/api/v1/solutions",
  "/api/v1/teams",
  "/api/v1/providers",
  "/api/v1/skills",
];

export default function () {
  const path = PATHS[Math.floor(Math.random() * PATHS.length)];
  const res = http.get(`${BASE_URL}${path}`);
  check(res, { "status is 200": (r) => r.status === 200 });
  sleep(1);
}
