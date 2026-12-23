// k6: register new accounts on STAGING (spec 13 task 10, "register/login" scenario).
// Usage: k6 run -e BASE_URL=https://staging.example deploy/load/register.js
//
// Register is throttled to 5 per minute per address (THROTTLE_AUTH_REGISTER), so this script makes
// one account every 13 seconds (about 4.6 a minute) and never tries to push past the limit: it
// measures the endpoint's latency and checks the account works, it is not a stress test of the
// throttle. Each run creates 12 users named load-<time>-<n>@example.test on staging. They are
// harmless test accounts; delete them with the staging database reset, never on a live site.
import http from "k6/http";
import { check, sleep } from "k6";
import { baseUrl, thresholds } from "./common.js";

const BASE = baseUrl();
export const options = {
  vus: 1,
  iterations: 12,
  thresholds: { ...thresholds, checks: ["rate>0.99"] },
};

const RUN = Date.now();

export default function () {
  const email = `load-${RUN}-${__ITER}@example.test`;
  const res = http.post(
    `${BASE}/api/v1/auth/register`,
    JSON.stringify({
      intent: "hire",
      firstName: "Load",
      lastName: `Test${__ITER}`,
      email,
      password: `Lt-${RUN}-${__ITER}-pw`,
      language: "en",
      acceptTerms: true,
    }),
    { headers: { "Content-Type": "application/json" } },
  );
  check(res, {
    "register answers 201": (r) => r.status === 201,
    "register returns a session": (r) => {
      const body = r.json();
      const data = (body && body.data) || body || {};
      return !!(data.accessToken || data.access);
    },
  });
  sleep(13);
}
