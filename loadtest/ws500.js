// 500 concurrent WebSockets against the realtime endpoint (/ws/), held for HOLD_SECONDS.
// Protocol (see scripts/loadtest/ws_load.py): connect, send {type:"auth",token}, wait for
// "auth.ok", send {type:"subscribe",conversation_id}, wait for "subscribed", then stay connected.
// A "drop" is a socket that closes or errors before the hold time ends, or never gets "subscribed".
// STAGING ONLY. Never run this against production. NOT RUN in this repository's CI or build host.
import { check } from "k6";
import http from "k6/http";
import { Counter, Rate } from "k6/metrics";
import ws from "k6/ws";

import { baseUrl } from "../deploy/load/common.js";

const SOCKETS = Number(__ENV.SOCKETS || 500);
const HOLD = Number(__ENV.HOLD_SECONDS || 60);
const RAMP = Number(__ENV.RAMP_SECONDS || 20);

const subscribed = new Rate("ws_subscribed");
const drops = new Counter("ws_drops");

export const options = {
  scenarios: {
    sockets: {
      executor: "ramping-vus",
      startVUs: 0,
      stages: [
        { duration: `${RAMP}s`, target: SOCKETS },
        { duration: `${HOLD}s`, target: SOCKETS },
      ],
      gracefulRampDown: "10s",
    },
  },
  thresholds: {
    ws_subscribed: ["rate>0.99"], // at least 99% of sockets reach "subscribed"
    ws_drops: ["count<=5"], // at most 5 sockets (1%) lost during the hold
    ws_connecting: ["p(95)<1000"], // handshake p95 under 1 s
  },
};

export function setup() {
  const base = baseUrl();
  if (!__ENV.LOAD_EMAIL || !__ENV.LOAD_PASSWORD || !__ENV.CONVERSATION_ID) {
    throw new Error("Set LOAD_EMAIL, LOAD_PASSWORD and CONVERSATION_ID");
  }
  // One login only: the login endpoint is throttled. Tokens last 15 minutes, keep runs shorter.
  const res = http.post(
    `${base}/api/v1/auth/login`,
    JSON.stringify({ email: __ENV.LOAD_EMAIL, password: __ENV.LOAD_PASSWORD }),
    { headers: { "Content-Type": "application/json" } },
  );
  const body = res.json();
  const token = (body.data || body).accessToken;
  if (res.status !== 200 || !token) throw new Error(`login failed with status ${res.status}`);
  return { base, token };
}

export default function (data) {
  const url = data.base.replace(/^http/, "ws") + "/ws/";
  let ready = false;
  const res = ws.connect(url, { headers: { Origin: data.base } }, (socket) => {
    socket.on("open", () => socket.send(JSON.stringify({ type: "auth", token: data.token })));
    socket.on("message", (raw) => {
      let event;
      try {
        event = JSON.parse(raw);
      } catch (_) {
        return;
      }
      if (event.type === "auth.ok") {
        socket.send(JSON.stringify({ type: "subscribe", conversation_id: __ENV.CONVERSATION_ID }));
      } else if (event.type === "subscribed") {
        ready = true;
        subscribed.add(true);
      }
    });
    socket.on("error", () => drops.add(1));
    socket.on("close", () => {
      if (ready && Date.now() - started < HOLD * 1000) drops.add(1);
    });
    const started = Date.now();
    socket.setTimeout(() => socket.close(), HOLD * 1000);
  });
  if (!ready) subscribed.add(false);
  check(res, { "handshake is 101": (r) => r && r.status === 101 });
}
