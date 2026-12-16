"""
Contracts (Spec 08 tasks 3 to 5): assemble from the clause library, version through change
requests, sign with step-up, render printable HTML.

`ContractRecord` is the legal document. `finance.Contract` is the commercial summary that the
checkout reads; it is created when both parties have signed and linked through
`ContractRecord.finance_contract` (one to one in practice).

The clause text is placeholder text marked LEGAL_REVIEW_REQUIRED until counsel approves it.
Signing is refused while any clause is unapproved, unless the operator sets
CONTRACT_ALLOW_UNREVIEWED_SIGNING (default off).

PDF: when a contract becomes active, `ensure_pdfs` renders an English and an Arabic PDF with
apps.core.pdf (reportlab, real selectable text, vendored Noto Naskh Arabic for the Arabic copy) and
stores them through apps.files. The SHA-256 of each PDF file is kept in `documents`.
"""

from __future__ import annotations

import hashlib
import json
import logging
import re
from datetime import date, timedelta
from decimal import Decimal

from django.conf import settings
from django.db import IntegrityError, transaction
from django.utils.html import escape
from rest_framework.exceptions import APIException, PermissionDenied

from apps.accounts import step_up
from apps.accounts.permissions import StepUpRequired
from apps.core import audit
from apps.core.events import emit

from . import clause_seed
from .access import notify_both, party_role
from .models import (
    ChangeRequest,
    Clause,
    ContractRecord,
    ContractTemplate,
    Milestone,
    Project,
    Signature,
)

logger = logging.getLogger(__name__)
ZERO = Decimal("0.00")
MARK = clause_seed.MARK
_VAR = re.compile(r"\{([a-z_]+)\}")
IP_RULES = ("on_payment", "on_accept", "none")
_CORE_VARIABLES = ("scope_summary", "total_price", "currency")


class ContractRefused(APIException):
    status_code = 409
    default_code = "CONTRACT_REFUSED"
    default_detail = "This contract step is not allowed now."


class UnreviewedClauses(APIException):
    status_code = 409
    default_code = "CLAUSES_NOT_APPROVED"
    default_detail = (
        "The clause wording has not been approved by counsel yet, "
        "so this contract cannot be signed."
    )


# ── clause library ───────────────────────────────────────────────────────────────
def ensure_library() -> ContractTemplate:
    """The newest template; creates the placeholder library if the table is empty."""
    t = ContractTemplate.objects.exclude(status="retired").order_by("-version").first()
    if t is None:
        clause_seed.seed(ContractTemplate, Clause)
        t = ContractTemplate.objects.exclude(status="retired").order_by("-version").first()
    return t


def _fill(text: str, values: dict) -> tuple[str, list[str]]:
    missing: list[str] = []

    def sub(m):
        name = m.group(1)
        if name in values and str(values[name]) != "":
            return str(values[name])
        missing.append(name)
        return "—"

    return _VAR.sub(sub, text), missing


def assemble(values: dict, *, template: ContractTemplate | None = None, include=()) -> tuple:
    """Pick the clauses and fill their variables. Returns (template, content, missing).

    Required clauses always go in. Optional ones go in when named in `include`, or when
    the clause has variables and every one of them has a value (REVISIONS, HOURLY).
    """
    template = template or ensure_library()
    content, missing_all = [], []
    for c in template.clauses.order_by("position", "code"):
        wanted = c.required or c.code in include
        if wanted and c.code == "HOURLY" and not values.get("hourly_rate"):
            wanted = False
        if not wanted:
            continue
        body_en, miss = _fill(c.body_en, values)
        body_ar, _ = _fill(c.body_ar, values)
        unapproved = c.legal_status != "approved" or template.status != "approved"
        content.append(
            {
                "code": c.code,
                "version": c.version,
                "title_en": c.title_en,
                "title_ar": c.title_ar,
                "body_en": body_en,
                "body_ar": body_ar,
                "legal_review_required": unapproved,
                "missing": miss,
            }
        )
        missing_all += [f"{c.code}:{m}" for m in miss]
    return template, content, missing_all


# ── building a contract ──────────────────────────────────────────────────────────
def _money(value) -> Decimal:
    return Decimal(str(value)).quantize(Decimal("0.01"))


def _reference() -> str:
    import uuid

    return f"CTR-{uuid.uuid4().hex[:8].upper()}"


def _values(c_like: dict) -> dict:
    ms = c_like["milestones"]
    cur = c_like["currency"]
    return {
        "scope_summary": c_like.get("scope_text", ""),
        "total_price": str(c_like["total"]),
        "currency": cur,
        "milestone_count": str(len(ms)),
        "milestone_list": "; ".join(
            f"{i + 1}) {m['name']} - {m['amount']} {cur}" for i, m in enumerate(ms)
        ),
        "start_date": c_like.get("start_date", ""),
        "timeline": c_like.get("timeline", ""),
        "revisions": str(c_like.get("revisions", "")),
        "ip_transfer": c_like.get("ip_transfer", "on_payment"),
        "hourly_rate": str(c_like.get("hourly_rate") or ""),
        "weekly_cap_hours": str(c_like.get("weekly_cap_hours") or ""),
    }


def create_contract(
    *,
    client,
    provider_user,
    title: str,
    scope: list[str],
    milestones: list[dict],
    currency: str,
    timeline: str = "",
    revisions: int = 2,
    ip_transfer: str = "on_payment",
    organization=None,
    proposal=None,
    billing_mode: str = "fixed",
    hourly_rate=None,
    weekly_cap_minutes=None,
) -> ContractRecord:
    """Draft a contract. Prices come from the caller (server data), never from a client body."""
    if ip_transfer not in IP_RULES:
        raise ContractRefused("Unknown IP transfer rule.")
    ms = [
        {
            "name": str(m["name"])[:255],
            "amount": str(_money(m["amount"])),
            "days": int(m.get("days") or 0),
        }
        for m in milestones
    ]
    total = sum((Decimal(m["amount"]) for m in ms), ZERO)
    if billing_mode == "fixed" and (not ms or total <= 0):
        raise ContractRefused("A fixed-price contract needs milestones with a price.")
    if billing_mode == "hourly" and (not hourly_rate or Decimal(str(hourly_rate)) <= 0):
        raise ContractRefused("An hourly contract needs an hourly rate.")
    weekly_cap_hours = (
        (str(Decimal(weekly_cap_minutes) / 60) if weekly_cap_minutes else "")
        .rstrip("0")
        .rstrip(".")
    )
    values = _values(
        {
            "scope_text": "; ".join(scope)[:1500],
            "total": total,
            "currency": currency,
            "milestones": ms,
            "timeline": timeline,
            "revisions": revisions,
            "ip_transfer": ip_transfer,
            "hourly_rate": hourly_rate,
            "weekly_cap_hours": weekly_cap_hours,
        }
    )
    with transaction.atomic():
        template, content, missing = assemble(
            values, include=("HOURLY",) if billing_mode == "hourly" else ()
        )
        core_missing = [m for m in missing if m.split(":")[1] in _CORE_VARIABLES]
        if core_missing:
            raise ContractRefused(f"The contract is missing: {', '.join(core_missing)}.")
        contract = ContractRecord.objects.create(
            organization=organization,
            owner_user=client,
            provider_user=provider_user,
            proposal=proposal,
            template=template,
            reference=_reference(),
            title=title[:255],
            counterparty=(provider_user.get_full_name() if provider_user else "")[:200],
            status="draft",
            contract_type="Hourly" if billing_mode == "hourly" else "Fixed price",
            billing_mode=billing_mode,
            hourly_rate=hourly_rate,
            weekly_cap_minutes=weekly_cap_minutes,
            value_amount=total,
            currency=currency,
            version=1,
            scope=list(scope),
            milestones=ms,
            terms=[],
            ip_transfer=ip_transfer,
            revisions_included=revisions,
            content=content,
            legal_review_required=any(c["legal_review_required"] for c in content),
        )
        audit.record(
            "contract.drafted", resource_type="contract", resource_id=str(contract.uuid),
            after={"version": 1, "total": str(total)}, actor=client,
        )  # fmt: skip
        emit("contract.drafted", "contract", str(contract.uuid), {"total": str(total)})
    return contract


# ── hashing and rendering ────────────────────────────────────────────────────────
def canonical(contract: ContractRecord) -> dict:
    """Everything a signer agrees to. The hash is taken over this, nothing else."""
    return {
        "reference": contract.reference,
        "version": contract.version,
        "title": contract.title,
        "currency": contract.currency,
        "value": str(contract.value_amount),
        "billing_mode": contract.billing_mode,
        "hourly_rate": str(contract.hourly_rate or ""),
        "weekly_cap_minutes": contract.weekly_cap_minutes,
        "ip_transfer": contract.ip_transfer,
        "revisions_included": contract.revisions_included,
        "scope": contract.scope,
        "milestones": contract.milestones,
        "clauses": contract.content,
        "client": str(contract.owner_user.uuid) if contract.owner_user_id else "",
        "provider": str(contract.provider_user.uuid) if contract.provider_user_id else "",
    }


def content_hash(contract: ContractRecord) -> str:
    raw = json.dumps(canonical(contract), sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


_I18N = {
    "en": {
        "dir": "ltr",
        "draft_banner": (
            "DRAFT WORDING. The clause text below is placeholder text (LEGAL_REVIEW_REQUIRED). "
            "It has not been approved by counsel and is not final legal text."
        ),
        "version": "Version",
        "ref": "Reference",
        "hash": "SHA-256 of the contract content",
        "signatures": "Signatures",
        "unsigned": "Not signed yet",
        "signed_by": "Signed by",
        "at": "at",
        "client": "Client",
        "provider": "Provider",
    },
    "ar": {
        "dir": "rtl",
        "draft_banner": (
            "صياغة مبدئية. نصوص البنود أدناه نصوص مؤقتة (LEGAL_REVIEW_REQUIRED) "
            "لم يعتمدها المستشار القانوني وليست نصًا قانونيًا نهائيًا."
        ),
        "version": "النسخة",
        "ref": "المرجع",
        "hash": "بصمة SHA-256 لمحتوى العقد",
        "signatures": "التوقيعات",
        "unsigned": "لم يوقّع بعد",
        "signed_by": "وقّع",
        "at": "في",
        "client": "العميل",
        "provider": "مقدم الخدمة",
    },
}


def agreement_pdf_sha256(contract: ContractRecord) -> str:
    """SHA-256 of the agreement PDF without the signature block: the same bytes for both signers
    while the content is unchanged, so each signature binds to what was on the page (req 3.2).
    Empty string when no PDF can be rendered here (no font); the content hash still binds."""
    from apps.core.pdf import PdfUnavailable, render_pdf

    try:
        title, lines = pdf_lines(contract, "en", with_signatures=False)
        return hashlib.sha256(render_pdf(title, lines)).hexdigest()
    except PdfUnavailable:
        return ""


def pdf_lines(
    contract: ContractRecord, lang: str, *, with_signatures: bool = True
) -> tuple[str, list[str]]:
    """Title and text lines of the contract PDF. The same facts as the printable HTML."""
    t = _I18N[lang]
    lines = [
        f"{t['ref']}: {contract.reference}   {t['version']}: {contract.version}",
        f"{contract.currency} {contract.value_amount}",
        "",
    ]
    if contract.legal_review_required:
        lines += [t["draft_banner"], ""]
    for m in contract.milestones:
        lines.append(f"- {m.get('name', '')}: {m.get('amount', '')} {contract.currency}")
    lines.append("")
    for c in contract.content:
        lines += [c["title_" + lang], c["body_" + lang], ""]
    if with_signatures:
        lines.append(t["signatures"])
        sigs = contract.signature_rows.select_related("user").order_by("signed_at")
        for s in sigs:
            who = s.user.get_full_name() or "Member"
            lines.append(
                f"{t.get(s.role, s.role)}: {t['signed_by']} {who} {t['at']} "
                f"{s.signed_at.isoformat(timespec='seconds')}"
            )
        if not sigs:
            lines.append(t["unsigned"])
    lines += ["", f"{t['hash']}: {contract.content_sha256 or content_hash(contract)}"]
    return contract.title, lines


def ensure_pdfs(contract: ContractRecord) -> list[dict]:
    """Make the signed contract's PDFs once (English and Arabic) and keep them.

    The PDF bytes are stored as a platform file (retention follows the legal policy) and their
    SHA-256 goes into `documents`, so the hash is over the file itself and not only the content.
    Called when the contract becomes active, and again lazily by the document view. Safe to call
    twice: an existing file is never replaced. Returns the `documents` rows."""
    from apps.core.pdf import render_pdf
    from apps.files import services as file_services
    from apps.files.models import FileScope

    with transaction.atomic():
        c = ContractRecord.objects.select_for_update().get(pk=contract.pk)
        if c.status != "active":
            return list(c.documents)
        have = {d["lang"] for d in c.documents}
        docs = list(c.documents)
        for lang in ("en", "ar"):
            if lang in have:
                continue
            title, lines = pdf_lines(c, lang)
            data = render_pdf(title, lines, rtl=lang == "ar")
            f = file_services.store_generated(
                c.owner_user,
                scope=FileScope.DOCUMENT,
                context_id=str(c.uuid),
                name=f"{c.reference}-v{c.version}-{lang}.pdf",
                data=data,
                mime="application/pdf",
            )
            docs.append({"lang": lang, "fileId": str(f.uuid), "sha256": f.sha256, "size": f.size})
        c.documents = docs
        c.save(update_fields=["documents", "updated_at"])
        audit.record(
            "contract.pdf_stored", resource_type="contract", resource_id=str(c.uuid),
            after={"documents": [{"lang": d["lang"], "sha256": d["sha256"]} for d in docs]},
        )  # fmt: skip
    return docs


def render_html(contract: ContractRecord, lang: str = "en") -> str:
    """Printable HTML (Arabic is right to left). All values are escaped."""
    lang = lang if lang in _I18N else "en"
    t = _I18N[lang]
    clauses = "".join(
        f"<section><h2>{escape(c['title_' + lang])}</h2>"
        f"<p>{escape(c['body_' + lang])}</p></section>"
        for c in contract.content
    )
    sigs = (
        "".join(
            f"<li>{escape(t.get(s.role, s.role))}: {escape(t['signed_by'])} "
            f"{escape(s.user.get_full_name() or 'Member')} {escape(t['at'])} "
            f"{escape(s.signed_at.isoformat(timespec='seconds'))}</li>"
            for s in contract.signature_rows.select_related("user").order_by("signed_at")
        )
        or f"<li>{escape(t['unsigned'])}</li>"
    )
    banner = (
        f'<p class="banner" role="alert">{escape(t["draft_banner"])}</p>'
        if contract.legal_review_required
        else ""
    )
    digest = contract.content_sha256 or content_hash(contract)
    return (
        f'<!doctype html><html lang="{lang}" dir="{t["dir"]}"><head><meta charset="utf-8">'
        f"<title>{escape(contract.title)}</title>"
        "<style>body{font-family:'Readex Pro',Tahoma,Arial,sans-serif;max-width:46rem;"
        "margin:2rem auto;line-height:1.7}.banner{border:2px solid #b00;padding:.75rem}"
        "code{word-break:break-all}@media print{.banner{border-color:#000}}</style></head><body>"
        f"<h1>{escape(contract.title)}</h1>"
        f"<p>{escape(t['ref'])}: {escape(contract.reference)} · {escape(t['version'])}: "
        f"{contract.version}</p>{banner}{clauses}"
        f"<h2>{escape(t['signatures'])}</h2><ul>{sigs}</ul>"
        f"<p>{escape(t['hash'])}: <code>{digest}</code></p></body></html>"
    )


# ── signing ──────────────────────────────────────────────────────────────────────
def send_for_signature(contract: ContractRecord, user) -> ContractRecord:
    """Freeze the content and its hash, then ask both parties to sign."""
    with transaction.atomic():
        c = ContractRecord.objects.select_for_update().get(pk=contract.pk)
        if party_role(user, c) is None:
            raise PermissionDenied("You are not a party to this contract.")
        if c.status != "draft":
            raise ContractRefused("Only a draft can be sent for signature.")
        if c.provider_user_id is None:
            raise ContractRefused("The contract has no provider yet.")
        c.content_sha256 = content_hash(c)
        c.status = "pending_signatures"
        c.save(update_fields=["content_sha256", "status", "updated_at"])
        audit.record(
            "contract.sent_for_signature", resource_type="contract", resource_id=str(c.uuid),
            after={"sha256": c.content_sha256}, actor=user,
        )  # fmt: skip
        emit("contract.sent_for_signature", "contract", str(c.uuid), {"version": c.version})
        for other in {c.owner_user, c.provider_user} - {user}:
            notify_both(
                other, "contract.sign_requested", c.uuid,
                ("Contract ready to sign", c.title), ("العقد جاهز للتوقيع", c.title),
            )  # fmt: skip
    return c


def _ip(request) -> str | None:
    return request.META.get("REMOTE_ADDR") or None


def sign(contract: ContractRecord, user, request) -> ContractRecord:
    """Click-to-sign. Needs a fresh step-up proof. Records who, when, IP, agent and the hash."""
    token = request.META.get(step_up.HEADER)
    if not step_up.is_verified(user, token):
        raise StepUpRequired()
    with transaction.atomic():
        c = ContractRecord.objects.select_for_update().get(pk=contract.pk)
        role = party_role(user, c)
        if role is None:
            raise PermissionDenied("You are not a party to this contract.")
        if c.status != "pending_signatures":
            raise ContractRefused("This contract is not open for signing.")
        if c.legal_review_required and not getattr(
            settings, "CONTRACT_ALLOW_UNREVIEWED_SIGNING", False
        ):
            raise UnreviewedClauses()
        if content_hash(c) != c.content_sha256:
            # The text changed after it was sent: never sign something other than what was sent.
            raise ContractRefused("The contract changed after it was sent. Send it again.")
        if c.signature_rows.filter(role=role).exists():
            raise ContractRefused("This side has already signed.")
        try:
            sig = Signature.objects.create(
                contract=c,
                user=user,
                role=role,
                ip=_ip(request),
                user_agent=request.META.get("HTTP_USER_AGENT", "")[:300],
                step_up_ref=hashlib.sha256(token.encode()).hexdigest()[:32],
                content_sha256=c.content_sha256,
                document_sha256=agreement_pdf_sha256(c),
            )
        except IntegrityError:
            raise ContractRefused("You have already signed.") from None
        c.signatures = list(c.signatures) + [
            {"role": role, "user": str(user.uuid), "at": sig.signed_at.isoformat(),
             "sha256": c.content_sha256}  # fmt: skip
        ]
        c.save(update_fields=["signatures", "updated_at"])
        audit.record(
            "contract.signed", resource_type="contract", resource_id=str(c.uuid),
            after={"role": role, "sha256": c.content_sha256}, ip=_ip(request), actor=user,
        )  # fmt: skip
        emit("contract.signed", "contract", str(c.uuid), {"role": role})
        if c.signature_rows.values("role").distinct().count() == 2:
            _activate(c)
        else:
            other = c.provider_user if role == "client" else c.owner_user
            notify_both(
                other, "contract.signed_by_other", c.uuid,
                ("The other party signed", c.title), ("وقّع الطرف الآخر", c.title),
            )  # fmt: skip
    return c


def _activate(c: ContractRecord) -> None:
    from apps.finance.models import Contract as FinanceContract

    c.status = "active"
    c.is_signed = True
    c.starts_at = c.starts_at or date.today()
    if c.finance_contract_id is None:
        today = date.today()
        fc = FinanceContract.objects.create(
            reference=c.reference,
            provider_name=c.counterparty or "Provider",
            engagement=c.title,
            scope=list(c.scope),
            deliverables=[m["name"] for m in c.milestones],
            milestones=[
                {
                    "name": m["name"],
                    "amount": float(m["amount"]),
                    "due": (today + timedelta(days=m["days"])).isoformat() if m["days"] else "",
                    "acceptance": "Client acceptance required",
                }
                for m in c.milestones
            ],
            currency=c.currency,
            total=c.value_amount,
            status="signed",
        )
        c.finance_contract = fc
    c.save()
    if c.parent_id:
        # Spec 08 task 4: the new version changes the live milestones before the project is
        # relinked. A refusal here rolls the signature back (the whole signing is one transaction).
        applied = apply_to_live_milestones(c)
        ContractRecord.objects.filter(pk=c.parent_id, status="active").update(status="superseded")
        Project.objects.filter(contract_id=c.parent_id).update(contract=c)
        if any(applied.values()):
            audit.record(
                "contract.version_applied", resource_type="contract", resource_id=str(c.uuid),
                after={"version": c.version, **applied},
            )  # fmt: skip
    audit.record(
        "contract.activated", resource_type="contract", resource_id=str(c.uuid),
        after={"version": c.version},
    )  # fmt: skip
    emit("contract.activated", "contract", str(c.uuid), {"version": c.version})
    try:
        ensure_pdfs(c)
    except Exception:  # noqa: BLE001 - signing must not fail because a PDF could not be made
        # No font on this host, or storage down. The document view retries on the next read.
        logger.warning("could not store the PDF of contract %s", c.pk, exc_info=True)
    for u in (c.owner_user, c.provider_user):
        notify_both(
            u, "contract.active", c.uuid,
            ("Contract signed by both parties", c.title), ("وقّع الطرفان العقد", c.title),
        )  # fmt: skip


def _is_settled(m: Milestone) -> bool:
    return m.payment in ("released", "refunded") or m.acceptance == "accepted"


@transaction.atomic
def apply_to_live_milestones(c: ContractRecord, *, dry_run: bool = False) -> dict:
    """Make the live milestones of the parent's projects match version `c` (Spec 08 task 4).

    Milestones are matched by position. Rules, so that money and history are never rewritten:
    - a settled milestone (released, refunded or accepted) must stay as it is;
    - a funded milestone keeps its amount (the escrow holds it); its name and due date may change.
      To add money, the new version adds another milestone;
    - an unfunded milestone may change name, amount and due date;
    - extra milestones in the version are created unfunded;
    - live milestones missing from the version are removed only when unfunded, untouched and
      without submissions. Otherwise the version is refused.
    `dry_run=True` runs every check and writes nothing. Hourly contracts have no milestone list.
    Returns {"updated": n, "created": n, "removed": n}.
    """
    out = {"updated": 0, "created": 0, "removed": 0}
    if not c.parent_id or c.billing_mode == "hourly":
        return out
    today = date.today()
    wanted = [
        (m["name"], Decimal(str(m["amount"])), m.get("days") or 0) for m in (c.milestones or [])
    ]
    before = [m.get("days") or 0 for m in (c.parent.milestones if c.parent_id else [])]
    projects = Project.objects.select_for_update().filter(contract_id=c.parent_id)
    for project in projects:
        live = list(project.milestones.select_for_update().order_by("position", "created_at"))
        for i, (name, amount, days) in enumerate(wanted):
            due = today + timedelta(days=days) if days else None
            if i >= len(live):
                out["created"] += 1
                if not dry_run:
                    Milestone.objects.create(
                        project=project, name=name, amount=amount, currency=c.currency,
                        due=due, payment="unfunded", acceptance="pending", position=i,
                    )  # fmt: skip
                continue
            m = live[i]
            if _is_settled(m) and (m.name != name or m.amount != amount):
                raise ContractRefused(
                    f"Milestone {i + 1} is already paid or accepted, so it cannot change. "
                    "Add a new milestone instead."
                )
            if _is_settled(m):
                continue
            if m.payment == "funded" and m.amount != amount:
                raise ContractRefused(
                    f"Milestone {i + 1} is funded, so its amount cannot change. "
                    "Add a new milestone for the extra amount."
                )
            # The due date moves only when the version changed this milestone's days. Otherwise
            # "days from signing" would push every unchanged milestone later.
            days_changed = bool(days) and (i >= len(before) or before[i] != days)
            if (m.name, m.amount) != (name, amount) or days_changed:
                out["updated"] += 1
                if not dry_run:
                    m.name, m.amount = name, amount
                    fields = ["name", "amount", "updated_at"]
                    if days_changed:
                        m.due = due
                        fields.append("due")
                    m.save(update_fields=fields)
        for m in live[len(wanted) :]:
            removable = (
                m.payment == "unfunded" and m.acceptance == "pending" and m.progress == 0
                and not m.submissions.exists()
            )  # fmt: skip
            if not removable:
                raise ContractRefused(
                    f"Milestone '{m.name}' has money or work on it, so the new version cannot "
                    "remove it."
                )
            out["removed"] += 1
            if not dry_run:
                m.delete()
        if not dry_run:
            project.budget_amount = sum((a for _, a, _ in wanted), ZERO)
            project.save(update_fields=["budget_amount", "updated_at"])
    return out


# ── versions through change requests ─────────────────────────────────────────────
def new_version(contract: ContractRecord, user, change: ChangeRequest, *, milestones=None,
                scope=None, timeline: str = "") -> ContractRecord:  # fmt: skip
    """Draft version n+1 from an approved change request. Both parties must sign it again."""
    with transaction.atomic():
        old = ContractRecord.objects.select_for_update().get(pk=contract.pk)
        if party_role(user, old) is None:
            raise PermissionDenied("You are not a party to this contract.")
        if old.status != "active":
            raise ContractRefused("Only an active contract can get a new version.")
        if change.status != "approved":
            raise ContractRefused("The change request must be approved first.")
        if not Project.objects.filter(contract=old, pk=change.project_id).exists():
            raise ContractRefused("This change request belongs to another project.")
        if ContractRecord.objects.filter(
            parent=old, status__in=("draft", "pending_signatures")
        ).exists():
            raise ContractRefused("A newer version is already waiting.")
        ms = milestones or old.milestones
        total = sum((Decimal(str(m["amount"])) for m in ms), ZERO)
        new = create_contract(
            client=old.owner_user,
            provider_user=old.provider_user,
            title=old.title,
            scope=scope or old.scope,
            milestones=[
                {"name": m["name"], "amount": m["amount"], "days": m.get("days", 0)} for m in ms
            ],
            currency=old.currency,
            timeline=timeline,
            revisions=old.revisions_included,
            ip_transfer=old.ip_transfer,
            organization=old.organization,
            proposal=old.proposal,
            billing_mode=old.billing_mode,
            hourly_rate=old.hourly_rate,
            weekly_cap_minutes=old.weekly_cap_minutes,
        )
        new.version = old.version + 1
        new.parent = old
        new.change_request = change
        new.reference = old.reference
        new.value_amount = total
        new.content = assemble_with(old, new)
        new.legal_review_required = any(c["legal_review_required"] for c in new.content)
        new.save()
        # Refuse now, not at signing, a version that cannot be applied to the live milestones.
        # Raising rolls back the draft created above.
        apply_to_live_milestones(new, dry_run=True)
        audit.record(
            "contract.version_drafted", resource_type="contract", resource_id=str(new.uuid),
            after={"version": new.version, "change_request": str(change.uuid)}, actor=user,
        )  # fmt: skip
    return new


def assemble_with(old: ContractRecord, new: ContractRecord) -> list:
    """Re-fill the clauses of `old`'s template with the numbers of `new`."""
    ms = new.milestones
    values = _values(
        {
            "scope_text": "; ".join(new.scope)[:1500],
            "total": new.value_amount,
            "currency": new.currency,
            "milestones": ms,
            "revisions": new.revisions_included,
            "ip_transfer": new.ip_transfer,
            "hourly_rate": new.hourly_rate,
            "weekly_cap_hours": (
                str(Decimal(new.weekly_cap_minutes) / 60).rstrip("0").rstrip(".")
                if new.weekly_cap_minutes
                else ""
            ),
        }
    )
    _, content, _ = assemble(
        values, template=old.template, include=("HOURLY",) if new.billing_mode == "hourly" else ()
    )
    return content


def diff_versions(a: ContractRecord, b: ContractRecord) -> dict:
    """What changed between two versions: price, milestones and clause text."""
    by_code_a = {c["code"]: c for c in a.content}
    by_code_b = {c["code"]: c for c in b.content}
    changed = [
        {"code": code, "before": by_code_a.get(code), "after": by_code_b.get(code)}
        for code in sorted(set(by_code_a) | set(by_code_b))
        if by_code_a.get(code) != by_code_b.get(code)
    ]
    return {
        "from": a.version,
        "to": b.version,
        "value": {"before": str(a.value_amount), "after": str(b.value_amount)},
        "milestones": {"before": a.milestones, "after": b.milestones},
        "clauses": changed,
    }


# ── funding hook ─────────────────────────────────────────────────────────────────
def start_funding(contract: ContractRecord, user) -> dict:
    """Create the checkout order from the signed contract. The server price is the only price."""
    from apps.finance import commerce

    if not (user.id == contract.owner_user_id or party_role(user, contract) == "client"):
        raise PermissionDenied("Only the client funds a contract.")
    if contract.status != "active" or contract.finance_contract_id is None:
        raise ContractRefused("Both parties must sign before funding.")
    if contract.billing_mode != "fixed":
        raise ContractRefused("Hourly contracts are billed from approved timesheets.")
    fc = contract.finance_contract
    cur, total = fc.currency, fc.total
    # No fee or tax is added here: the provider's platform fee is taken at release (fees module).
    payload = {
        "contract": {
            "id": str(fc.uuid),
            "providerName": fc.provider_name,
            "engagement": fc.engagement,
            "scope": fc.scope,
            "milestones": fc.milestones,
        },
        "quote": {
            "currency": cur,
            "subtotal": float(total),
            "platformFee": 0,
            "taxes": 0,
            "total": float(total),
        },
        "fundingMode": "full",
    }
    checkout = commerce.build_checkout(payload, user=user)
    return {
        "contractId": str(contract.uuid),
        "financeContractId": str(fc.uuid),
        "checkout": checkout,
    }


def link_project(project: Project, order) -> None:
    """After a funded order creates its project, tie the project to the signed contract."""
    fc_id = getattr(order, "contract_id", None)
    if not fc_id:
        return
    rec = ContractRecord.objects.filter(finance_contract_id=fc_id, status="active").first()
    if rec is None:
        return
    from .access import provider_for

    project.contract = rec
    project.organization = rec.organization
    if rec.owner_user_id and project.client_user_id is None:
        project.client_user = rec.owner_user
    if rec.provider_user_id:
        project.provider = provider_for(rec.provider_user)
    project.save()
    Milestone.objects.filter(project=project).update(revisions_included=rec.revisions_included)
