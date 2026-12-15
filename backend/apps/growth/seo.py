"""
SEO feeds (Spec 15, requirements 1 and 2): sitemap, per-page meta, programmatic landing rule.

Everything is read from the same querysets the public catalog uses, so a page that is hidden from
the catalog (private, suspended, unpublished) is never listed. Static pages are the routes that
docs/route-matrix.md marks `real` and that carry no account data.
"""

from __future__ import annotations

import re
from datetime import datetime
from xml.sax.saxutils import escape

from django.conf import settings
from django.utils.text import slugify

# Public marketing pages. A test checks each is `real` (not mock or hidden) in docs/route-matrix.md.
STATIC_PUBLIC_PATHS = (
    "/",
    "/explore",
    "/talent",
    "/services",
    "/solutions",
    "/teams",
    "/experts",
    "/consultation",
    "/categories",
    "/how-it-works",
    "/for-freelancers",
    "/for-business",
    "/enterprise",
    "/pricing",
    "/case-studies",
    "/trust",
    "/about",
    "/contact",
    "/help",
    "/blog",
    "/status",
    "/legal",
    "/legal/terms",
    "/legal/privacy",
    "/legal/cookies",
    "/legal/community",
    "/legal/payments",
)

INDIVIDUAL_TYPES = ("freelancer", "specialist", "expert", "consultant")
KINDS = ("pages", "talent", "services", "solutions", "teams", "experts", "landing", "sectors")
LANGS = ("en", "ar")


def site_url() -> str:
    return settings.SITE_PUBLIC_URL.rstrip("/")


# ── Programmatic landing rule (requirement 2.1) ──────────────────────────────
def landing_decision(visible_providers: int) -> dict:
    """The rule: index a (skill x city) page only with at least SEO_MIN_PROVIDERS_FOR_LANDING
    visible providers. Below that the page may exist for users but carries `noindex` and is
    kept out of the sitemap."""
    minimum = settings.SEO_MIN_PROVIDERS_FOR_LANDING
    indexable = visible_providers >= minimum
    return {
        "indexable": indexable,
        "robots": "index, follow" if indexable else "noindex, nofollow",
        "providers": visible_providers,
        "minimum": minimum,
    }


def city_of(location: str) -> str:
    """First part of 'Cairo, Egypt' as a slug. Empty when the provider gave no location."""
    first = (location or "").split(",")[0].strip()
    return slugify(first, allow_unicode=False)[:60]


def _provider_rows():
    from apps.talent.views import _discoverable

    return _discoverable().values_list("id", "location")


def landing_groups() -> dict[tuple[str, str], list[int]]:
    """{(skill_key, city_slug): [provider ids]} over visible providers.

    shortcut: built in Python over visible providers on each call (the sitemap and the landing
    API are cached by the CDN). Move to a grouped SQL query or a stored table when the provider
    count passes a few tens of thousands.
    """
    from apps.talent.models import ProviderSkill

    cities = {pid: city_of(loc) for pid, loc in _provider_rows()}
    groups: dict[tuple[str, str], set[int]] = {}
    pairs = ProviderSkill.objects.filter(provider_id__in=list(cities)).values_list(
        "provider_id", "skill__key"
    )
    for pid, skill_key in pairs:
        city = cities.get(pid)
        if city and skill_key:
            groups.setdefault((skill_key, city), set()).add(pid)
    return {k: sorted(v) for k, v in groups.items()}


def price_stats(skill_key: str) -> dict:
    """Accepted-proposal price quartiles for the skill's cluster (Spec 10 `PriceStat`).

    Spec 15 task 4 / req 2.2. A row is listed only when at least `PRICE_STATS_MIN_SAMPLE`
    proposals back it, so a thin sample never shows a price. The figures are per skill cluster
    and scope size, not per city; the page says so.
    """
    from apps.platform.freelancer_pricing import min_sample
    from apps.platform.models import PriceStat
    from apps.skills.models import Skill

    skill = Skill.objects.select_related("cluster").filter(key=skill_key).first()
    cluster = (skill.cluster.key if skill and skill.cluster_id else skill_key) if skill else ""
    floor = min_sample()
    stats = PriceStat.objects.filter(skill_cluster=cluster, n__gte=floor) if cluster else []
    rows = [
        {
            "scope": r.scope_size,
            "currency": r.currency,
            "sample": r.n,
            "p25": str(r.p25),
            "p50": str(r.p50),
            "p75": str(r.p75),
        }
        for r in sorted(
            stats, key=lambda r: (r.currency, ("small", "medium", "large").index(r.scope_size))
        )
    ]
    return {"available": bool(rows), "cluster": cluster, "minSample": floor, "rows": rows}


def help_faqs(limit: int = 6) -> list[dict]:
    """Published help-centre articles filed under the `faq` category: the title is the question
    and the excerpt is the short answer. An article without an excerpt is skipped."""
    from apps.helpcentre.models import ArticleStatus, HelpArticle

    rows = HelpArticle.objects.filter(status=ArticleStatus.PUBLISHED, category="faq").exclude(
        excerpt_en=""
    )[:limit]
    return [
        {
            "slug": a.slug,
            "questionEn": a.title_en,
            "answerEn": a.excerpt_en,
            "questionAr": a.title_ar,
            "answerAr": a.excerpt_ar,
        }
        for a in rows
    ]


def landing_page(skill_key: str, city_slug: str) -> dict:
    from apps.talent.views import _discoverable

    ids = landing_groups().get((skill_key, city_slug), [])
    providers = list(_discoverable().filter(id__in=ids).order_by("-rating", "name")[:24])
    decision = landing_decision(len(ids))
    skill_name = ""
    if providers:
        from apps.skills.models import Skill

        skill_name = (
            Skill.objects.filter(key=skill_key).values_list("name", flat=True).first() or ""
        )
    city_name = ""
    for p in providers:
        city_name = (p.location or "").split(",")[0].strip()
        if city_name:
            break
    # Cards use only fields the public profile shows. Unknown skill or city: empty and noindex.
    return {
        "priceStats": price_stats(skill_key) if providers else None,
        "faqs": help_faqs() if providers else [],
        "indexable": decision["indexable"],
        "robots": decision["robots"],
        "minimum": decision["minimum"],
        "providerCount": len(ids),
        "skill": {"key": skill_key, "name": skill_name},
        "city": {"slug": city_slug, "name": city_name},
        "path": f"/hire/{skill_key}/{city_slug}",
        "providers": [
            {
                "slug": p.slug,
                "name": p.name,
                "headline": p.headline,
                "rating": p.rating,
                "reviewCount": p.review_count,
                "verification": p.verification_level,
            }
            for p in providers
        ],
    }


# ── Service category x industry pages (spec 15 task 4) ───────────────────────
def sector_groups() -> dict[tuple[str, str], dict[str, list[int]]]:
    """{(category_key, industry_key): {"providers": [ids], "services": [ids]}}.

    A service counts when it is published, has a category, and its provider is visible
    (`_discoverable`) and lists the industry. The threshold counts distinct visible providers, the
    same unit and the same setting as the skill x city pages.

    shortcut: built in Python on each call, like `landing_groups`. Move to a grouped query when
    published services pass a few tens of thousands.
    """
    from apps.marketplace.models import Service, ServiceStatus
    from apps.talent.views import _discoverable

    visible = {p.id: p for p in _discoverable().prefetch_related("industries")}
    industries = {pid: [i.key for i in p.industries.all()] for pid, p in visible.items()}
    rows = Service.objects.filter(
        status=ServiceStatus.PUBLISHED, category__isnull=False, provider_id__in=list(visible)
    ).values_list("id", "provider_id", "category__key")
    groups: dict[tuple[str, str], dict[str, set[int]]] = {}
    for sid, pid, cat in rows:
        for ind in industries.get(pid, []):
            g = groups.setdefault((cat, ind), {"providers": set(), "services": set()})
            g["providers"].add(pid)
            g["services"].add(sid)
    return {
        k: {"providers": sorted(v["providers"]), "services": sorted(v["services"])}
        for k, v in groups.items()
    }


def sector_page(category_key: str, industry_key: str) -> dict:
    """Data for /services/for/<category>/<industry>. Same rule as `landing_page`: below the
    minimum number of visible providers the page carries noindex and stays out of the sitemap."""
    from apps.marketplace.models import Service, ServiceCategory
    from apps.skills.models import Industry

    group = sector_groups().get((category_key, industry_key), {"providers": [], "services": []})
    decision = landing_decision(len(group["providers"]))
    category = ServiceCategory.objects.filter(key=category_key, is_active=True).first()
    industry = Industry.objects.filter(key=industry_key).first()
    known = category is not None and industry is not None
    services = (
        list(
            Service.objects.filter(id__in=group["services"])
            .select_related("provider")
            .order_by("-rating", "title")[:24]
        )
        if known
        else []
    )
    # Unknown category or industry: empty and noindex, whatever the counts say.
    indexable = decision["indexable"] and known
    return {
        "indexable": indexable,
        "robots": "index, follow" if indexable else "noindex, nofollow",
        "minimum": decision["minimum"],
        "providerCount": len(group["providers"]) if known else 0,
        "category": {"key": category_key, "name": category.name if category else ""},
        "industry": {"key": industry_key, "name": industry.name if industry else ""},
        "path": f"/services/for/{category_key}/{industry_key}",
        "services": [
            {
                "slug": sv.slug,
                "title": sv.title,
                "summary": sv.summary,
                "providerName": sv.provider.name if sv.provider_id else "",
            }
            for sv in services
        ],
    }


# ── Sitemap ──────────────────────────────────────────────────────────────────
def _entries(kind: str) -> list[tuple[str, datetime | None]]:
    """All (path, lastmod) pairs of `kind`, stable order."""
    from apps.marketplace.models import Expert, Service, ServiceStatus, Solution, Team
    from apps.talent.views import _discoverable

    if kind == "pages":
        return [(p, None) for p in STATIC_PUBLIC_PATHS]
    if kind == "talent":
        qs = _discoverable().order_by("slug").values_list("slug", "updated_at")
        return [(f"/talent/{s}", ts) for s, ts in qs]
    if kind == "services":
        qs = (
            Service.objects.filter(status=ServiceStatus.PUBLISHED)
            .order_by("slug")
            .values_list("slug", "updated_at")
        )
        return [(f"/services/{s}", ts) for s, ts in qs]
    if kind == "solutions":
        qs = (
            Solution.objects.filter(status=ServiceStatus.PUBLISHED)
            .order_by("slug")
            .values_list("slug", "updated_at")
        )
        return [(f"/solutions/{s}", ts) for s, ts in qs]
    if kind == "teams":
        qs = Team.objects.filter(is_active=True).order_by("uuid").values_list("uuid", "updated_at")
        return [(f"/teams/{u}", ts) for u, ts in qs]
    if kind == "experts":
        qs = (
            Expert.objects.filter(is_active=True).order_by("uuid").values_list("uuid", "updated_at")
        )
        return [(f"/experts/{u}", ts) for u, ts in qs]
    if kind == "landing":
        return [
            (f"/hire/{skill}/{city}", None)
            for (skill, city), ids in sorted(landing_groups().items())
            if landing_decision(len(ids))["indexable"]
        ]
    if kind == "sectors":
        return [
            (f"/services/for/{cat}/{ind}", None)
            for (cat, ind), g in sorted(sector_groups().items())
            if landing_decision(len(g["providers"]))["indexable"]
        ]
    raise KeyError(kind)


def _lastmod(ts) -> str:
    return f"<lastmod>{ts.date().isoformat()}</lastmod>" if ts else ""


def index_xml() -> str:
    base = site_url()
    rows = []
    for kind in KINDS:
        entries = _entries(kind)
        if not entries:
            continue
        size = settings.SEO_SITEMAP_PAGE_SIZE
        for page in range(1, max(1, -(-len(entries) // size)) + 1):
            part = entries[(page - 1) * size : page * size]
            newest = max((t for _, t in part if t), default=None)
            rows.append(
                f"  <sitemap><loc>{escape(f'{base}/sitemaps/{kind}/{page}')}</loc>"
                f"{_lastmod(newest)}</sitemap>"
            )
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        + "\n".join(rows)
        + "\n</sitemapindex>\n"
    )


def urlset_xml(kind: str, page: int) -> str | None:
    """XML for one page of one kind, or None when the kind or page does not exist."""
    if kind not in KINDS or page < 1:
        return None
    entries = _entries(kind)
    size = settings.SEO_SITEMAP_PAGE_SIZE
    part = entries[(page - 1) * size : page * size]
    if not part and not (page == 1 and kind == "pages"):
        return None
    base = site_url()
    rows = []
    for path, ts in part:
        loc = f"{base}{path}"
        alts = "".join(
            f'<xhtml:link rel="alternate" hreflang="{lang}" href="{escape(loc)}?lang={lang}"/>'
            for lang in LANGS
        )
        alts += f'<xhtml:link rel="alternate" hreflang="x-default" href="{escape(loc)}"/>'
        rows.append(f"  <url><loc>{escape(loc)}</loc>{_lastmod(ts)}{alts}</url>")
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" '
        'xmlns:xhtml="http://www.w3.org/1999/xhtml">\n' + "\n".join(rows) + "\n</urlset>\n"
    )


# ── Per-page meta (requirement 1.1) ──────────────────────────────────────────
_TAG = re.compile(r"<[^>]+>")


def _plain(text: str, limit: int = 160) -> str:
    text = " ".join(_TAG.sub(" ", text or "").split())
    return text if len(text) <= limit else text[: limit - 1].rstrip() + "…"


def _pick(lang: str, en: str, ar: str = "") -> str:
    return ar if lang == "ar" and ar else en


def _provider_image(provider) -> str:
    """Absolute URL of the provider owner's avatar, or "" (the page then uses the site default).
    There is no image service and no generated image: only an uploaded avatar is ever used.
    Services have no cover field, so a service page uses its provider's avatar too."""
    owner = getattr(provider, "owner_user", None)
    avatar = getattr(owner, "avatar", None)
    if not avatar:
        return ""
    try:
        url = avatar.url
    except ValueError:
        return ""
    return url if url.startswith(("http://", "https://")) else f"{site_url()}{url}"


def _crumbs(lang: str, section: str, section_path: str, name: str, path: str) -> list[dict]:
    home = "الرئيسية" if lang == "ar" else "Home"
    return [
        {"name": home, "path": "/"},
        {"name": section, "path": section_path},
        {"name": name, "path": path},
    ]


def page_meta(kind: str, ident: str, lang: str = "en") -> dict | None:
    """Meta for one public detail page, or None when it does not exist or is not public."""
    lang = lang if lang in LANGS else "en"
    ar = lang == "ar"
    from apps.marketplace.models import Expert, Service, ServiceStatus, Solution, Team
    from apps.talent.views import _discoverable

    if kind == "talent":
        p = _discoverable().filter(slug=ident).first()
        if p is None:
            return None
        name = _pick(lang, p.name, p.name_ar)
        headline = _pick(lang, p.headline, p.headline_ar) or p.title
        path = f"/talent/{p.slug}"
        skills = [ps.skill.name for ps in p.provider_skills.all()][:12]
        return {
            "kind": kind,
            "title": f"{name} — {headline}" if headline else name,
            "description": _plain(p.about or headline or name),
            "path": path,
            "ogType": "profile",
            "image": _provider_image(p),
            "noindex": False,
            "breadcrumbs": _crumbs(lang, "المواهب" if ar else "Talent", "/talent", name, path),
            "entity": {
                "type": "Person" if p.provider_type in INDIVIDUAL_TYPES else "Organization",
                "name": name,
                "jobTitle": p.title,
                "description": _plain(p.about),
                "location": (p.location or "").strip(),
                "skills": skills,
            },
        }
    if kind == "service":
        s = (
            Service.objects.filter(slug=ident, status=ServiceStatus.PUBLISHED)
            .select_related("provider")
            .prefetch_related("packages")
            .first()
        )
        if s is None:
            return None
        title = _pick(lang, s.title, s.title_ar)
        path = f"/services/{s.slug}"
        prices = [pk.price_amount for pk in s.packages.all() if pk.price_amount]
        return {
            "kind": kind,
            "title": title,
            "description": _plain(s.summary or s.description or title),
            "path": path,
            "ogType": "website",
            "image": _provider_image(s.provider) if s.provider_id else "",
            "noindex": False,
            "breadcrumbs": _crumbs(lang, "الخدمات" if ar else "Services", "/services", title, path),
            "entity": {
                "type": "Service",
                "name": title,
                "description": _plain(s.summary or s.description),
                "providerName": s.provider.name if s.provider_id else "",
                "providerPath": f"/talent/{s.provider.slug}" if s.provider_id else "",
                "priceFrom": str(min(prices)) if prices else "",
                "currency": s.currency,
            },
        }
    if kind == "solution":
        sol = Solution.objects.filter(slug=ident, status=ServiceStatus.PUBLISHED).first()
        if sol is None:
            return None
        title = _pick(lang, sol.title, sol.title_ar)
        path = f"/solutions/{sol.slug}"
        return {
            "kind": kind,
            "title": title,
            "description": _plain(sol.problem or sol.outcome or title),
            "path": path,
            "ogType": "website",
            "noindex": False,
            "breadcrumbs": _crumbs(
                lang, "الحلول" if ar else "Solutions", "/solutions", title, path
            ),
            "entity": None,
        }
    if kind == "team":
        t = Team.objects.filter(uuid=_uuid(ident), is_active=True).first()
        if t is None:
            return None
        path = f"/teams/{t.uuid}"
        return {
            "kind": kind,
            "title": t.name,
            "description": _plain(t.about or t.focus or t.name),
            "path": path,
            "ogType": "website",
            "noindex": False,
            "breadcrumbs": _crumbs(lang, "الفرق" if ar else "Teams", "/teams", t.name, path),
            "entity": None,
        }
    if kind == "expert":
        e = Expert.objects.filter(uuid=_uuid(ident), is_active=True).first()
        if e is None:
            return None
        path = f"/experts/{e.uuid}"
        return {
            "kind": kind,
            "title": f"{e.name} — {e.title}" if e.title else e.name,
            "description": _plain(e.about or e.specialty or e.name),
            "path": path,
            "ogType": "profile",
            "noindex": False,
            "breadcrumbs": _crumbs(lang, "الخبراء" if ar else "Experts", "/experts", e.name, path),
            "entity": None,
        }
    return None


def _uuid(value: str):
    import uuid

    try:
        return uuid.UUID(str(value))
    except ValueError:
        return uuid.UUID(int=0)
