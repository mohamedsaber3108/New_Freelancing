"""Endpoints of Spec 08 tasks 1 to 5: proposal decisions, offers, contracts, signing."""

from __future__ import annotations

from decimal import Decimal

from django.http import HttpResponse
from drf_spectacular.utils import OpenApiResponse, extend_schema, inline_serializer
from rest_framework import serializers as drf
from rest_framework.exceptions import NotFound, PermissionDenied
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle, UserRateThrottle
from rest_framework.views import APIView

from apps.core.pdf import PdfUnavailable

from . import contracts, decisions, rehire
from .access import party_role, visible_contracts
from .models import ChangeRequest, ContractRecord


class _Throttle(ScopedRateThrottle):
    """The `contract_write` limit applies to writes only."""

    def allow_request(self, request, view):
        if request.method in ("GET", "HEAD", "OPTIONS"):
            return True
        view.throttle_scope = "contract_write"
        return super().allow_request(request, view)


class Base(APIView):
    permission_classes = [IsAuthenticated]
    throttle_classes = [UserRateThrottle, _Throttle]


def contract_json(c: ContractRecord, user=None) -> dict:
    return {
        "id": str(c.uuid),
        "reference": c.reference,
        "title": c.title,
        "version": c.version,
        "status": c.status,
        "billingMode": c.billing_mode,
        "currency": c.currency,
        "value": str(c.value_amount),
        "hourlyRate": str(c.hourly_rate) if c.hourly_rate is not None else None,
        "weeklyCapMinutes": c.weekly_cap_minutes,
        "ipTransfer": c.ip_transfer,
        "revisionsIncluded": c.revisions_included,
        "scope": c.scope,
        "milestones": c.milestones,
        "clauses": c.content,
        "legalReviewRequired": c.legal_review_required,
        "sha256": c.content_sha256,
        "signatures": [
            {
                "role": s.role,
                "signedAt": s.signed_at.isoformat(),
                "sha256": s.content_sha256,
                "documentSha256": s.document_sha256,
            }
            for s in c.signature_rows.all()
        ],
        "myRole": party_role(user, c) if user is not None else None,
        "parentId": str(c.parent.uuid) if c.parent_id else None,
        "financeContractId": str(c.finance_contract.uuid) if c.finance_contract_id else None,
        "pdf": [
            {"lang": d["lang"], "fileId": d["fileId"], "sha256": d["sha256"]} for d in c.documents
        ],
        # The client can rehire or start a retainer from a contract whose project was accepted.
        "completedProject": any(p.state == "accepted" for p in c.projects.all()),
    }


def _contract(user, contract_id) -> ContractRecord:
    try:
        c = (
            visible_contracts(user)
            .select_related("owner_user", "provider_user", "finance_contract", "parent")
            .prefetch_related("signature_rows", "projects")
            .filter(uuid=contract_id)
            .first()
        )
    except (ValueError, TypeError):
        c = None
    if c is None:
        raise NotFound("Contract not found.")
    return c


# ── proposals (client side) ──────────────────────────────────────────────────────
class _Decline(drf.Serializer):
    reason = drf.CharField(max_length=500, allow_blank=True, required=False, default="")


def _decision_doc(p) -> dict:
    return {
        "id": str(p.uuid),
        "status": p.status,
        "decisionReason": p.decision_reason,
        "expiresAt": p.expires_at.isoformat() if p.expires_at else None,
    }


@extend_schema(tags=["org"], request=None)
class ProposalShortlistView(Base):
    def post(self, request, proposal_id):
        return Response(_decision_doc(decisions.shortlist(request.user, proposal_id)))


@extend_schema(tags=["org"], request=_Decline)
class ProposalDeclineView(Base):
    def post(self, request, proposal_id):
        s = _Decline(data=request.data)
        s.is_valid(raise_exception=True)
        p = decisions.decline(request.user, proposal_id, s.validated_data["reason"])
        return Response(_decision_doc(p))


@extend_schema(tags=["org"], request=None)
class ProposalAcceptView(Base):
    def post(self, request, proposal_id):
        p, c = decisions.accept(request.user, proposal_id)
        c = _contract(request.user, c.uuid)
        return Response(
            {**_decision_doc(p), "contract": contract_json(c, request.user)}, status=201
        )


# ── offers ───────────────────────────────────────────────────────────────────────
@extend_schema(tags=["platform"], request=decisions.OfferInput)
class OfferSendView(Base):
    def post(self, request, conversation_id):
        return Response(
            decisions.send_offer(request.user, conversation_id, request.data), status=201
        )


@extend_schema(tags=["platform"], request=None)
class OfferAcceptView(Base):
    def post(self, request, message_id):
        c = decisions.accept_offer(request.user, message_id)
        c = _contract(request.user, c.uuid)
        return Response({"contract": contract_json(c, request.user), "next": "sign"}, status=201)


@extend_schema(tags=["platform"], request=None)
class OfferDeclineView(Base):
    def post(self, request, message_id):
        m = decisions.decline_offer(request.user, message_id)
        return Response({"id": str(m.uuid), "status": m.payload["offer"]["status"]})


# ── contracts ────────────────────────────────────────────────────────────────────
@extend_schema(tags=["contracts"], responses={200: OpenApiResponse(description="Contract list")})
class ContractsView(Base):
    def get(self, request):
        qs = (
            visible_contracts(request.user)
            .select_related("owner_user", "provider_user", "finance_contract", "parent")
            .prefetch_related("signature_rows", "projects")
            .order_by("-created_at")[:100]
        )
        rows = [contract_json(c, request.user) for c in qs]
        return Response({"count": len(rows), "next": None, "previous": None, "results": rows})


@extend_schema(tags=["contracts"])
class ContractDetailView(Base):
    def get(self, request, contract_id):
        return Response(contract_json(_contract(request.user, contract_id), request.user))


@extend_schema(tags=["contracts"], request=None)
class ContractRehireView(Base):
    """One click from a completed project: a draft with the same provider and terms."""

    def post(self, request, contract_id):
        draft, created = rehire.rehire(request.user, contract_id)
        body = contract_json(_contract(request.user, draft.uuid), request.user)
        return Response(body, status=201 if created else 200)


class _RetainerIn(drf.Serializer):
    weeklyHours = drf.IntegerField(min_value=1, max_value=rehire.MAX_WEEKLY_HOURS)


@extend_schema(tags=["contracts"], request=_RetainerIn)
class ContractRetainerView(Base):
    """One click from a completed project: an hourly draft with a weekly cap, at the provider's
    listed rate."""

    def post(self, request, contract_id):
        s = _RetainerIn(data=request.data)
        s.is_valid(raise_exception=True)
        draft, created = rehire.retainer(request.user, contract_id, s.validated_data["weeklyHours"])
        body = contract_json(_contract(request.user, draft.uuid), request.user)
        return Response(body, status=201 if created else 200)


@extend_schema(tags=["contracts"], request=None)
class ContractSendView(Base):
    def post(self, request, contract_id):
        c = contracts.send_for_signature(_contract(request.user, contract_id), request.user)
        return Response(contract_json(_contract(request.user, c.uuid), request.user))


@extend_schema(tags=["contracts"], request=None)
class ContractSignView(Base):
    """Click-to-sign. Without a fresh step-up proof this answers 403 STEP_UP_REQUIRED."""

    def post(self, request, contract_id):
        c = contracts.sign(_contract(request.user, contract_id), request.user, request)
        return Response(contract_json(_contract(request.user, c.uuid), request.user))


@extend_schema(tags=["contracts"], request=None)
class ContractFundView(Base):
    def post(self, request, contract_id):
        c = _contract(request.user, contract_id)
        return Response(contracts.start_funding(c, request.user), status=201)


class ContractDocumentView(Base):
    """Printable HTML (`?lang=en` or `ar`). Sandboxed by CSP: it cannot run scripts or load
    anything. The PDF is not built yet."""

    @extend_schema(tags=["contracts"], responses={200: OpenApiResponse(description="HTML")})
    def get(self, request, contract_id):
        c = _contract(request.user, contract_id)
        lang = request.query_params.get("lang", "en")
        resp = HttpResponse(contracts.render_html(c, lang), content_type="text/html; charset=utf-8")
        resp["Content-Security-Policy"] = "default-src 'none'; style-src 'unsafe-inline'; sandbox"
        resp["X-Content-Type-Options"] = "nosniff"
        resp["Cache-Control"] = "private, no-store"
        return resp


class ContractPdfView(Base):
    """The signed contract as a PDF: a short-lived download link and the file's SHA-256.
    `?lang=en` or `ar`. Only a signed (active) contract has one; made on first ask if the
    activation could not make it."""

    @extend_schema(tags=["contracts"], responses={200: OpenApiResponse(description="Link")})
    def get(self, request, contract_id):
        from apps.files import services as file_services
        from apps.files.models import StoredFile

        c = _contract(request.user, contract_id)
        lang = "ar" if request.query_params.get("lang") == "ar" else "en"
        if c.status != "active":
            raise NotFound("The PDF is made once both parties have signed.")
        try:
            docs = contracts.ensure_pdfs(c)
        except PdfUnavailable:
            return Response({"detail": "PDF output is not available on this server."}, status=503)
        doc = next(d for d in docs if d["lang"] == lang)
        f = StoredFile.objects.get(uuid=doc["fileId"])
        link = file_services.download_link(request.user, f)
        return Response({**link, "sha256": doc["sha256"], "lang": lang})


class _Version(drf.Serializer):
    changeRequestId = drf.UUIDField()
    scope = drf.ListField(child=drf.CharField(max_length=500), required=False, max_length=20)
    milestones = drf.ListField(
        child=inline_serializer(
            "VersionMilestone",
            {
                "name": drf.CharField(max_length=255),
                "amount": drf.DecimalField(
                    max_digits=14, decimal_places=2, min_value=Decimal("0.01")
                ),
                "days": drf.IntegerField(min_value=0, max_value=730, required=False),
            },
        ),
        required=False,
        max_length=20,
    )
    timeline = drf.CharField(max_length=120, required=False, allow_blank=True, default="")


@extend_schema(tags=["contracts"], request=_Version)
class ContractVersionView(Base):
    def post(self, request, contract_id):
        c = _contract(request.user, contract_id)
        s = _Version(data=request.data)
        s.is_valid(raise_exception=True)
        d = s.validated_data
        if party_role(request.user, c) is None:
            raise PermissionDenied("You are not a party to this contract.")
        cr = ChangeRequest.objects.filter(project__contract=c, uuid=d["changeRequestId"]).first()
        if cr is None:
            raise NotFound("Change request not found.")
        new = contracts.new_version(
            c, request.user, cr, milestones=d.get("milestones"), scope=d.get("scope"),
            timeline=d["timeline"],
        )  # fmt: skip
        return Response(contract_json(_contract(request.user, new.uuid), request.user), status=201)


@extend_schema(tags=["contracts"])
class ContractDiffView(Base):
    def get(self, request, contract_id):
        c = _contract(request.user, contract_id)
        if c.parent_id is None:
            raise NotFound("This is the first version.")
        return Response(contracts.diff_versions(c.parent, c))
