"""
Discovery extraction (deterministic).

Turns raw customer text into a structured brief: intent classification, skill/industry/
technology extraction (via the skill ontology), budget/timeline heuristics, priority, and
a confidence score. AI may later enhance this, but the base signal is deterministic and
auditable (spec 07: "AI enhances the process, not the only source of truth").
"""

from __future__ import annotations

import re

from .models import Intent, Priority

# English + Arabic (MSA and Egyptian) keywords. Most USAM clients write in Arabic, so an
# English-only list left Arabic briefs empty (audit FRL-001). Order matters: first match wins.
_INTENT_KEYWORDS = [
    (
        Intent.CONTINUE,
        [
            "continue",
            "existing project",
            "take over",
            "finish the",
            "استكمال",
            "أكمل",
            "اكمل",
            "مشروع قائم",
            "مشروع موجود",
        ],
    ),
    (
        Intent.FIX,
        [
            "fix",
            "broken",
            "bug",
            "debug",
            "repair",
            "not working",
            "إصلاح",
            "اصلاح",
            "صلح",
            "عطل",
            "معطل",
            "مش شغال",
            "مبيشتغلش",
            "خطأ في",
        ],
    ),
    (
        Intent.DIAGNOSE,
        [
            "diagnose",
            "audit",
            "review our",
            "assess",
            "what's wrong",
            "تدقيق",
            "مراجعة",
            "تقييم",
            "تشخيص",
        ],
    ),
    (
        Intent.GET_CONSULTATION,
        [
            "consult",
            "advice",
            "expert opinion",
            "quick call",
            "session",
            "استشارة",
            "استشاره",
            "نصيحة",
            "نصيحه",
            "رأي خبير",
        ],
    ),
    (Intent.FIND_TEAM, ["team", "squad", "several people", "group of", "فريق", "تيم"]),
    (
        Intent.MANAGED_OUTCOME,
        [
            "managed",
            "handle everything",
            "end to end",
            "turnkey",
            "just deliver",
            "من الألف للياء",
            "من الالف للياء",
            "تسليم مفتاح",
            "تتولوا كل حاجة",
        ],
    ),
    (
        Intent.RETAINER,
        [
            "ongoing",
            "monthly",
            "retainer",
            "continuous",
            "long term",
            "long-term",
            "شهري",
            "شهريا",
            "مستمر",
            "طويل المدى",
        ],
    ),
    (
        Intent.BUILD,
        [
            "build",
            "develop",
            "create",
            "launch",
            "mvp",
            "app",
            "platform",
            "website",
            "تطبيق",
            "موقع",
            "منصة",
            "منصه",
            "متجر",
            "برمجة",
            "تطوير",
            "إنشاء",
            "انشاء",
            "بناء",
        ],
    ),
    (
        Intent.FIND_SOLUTION,
        [
            "solution",
            "package",
            "e-commerce",
            "automation",
            "حل متكامل",
            "تجارة إلكترونية",
            "تجارة الكترونية",
            "أتمتة",
            "اتمتة",
        ],
    ),
    (
        Intent.FIND_SERVICE,
        [
            "service",
            "logo",
            "design",
            "landing page",
            "content",
            "لوجو",
            "شعار",
            "هوية بصرية",
            "هويه بصريه",
            "تصميم",
            "محتوى",
            "صفحة هبوط",
            "خدمة",
        ],
    ),
    (
        Intent.FIND_TALENT,
        [
            "hire",
            "freelancer",
            "developer",
            "designer",
            "engineer",
            "specialist",
            "توظيف",
            "فريلانسر",
            "مطور",
            "مصمم",
            "مبرمج",
            "مهندس",
            "متخصص",
        ],
    ),
]

_PRIORITY_KEYWORDS = [
    (
        Priority.SPEED,
        [
            "urgent",
            "asap",
            "fast",
            "quickly",
            "this week",
            "rush",
            "مستعجل",
            "ضروري",
            "بسرعة",
            "بسرعه",
            "الأسبوع ده",
            "عاجل",
        ],
    ),
    (
        Priority.COST,
        [
            "cheap",
            "budget",
            "affordable",
            "low cost",
            "inexpensive",
            "رخيص",
            "ميزانية محدودة",
            "تكلفة قليلة",
            "اقتصادي",
        ],
    ),
    (
        Priority.RISK,
        ["compliant", "regulated", "secure", "safe", "critical", "آمن", "امان", "حساس"],
    ),
]

# Arabic-Indic and Persian digits → ASCII, so "٥٠٠٠" and "۵۰۰۰" are read as 5000.
_DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹٬", "01234567890123456789,")

# A number is money only with a currency symbol/word right before or after it ("2026" or a
# phone number is not). "2,000 إلى 4,000 ريال" counts both: the first number joins the second.
# shortcut: the currency list is short (USD, EGP, SAR, AED) and the range joiners are a small
# set. Upgrade: extend both when real briefs show other forms.
_CUR = r"(?:usd|egp|sar|aed|جنيه|جنية|ج\.م|ريال|درهم|دولار)"
_NUM = r"\d[\d,]*"
_MONEY_RE = re.compile(
    rf"\$\s?({_NUM})"
    rf"|(?:{_CUR})\s?({_NUM})"
    rf"|({_NUM})(?:\s?(?:-|–|to|إلى|الى|لحد|و)\s?({_NUM}))?\s?{_CUR}",
    re.IGNORECASE,
)
# "5k", "5 ألف", "٥ آلاف" → 5000
_THOUSANDS_RE = re.compile(r"(\d+(?:\.\d+)?)\s?(?:k\b|ألف|الف|آلاف|الاف)", re.IGNORECASE)

# Arabic phrases → canonical English skill names. A name is only returned when it exists in
# the skill ontology, so this never invents skills the platform does not know.
# shortcut: plain substring match with no alef/taa-marbuta normalisation, and some words are
# ambiguous ("موقع" can mean location, "تطبيق" can be a web app). Upgrade: token match with
# normalised Arabic once a real Arabic skill ontology exists.
_AR_SKILL_ALIASES = {
    "لوجو": "Logo Design",
    "شعار": "Logo Design",
    "هوية بصرية": "Branding",
    "هويه بصريه": "Branding",
    "تصميم جرافيك": "Graphic Design",
    "جرافيك": "Graphic Design",
    "موقع": "Web Development",
    "متجر": "E-commerce",
    "تجارة إلكترونية": "E-commerce",
    "تسويق": "Digital Marketing",
    "سوشيال ميديا": "Social Media Marketing",
    "محتوى": "Content Writing",
    "كتابة محتوى": "Content Writing",
    "تطبيق موبايل": "Mobile Development",
    "تطبيق": "Mobile Development",
    "سيو": "SEO",
    "بايثون": "Python",
    "ريأكت": "React",
    "رياكت": "React",
    "ووردبريس": "WordPress",
    "شوبيفاي": "Shopify",
    "تحليل بيانات": "Data Analysis",
    "مونتاج": "Video Editing",
    "ترجمة": "Translation",
}

_CURRENCY_HINTS = [
    # Bare "جم" is not a hint: it sits inside words such as "جمهور" and "مجموعة".
    ("EGP", ["egp", "جنيه", "ج.م"]),
    ("SAR", ["sar", "ريال"]),
    ("AED", ["aed", "درهم"]),
    ("USD", ["usd", "$", "دولار"]),
]


def normalize(text: str) -> str:
    """Lower-case and convert Arabic-Indic digits so all heuristics see one form."""
    return text.translate(_DIGITS).lower()


def _hint_position(low: str, hint: str) -> int:
    """Index of the hint in `low`, or -1. Latin words match whole tokens only
    ("sar" is not inside "necessary"); symbols and Arabic words match as substrings."""
    if hint.isascii() and hint.isalpha():
        m = re.search(rf"(?<![a-z]){re.escape(hint)}(?![a-z])", low)
        return m.start() if m else -1
    return low.find(hint)


def detect_currency(text: str) -> str:
    """Currency code the client named, or "" when they named none (never guess USD).

    Priority rule: the hint that appears FIRST in the text wins, so an explicit
    "$" before a later "ريال" is USD. Ties (same index) cannot happen across
    different hints. Latin hints need word boundaries; see _hint_position.
    """
    low = normalize(text)
    best_pos, best_code = -1, ""
    for code, hints in _CURRENCY_HINTS:
        for h in hints:
            pos = _hint_position(low, h)
            if pos >= 0 and (best_pos < 0 or pos < best_pos):
                best_pos, best_code = pos, code
    return best_code


def classify_intent(text: str) -> Intent:
    low = normalize(text)
    for intent, kws in _INTENT_KEYWORDS:
        if any(k in low for k in kws):
            return intent
    return Intent.FIND_TALENT


def detect_priority(text: str) -> Priority:
    low = normalize(text)
    for priority, kws in _PRIORITY_KEYWORDS:
        if any(k in low for k in kws):
            return priority
    return Priority.QUALITY


def extract_skills(text: str) -> list[str]:
    """Match text against the canonical skill ontology (names + aliases)."""
    from apps.skills.models import Skill, SkillAlias

    low = normalize(text)
    found: list[str] = []
    for skill in Skill.objects.all():
        if skill.name.lower() in low and skill.name not in found:
            found.append(skill.name)
    for alias in SkillAlias.objects.select_related("skill").all():
        if alias.alias.lower() in low and alias.skill.name not in found:
            found.append(alias.skill.name)
    # Arabic phrases, resolved only to skills that exist in the ontology.
    wanted = {canon for phrase, canon in _AR_SKILL_ALIASES.items() if phrase in low}
    for canon in sorted(wanted):
        skill = Skill.objects.filter(name__iexact=canon).first()
        if skill and skill.name not in found:
            found.append(skill.name)
    return found[:12]


def extract_industry(text: str) -> str:
    from apps.skills.models import Industry

    low = text.lower()
    for ind in Industry.objects.all():
        if ind.name.lower() in low:
            return ind.name
    return ""


def extract_budget(text: str) -> tuple[float | None, float | None]:
    norm = text.translate(_DIGITS)
    matches = [float(m) * 1000 for m in _THOUSANDS_RE.findall(norm)]
    # Remove the "5k"/"5 ألف" spans so their digits are not read again below.
    rest = _THOUSANDS_RE.sub(" ", norm)
    for groups in _MONEY_RE.findall(rest):
        for g in groups:
            digits = g.replace(",", "").strip()
            if digits:
                matches.append(float(digits))
    if not matches:
        return None, None
    matches.sort()
    # A single figure stays one figure (min == max); the UI shows "about N", not a band.
    return matches[0], matches[-1]


def extract_timeline(text: str) -> str:
    low = normalize(text)
    m = re.search(r"(\d+)\s*(day|week|month)s?", low)
    if m:
        return f"{m.group(1)} {m.group(2)}s"
    ar_units = [
        ("days", ["يوم", "ايام", "أيام"]),
        ("weeks", ["أسبوع", "اسبوع", "أسابيع", "اسابيع"]),
        ("months", ["شهر", "شهور", "أشهر", "اشهر"]),
    ]
    for unit, words in ar_units:
        pattern = r"(\d+)\s*(?:" + "|".join(words) + ")"
        m = re.search(pattern, low)
        if m:
            return f"{m.group(1)} {unit}"
    if any(k in low for k in ("asap", "urgent", "مستعجل", "عاجل")):
        return "ASAP"
    return ""


def build_brief(text: str) -> dict:
    """Produce the frontend `ExtractedBrief` shape from raw text."""
    intent = classify_intent(text)
    skills = extract_skills(text)
    industry = extract_industry(text)
    budget_min, budget_max = extract_budget(text)
    timeline = extract_timeline(text)
    priority = detect_priority(text)
    currency = detect_currency(text)

    # Confidence: rewarded for structured signals present.
    signals = sum(
        [
            bool(skills),
            bool(industry),
            bool(timeline),
            budget_min is not None,
            len(text.split()) >= 8,
        ]
    )
    confidence = min(95, 40 + signals * 11)

    clarifications: list[str] = []
    missing: list[str] = []
    if not skills:
        clarifications.append("Which skills or technologies are involved?")
        missing.append("skills")
    if budget_min is None:
        clarifications.append("What is your approximate budget?")
        missing.append("budget")
    if not timeline:
        clarifications.append("What is your desired timeline?")
        missing.append("timeline")

    return {
        "goal": text.strip()[:200],
        "scope": text.strip(),
        "industry": industry,
        "skills": skills,
        "timeline": timeline,
        "budgetMin": float(budget_min) if budget_min is not None else 0,
        "budgetMax": float(budget_max) if budget_max is not None else 0,
        "currency": currency,
        "currencyKnown": bool(currency),
        # Explicit flags so the UI shows "not specified yet" instead of "$0 – $0".
        "budgetKnown": budget_min is not None,
        "missing": missing,
        "constraints": [],
        "dependencies": [],
        "expectedOutcome": "",
        "priority": priority,
        "confidence": confidence,
        "clarifications": clarifications,
        "_intent": intent,  # internal; stripped before frontend response
    }
