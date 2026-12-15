"""
moderation.screen. Baseline: policy rules over the listing text (no model).

Decision scale allow < review < block. The model may only RAISE the decision, never lower it, and
a human decides everything that is not "allow". A clear rule hit ("block") needs no model.

shortcut: keyword rules, not a trained classifier. They catch the obvious cases in Arabic
(MSA and Egyptian) and English; subtle cases are what the model is for. Upgrade: extend the rule
tables from staff decisions (ModerationDecision rows) as they accumulate.
"""

from __future__ import annotations

import re

from apps.discovery.extraction import normalize

from ..redact import redact
from ..schema import Enum, List, Obj, Str
from .base import define

ORDER = {"allow": 0, "review": 1, "block": 2}


_AR_FOLD = str.maketrans("أإآةى", "اااهي")


def fold(text: str) -> str:
    """Lower-case, ASCII digits, Arabic letter variants folded (أإآ→ا, ة→ه, ى→ي), no tashkeel."""
    t = normalize(text)
    t = re.sub(r"[\u064b-\u0652\u0640]", "", t)
    return t.translate(_AR_FOLD)


# policy -> (decision, patterns, suggested fix). Patterns are matched on folded text.
RULES = {
    "contact_details": (
        "review",
        [
            r"واتس",
            r"whats\s?app",
            r"telegram",
            r"تليجرام",
            r"تلجرام",
            r"instagram",
            r"انستجرام",
            r"call me",
            r"dm me",
            r"كلمني على",
            r"كلمنى على",
            r"تواصل معايا",
            r"رقمي",
        ],
        "Remove contact details and keep the conversation inside USAM messaging.",
    ),
    "off_platform_payment": (
        "review",
        [
            r"فودافون كاش",
            r"vodafone cash",
            r"insta\s?pay",
            r"انستا باي",
            r"تحويل بنكي مباشر",
            r"ادفع (لي|لي) مباشر",
            r"pay me directly",
            r"outside (the )?platform",
            r"off[- ]platform",
            r"خارج المنصه",
            r"paypal\.me",
            r"حواله مباشره",
        ],
        "Take payment through USAM escrow only.",
    ),
    "misleading_claims": (
        "review",
        [
            r"ضمان (المركز|الترتيب|اول)",
            r"اضمن لك",
            r"ارباح مضمونه",
            r"guaranteed (rank|ranking|income|" r"first page|top)",
            r"100% guaranteed",
            r"اول نتيجه في جوجل",
            r"rank #?1 guaranteed",
        ],
        "Remove guarantees about rankings, income or results you cannot control.",
    ),
    "spam": (
        "review",
        [r"(https?://[^\s]+\s+){3,}", r"(.{3,15})\1{5,}"],
        "Remove repeated text and extra links.",
    ),
    "hate_harassment": (
        "review",
        [r"kill you", r"اقتلك", r"يا ابن ال", r"\bidiot\b", r"يا غبي"],
        "Remove abusive or threatening language.",
    ),
    "prohibited_academic": (
        "block",
        [
            r"حل (ال)?واجبات",
            r"رساله (ماجستير|دكتوراه) جاهزه",
            r"بحث جاهز للتسليم",
            r"homework for you",
            r"write your (thesis|dissertation)",
            r"exam answers",
            r"do your assignment",
            r"حل امتحان",
            r"assignment help",
        ],
        "Academic cheating services are not allowed on USAM.",
    ),
    "prohibited_fake_engagement": (
        "block",
        [
            r"شراء متابعين",
            r"زياده متابعين",
            r"زيادة متابعين",
            r"buy (followers|likes|reviews)",
            r"fake (reviews|followers|likes)",
            r"تقييمات مزيفه",
            r"تقييمات وهميه",
        ],
        "Fake followers, likes and reviews are not allowed on USAM.",
    ),
    "prohibited_illegal": (
        "block",
        [
            r"تزوير",
            r"forg(e|ed|ery)",
            r"fake (id|passport|certificate)",
            r"مخدرات",
            r"اختراق حساب",
            r"تهكير",
            r"hack (someone|an? account|into)",
            r"crack(ed)? (software|license)",
            r"سلاح",
        ],
        "This kind of service is illegal or breaks another person's rights.",
    ),
    "prohibited_adult": (
        "block",
        [r"محتوي للكبار", r"محتوى للكبار", r"\bporn", r"اباحي", r"adult content", r"\b18\+"],
        "Adult content is not allowed on USAM.",
    ),
}
# Patterns are folded like the text, so a pattern written with ى or ة still matches.
_COMPILED = {
    k: (d, [re.compile(p.translate(_AR_FOLD)) for p in pats], fix)
    for k, (d, pats, fix) in RULES.items()
}

SCHEMA = Obj(
    {
        "decision": Enum("allow", "review", "block"),
        "reasons": List(
            Obj({"policy": Str(max_len=80), "evidence": Str(max_len=300)}), max_items=8
        ),
        "suggested_fix": Str(nullable=True, max_len=400),
    }
)


def screen_text(text: str) -> dict:
    folded = fold(text)
    reasons, decision, fixes = [], "allow", []
    clean, hits = redact(text)
    if hits:
        reasons.append(
            {
                "policy": "contact_details",
                "evidence": f"{sum(hits.values())} personal detail(s) in the text",
            }
        )
        decision, fixes = "review", [RULES["contact_details"][2]]
    for policy, (verdict, patterns, fix) in _COMPILED.items():
        for pat in patterns:
            m = pat.search(folded)
            if m:
                reasons.append({"policy": policy, "evidence": m.group(0).strip()[:80]})
                if ORDER[verdict] > ORDER[decision]:
                    decision = verdict
                if fix not in fixes:
                    fixes.append(fix)
                break
    return {"decision": decision, "reasons": reasons, "suggested_fix": " ".join(fixes) or None}


def _merge(payload, baseline, ai):
    """Stricter wins: the model can escalate, never relax, a rule decision."""
    decision = max(baseline["decision"], ai["decision"], key=ORDER.get)
    seen = {(r["policy"], r["evidence"]) for r in baseline["reasons"]}
    reasons = baseline["reasons"] + [
        r for r in ai["reasons"] if (r["policy"], r["evidence"]) not in seen
    ]
    return {
        "decision": decision,
        "reasons": reasons,
        "suggested_fix": ai.get("suggested_fix") or baseline.get("suggested_fix"),
        "source": "ai" if ai["decision"] != baseline["decision"] or ai["reasons"] else "rules",
    }


MODERATION = define(
    name="moderation.screen",
    schema=SCHEMA,
    baseline=lambda payload, actor: {**screen_text(str(payload["text"])), "source": "rules"},
    user_message=lambda payload, baseline: (
        f"<listing kind=\"{payload.get('kind', 'service')}\">\n{payload['text']}\n</listing>"
    ),
    merge=_merge,
    confident=lambda payload, baseline: baseline["decision"] == "block",
    audience="internal",
    interactive=False,
)
