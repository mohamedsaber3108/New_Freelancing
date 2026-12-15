// k6: login with a staging test account. The login endpoint is throttled, so keep the rate low.
// Usage: k6 run -e BASE_URL=https://staging.example -e LOAD_EMAIL=... -e LOAD_PASSWORD=... deploy/load/auth.js
// Register creates users: exercise it by hand on staging, not in a loop.
import { check, sleep } from "k6";
import { baseUrl, login } from "./common.js";

const BASE = baseUrl();
export const options = {
  vus: 2,
  duration: "1m",
  thresholds: { checks: ["rate>0.99"], http_req_duration: ["p(95)<800"] },
};

export default function () {
  const token = login(BASE, __ENV.LOAD_EMAIL, __ENV.LOAD_PASSWORD);
  check(token, { "got an access token": (t) => !!t });
  sleep(2);
}
