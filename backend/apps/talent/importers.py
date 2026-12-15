"""
Portfolio import from a link (Spec 10 task 3): GitHub repo, Behance project, Dribbble shot, and
other pages on hosts the owner allows. The server fetches the public page and reads its
OpenGraph metadata (title, description). Nothing else is read from the page.

The fetch is the risky part (server-side request forgery), so every rule is enforced here:

* https only, no user info in the URL, port 443 only.
* The host must be on the allow-list (`ALLOWED_HOSTS` plus `PORTFOLIO_IMPORT_EXTRA_HOSTS`).
  An IP literal is never accepted.
* The host is resolved here and every address must be a public one (no private, loopback,
  link-local, multicast, reserved or cloud-metadata address). The request is then sent to that
  resolved address (TLS name and Host header stay the real host), so a second DNS answer
  cannot move it.
* Redirects are followed by hand, at most 3, and only to the same host; each hop repeats all of
  the checks above.
* 5 seconds per step and 5 seconds in all, 2 MB at most, HTML content types only.

shortcut: the page image is not downloaded or re-hosted (that needs the Spec 07 upload service
and an image scanner). The import keeps the source link, title and description only.
"""

from __future__ import annotations

import ipaddress
import re
import socket
import time
from html.parser import HTMLParser
from urllib.parse import urljoin, urlsplit

import httpx
from django.conf import settings

MAX_BYTES = 2 * 1024 * 1024
TIMEOUT_S = 5.0
MAX_HOPS = 3
ALLOWED_HOSTS = {
    "github.com": "github",
    "www.github.com": "github",
    "behance.net": "behance",
    "www.behance.net": "behance",
    "dribbble.com": "dribbble",
    "www.dribbble.com": "dribbble",
}
_PATHS = {
    "github": re.compile(r"^/[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+/?$"),
    "behance": re.compile(r"^/gallery/\d+(/[^/]*)?/?$"),
    "dribbble": re.compile(r"^/shots/\d+(-[^/]*)?/?$"),
}
_CONTROL = re.compile(r"[\x00-\x08\x0b-\x1f\x7f]")


class ImportRefused(ValueError):
    """The link was refused or could not be read. `code` is stable for the client."""

    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code


def _extra_hosts() -> set[str]:
    return {h.strip().lower() for h in getattr(settings, "PORTFOLIO_IMPORT_EXTRA_HOSTS", []) if h}


def check_url(url: str) -> tuple[str, str]:
    """Validate a link before any network call. Returns (host, kind)."""
    if not isinstance(url, str) or len(url) > 500:
        raise ImportRefused("bad_url", "Enter a link of at most 500 characters.")
    try:
        parts = urlsplit(url.strip())
        port = parts.port
    except ValueError:
        raise ImportRefused("bad_url", "This is not a valid link.") from None
    if parts.scheme != "https":
        raise ImportRefused("not_https", "Only https links can be imported.")
    if parts.username or parts.password or port not in (None, 443):
        raise ImportRefused("bad_url", "This link form is not accepted.")
    host = (parts.hostname or "").lower().rstrip(".")
    if not host:
        raise ImportRefused("bad_url", "This is not a valid link.")
    try:
        ipaddress.ip_address(host)
    except ValueError:
        pass
    else:
        raise ImportRefused("host_not_allowed", "Use the site name, not an address.")
    kind = ALLOWED_HOSTS.get(host)
    if kind is None:
        if host not in _extra_hosts():
            raise ImportRefused("host_not_allowed", "This site is not on the import list.")
        kind = "link"
    elif not _PATHS[kind].match(parts.path or "/"):
        raise ImportRefused("bad_url", "This link is not a project page on that site.")
    return host, kind


def _is_public(ip) -> bool:
    if isinstance(ip, ipaddress.IPv6Address) and ip.ipv4_mapped:
        ip = ip.ipv4_mapped
    return ip.is_global and not ip.is_multicast


def resolve_host(host: str) -> list[str]:
    """Public addresses of `host`. Raises if it has none, or if any address is not public."""
    try:
        infos = socket.getaddrinfo(host, 443, type=socket.SOCK_STREAM)
    except OSError:
        raise ImportRefused("unreachable", "The site could not be reached.") from None
    ips = []
    for info in infos:
        ip = ipaddress.ip_address(info[4][0])
        if not _is_public(ip):
            raise ImportRefused("host_not_allowed", "This site resolves to a private address.")
        ips.append(str(ip))
    if not ips:
        raise ImportRefused("unreachable", "The site could not be reached.")
    return ips


def _get_once(url: str, host: str, ip: str, deadline: float, transport) -> httpx.Response:
    target = f"https://{ip}" if ":" not in ip else f"https://[{ip}]"
    parts = urlsplit(url)
    path = (parts.path or "/") + (f"?{parts.query}" if parts.query else "")
    client = httpx.Client(
        transport=transport,
        timeout=httpx.Timeout(TIMEOUT_S),
        follow_redirects=False,
        trust_env=False,
    )
    try:
        with client.stream(
            "GET",
            target + path,
            headers={"Host": host, "User-Agent": "USAM-Importer/1.0", "Accept": "text/html"},
            extensions={"sni_hostname": host},
        ) as resp:
            if 300 <= resp.status_code < 400:
                return httpx.Response(resp.status_code, headers=resp.headers)
            if resp.status_code != 200:
                raise ImportRefused("unreachable", "The page could not be read.")
            ctype = resp.headers.get("content-type", "").split(";")[0].strip().lower()
            if ctype not in ("text/html", "application/xhtml+xml"):
                raise ImportRefused("not_html", "The link is not a web page.")
            body = bytearray()
            for chunk in resp.iter_bytes():
                body += chunk
                if len(body) > MAX_BYTES:
                    raise ImportRefused("too_large", "The page is too large to read.")
                if time.monotonic() > deadline:
                    raise ImportRefused("timeout", "The site took too long.")
            return httpx.Response(200, content=bytes(body), headers=resp.headers)
    except httpx.HTTPError:
        raise ImportRefused("unreachable", "The site could not be reached.") from None
    finally:
        client.close()


def fetch_page(url: str, *, transport=None) -> tuple[str, str, str]:
    """-> (final_url, kind, html). Follows same-host redirects by hand."""
    host, kind = check_url(url)
    deadline = time.monotonic() + TIMEOUT_S
    current = url.strip()
    for _ in range(MAX_HOPS + 1):
        ip = resolve_host(host)[0]
        resp = _get_once(current, host, ip, deadline, transport)
        if 300 <= resp.status_code < 400:
            nxt = urljoin(current, resp.headers.get("location", ""))
            nxt_host, _kind = check_url(nxt)
            if nxt_host != host:
                raise ImportRefused("redirect_refused", "The link redirects to another site.")
            current = nxt
            continue
        return current, kind, resp.content.decode(resp.encoding or "utf-8", errors="replace")
    raise ImportRefused("redirect_refused", "The link redirects too many times.")


class _Meta(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.meta: dict[str, str] = {}
        self._in_title = False
        self.title = ""

    def handle_starttag(self, tag, attrs):
        if tag == "title":
            self._in_title = True
        elif tag == "meta":
            a = dict(attrs)
            key = (a.get("property") or a.get("name") or "").lower()
            if key and a.get("content") and key not in self.meta:
                self.meta[key] = a["content"]

    def handle_endtag(self, tag):
        if tag == "title":
            self._in_title = False

    def handle_data(self, data):
        if self._in_title and len(self.title) < 500:
            self.title += data


def _clean(text: str, limit: int) -> str:
    return _CONTROL.sub("", " ".join((text or "").split()))[:limit]


def parse_metadata(html: str) -> dict:
    """Title and description from OpenGraph tags, with the page title and meta description."""
    parser = _Meta()
    parser.feed(html[:MAX_BYTES])
    m = parser.meta
    return {
        "title": _clean(m.get("og:title") or parser.title, 255),
        "description": _clean(m.get("og:description") or m.get("description", ""), 2000),
    }


def preview(url: str, *, transport=None) -> dict:
    final_url, kind, html = fetch_page(url, transport=transport)
    meta = parse_metadata(html)
    if not meta["title"]:
        raise ImportRefused("no_metadata", "The page has no title to import.")
    return {"kind": kind, "sourceUrl": final_url[:500], **meta}


def import_item(provider, url: str, *, transport=None):
    """Create a PortfolioItem from a link. Returns (item, created)."""
    from .models import PortfolioItem

    data = preview(url, transport=transport)
    existing = PortfolioItem.objects.filter(provider=provider, source_url=data["sourceUrl"]).first()
    if existing:
        return existing, False
    item = PortfolioItem.objects.create(
        provider=provider,
        title=data["title"],
        summary=data["description"],
        category=data["kind"],
        source_url=data["sourceUrl"],
        source_kind=data["kind"],
    )
    return item, True
