// k6: signed-in flows on staging: send proposals, fund a mock order, post chat messages.
// Needs seeded staging data. A scenario is skipped (not faked) when its ids are not given:
//   LOAD_EMAIL, LOAD_PASSWORD   a freelancer or client test user
//   PROPOSAL_IDS                comma list of DRAFT proposal ids owned by that user (each sends once)
//   CHECKOUT_IDS                comma list of unfunded checkout ids (mock gateway only)
//   THREAD_ID                   a conversation the user belongs to
import http from "k6/http";
import { check, sleep } from "k6";
import { authHeaders, baseUrl, login, thresholds } from "./common.js";

const BASE = baseUrl();
const list = (name) => (__ENV[name] || "").split(",").filter((x) => x);
const proposals = list("PROPOSAL_IDS");
const checkouts = list("CHECKOUT_IDS");
const thread = __ENV.THREAD_ID || "";

const scenarios = {};
if (proposals.length) {
  scenarios.proposal_send = {
    executor: "shared-iterations",
    vus: 2,
    iterations: proposals.length,
    exec: "sendProposal",
  };
}
if (checkouts.length) {
  scenarios.fund_mock = {
    executor: "shared-iterations",
    vus: 2,
    iterations: checkouts.length,
    exec: "fundOrder",
  };
}
if (thread) {
  scenarios.chat = { executor: "constant-vus", vus: 5, duration: "1m", exec: "chat" };
}
export const options = { scenarios, thresholds };

export function setup() {
  const token = login(BASE, __ENV.LOAD_EMAIL, __ENV.LOAD_PASSWORD);
  if (!token) {
    throw new Error("Login failed: check LOAD_EMAIL and LOAD_PASSWORD");
  }
  return { token };
}

export function sendProposal(data) {
  const id = proposals[__ITER % proposals.length];
  const res = http.post(
    `${BASE}/api/v1/freelancer/proposals/${id}/send`,
    "{}",
    authHeaders(data.token),
  );
  check(res, { "proposal sent": (r) => r.status === 200 || r.status === 201 });
}

export function fundOrder(data) {
  const id = checkouts[__ITER % checkouts.length];
  const res = http.post(
    `${BASE}/api/v1/engagement/fund`,
    JSON.stringify({ checkoutId: id, method: "card" }),
    authHeaders(data.token),
  );
  check(res, { "order funded": (r) => r.status === 200 });
}

export function chat(data) {
  const res = http.post(
    `${BASE}/api/v1/platform/thread/${thread}`,
    JSON.stringify({ body: `load test ${__VU}-${__ITER}` }),
    authHeaders(data.token),
  );
  check(res, { "message posted": (r) => r.status === 201 });
  sleep(1);
}
