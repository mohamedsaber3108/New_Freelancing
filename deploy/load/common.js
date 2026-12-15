// Shared helpers for the k6 scenarios. Never run these against the live site.
import http from "k6/http";

export function baseUrl() {
  const url = __ENV.BASE_URL;
  if (!url) {
    throw new Error("Set BASE_URL, for example -e BASE_URL=http://localhost:8000");
  }
  // Refuse anything that is not a local stack or a staging copy.
  if (!/^https?:\/\/(localhost|127\.0\.0\.1|[^/]*staging[^/]*)(:\d+)?(\/|$)/.test(url)) {
    throw new Error("BASE_URL must be localhost or a staging host. Refusing: " + url);
  }
  return url.replace(/\/$/, "");
}

// SLO thresholds shared by every scenario (spec 13 Req 4.1).
export const thresholds = {
  http_req_failed: ["rate<0.01"],
  http_req_duration: ["p(95)<800"],
};

const JSON_HEADERS = { "Content-Type": "application/json" };

export function login(base, email, password) {
  const res = http.post(`${base}/api/v1/auth/login`, JSON.stringify({ email, password }), {
    headers: JSON_HEADERS,
  });
  if (res.status !== 200) {
    return null;
  }
  const body = res.json();
  const data = body.data || body;
  return data.accessToken || null;
}

export function authHeaders(token) {
  return { headers: { ...JSON_HEADERS, Authorization: `Bearer ${token}` } };
}
