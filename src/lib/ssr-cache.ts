/**
 * Cache-Control for server-rendered HTML (spec 13 task 8, requirement 3.2). Pure, no imports.
 *
 * Rule: a page may be cached by a shared cache (CDN) only when ALL hold:
 *   - the request is a GET or HEAD for a path on the public allow-list below,
 *   - the request carries no Cookie and no Authorization header (an anonymous visitor),
 *   - the query string is empty or only `lang=ar|en`,
 *   - the response is a 200 HTML page with no Set-Cookie and no Cache-Control of its own.
 * Every other HTML response gets `private, no-store`, so a signed-in or unknown page is never
 * stored by a shared cache. Non-HTML responses (assets, JSON) are left as they are.
 *
 * shortcut: one fixed lifetime for all public pages (5 minutes, stale-while-revalidate 10);
 * give catalog pages their own lifetime when the CDN hit rate is measured.
 */

export const PUBLIC_CACHE_CONTROL = "public, max-age=0, s-maxage=300, stale-while-revalidate=600";
export const PRIVATE_CACHE_CONTROL = "private, no-store";
/** Added to every HTML response we set Cache-Control on, so a cache keyed on Vary never hands an
 * anonymous copy to a request that carries a session. (Hashed assets: see deploy/nginx.conf.) */
export const SSR_VARY = "Cookie, Authorization";

const PUBLIC_EXACT = new Set([
  "/",
  "/about",
  "/blog",
  "/case-studies",
  "/categories",
  "/contact",
  "/experts",
  "/explore",
  "/features",
  "/for-business",
  "/for-freelancers",
  "/help",
  "/how-it-works",
  "/pricing",
  "/security",
  "/services",
  "/solutions",
  "/talent",
  "/teams",
  "/trust",
  "/trust-center",
]);

/** Detail pages: `/<prefix>/<one or more segments>`. Booking and checkout paths are not here. */
const PUBLIC_PREFIXES = ["/blog/", "/help/", "/hire/", "/legal/", "/services/", "/solutions/", "/talent/"];

function normalisePath(pathname: string): string {
  return pathname.length > 1 ? pathname.replace(/\/+$/, "") : pathname;
}

export function isPublicPath(pathname: string): boolean {
  const p = normalisePath(pathname);
  if (PUBLIC_EXACT.has(p)) return true;
  if (p === "/legal") return true;
  return PUBLIC_PREFIXES.some((prefix) => p.startsWith(prefix) && p.length > prefix.length);
}

function queryIsCacheable(search: string): boolean {
  if (!search || search === "?") return true;
  const params = new URLSearchParams(search);
  const keys = [...params.keys()];
  if (keys.length !== 1 || keys[0] !== "lang") return false;
  const lang = params.get("lang");
  return lang === "ar" || lang === "en";
}

type Req = { method: string; url: string; headers: { get(name: string): string | null } };
type Res = { status: number; headers: { get(name: string): string | null } };

export function isAnonymousRequest(req: Req): boolean {
  return !req.headers.get("cookie") && !req.headers.get("authorization");
}

/** The Cache-Control value to set, or null to leave the response alone. */
export function ssrCacheControl(req: Req, res: Res): string | null {
  const type = res.headers.get("content-type") ?? "";
  if (!type.includes("text/html")) return null;
  if (res.headers.get("cache-control")) return null;
  const method = req.method.toUpperCase();
  const url = new URL(req.url, "http://localhost");
  const cacheable =
    (method === "GET" || method === "HEAD") &&
    res.status === 200 &&
    !res.headers.get("set-cookie") &&
    isAnonymousRequest(req) &&
    isPublicPath(url.pathname) &&
    queryIsCacheable(url.search);
  return cacheable ? PUBLIC_CACHE_CONTROL : PRIVATE_CACHE_CONTROL;
}

/** Returns the response with Cache-Control applied (a new Response only when headers need a change). */
export function withSsrCache(req: Request, res: Response): Response {
  const value = ssrCacheControl(req, res);
  if (value === null) return res;
  try {
    res.headers.set("cache-control", value);
    res.headers.append("vary", SSR_VARY);
    return res;
  } catch {
    // Immutable headers: copy the response.
    const headers = new Headers(res.headers);
    headers.set("cache-control", value);
    headers.append("vary", SSR_VARY);
    return new Response(res.body, { status: res.status, statusText: res.statusText, headers });
  }
}
