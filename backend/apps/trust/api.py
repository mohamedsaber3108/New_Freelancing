"""
User-facing trust APIs (Spec 09): double-blind reviews, skill tests, verification status, vetting
and disputes. Every read and write is scoped to the caller: an object that is not theirs is a 404.
Staff APIs are in `staff_views.py` and `apps.staffapi`.
"""

from __future__ import annotations

from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import OpenApiResponse, extend_schema
from rest_framework.exceptions import NotFound, ValidationError
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from apps.accounts import step_up
from apps.accounts.permissions import StepUpRequired

from . import disputes, kyc, reviews, skilltests, vetting
from .models import Attempt

_OK = {200: OpenApiResponse(description="OK")}


def _provider(user):
    provider = user.providers.first()
    if provider is None:
        raise NotFound("You have no provider profile.")
    return provider


def _list(rows):
    return {"count": len(rows), "next": None, "previous": None, "results": rows}


class _Base(APIView):
    permission_classes = [IsAuthenticated]


# ── reviews ──────────────────────────────────────────────────────────────────
@extend_schema(tags=["trust"], request=OpenApiTypes.OBJECT, responses=_OK)
class ReviewStatusView(_Base):
    """GET platform/review-status?projectId=: what the caller may see about a contract's reviews."""

    def get(self, request):
        try:
            project = (
                reviews.visible_review_projects(request.user)
                .select_related("provider")
                .filter(uuid=request.query_params.get("projectId"))
                .first()
            )
        except (ValueError, TypeError, Exception):  # noqa: BLE001 - malformed uuid is a 404
            project = None
        if project is None:
            raise NotFound("Contract not found.")
        return Response(reviews.status_for(request.user, project))


@extend_schema(tags=["trust"], request=OpenApiTypes.OBJECT, responses=_OK)
class ReviewRespondView(_Base):
    """POST platform/review-respond {reviewId, text}: the provider's one public response."""

    def post(self, request):
        review = reviews.respond(
            request.user, request.data.get("reviewId"), request.data.get("text")
        )
        return Response({"id": str(review.uuid), "response": review.response_text})


# ── help centre ────────────────────────────────────────────────────────────────
@extend_schema(tags=["trust"], request=OpenApiTypes.OBJECT, responses=_OK)
class DssFormulaView(APIView):
    """GET trust/help/dss: the DSS formula, weights and level thresholds, from the code itself.
    Public (help centre)."""

    permission_classes = [AllowAny]

    def get(self, request):
        from . import dss, levels

        return Response({**dss.formula_doc(), "levels": levels.levels_doc()})


# ── verification ──────────────────────────────────────────────────────────────
@extend_schema(tags=["trust"], request=OpenApiTypes.OBJECT, responses=_OK)
class VerificationStatusView(_Base):
    def get(self, request):
        return Response(_list(kyc.status_for(request.user)))


# ── skill tests ───────────────────────────────────────────────────────────────
@extend_schema(tags=["trust"], request=OpenApiTypes.OBJECT, responses=_OK)
class SkillTestListView(_Base):
    def get(self, request):
        rows = [
            {
                "id": str(t.uuid),
                "skill": t.skill.name,
                "title": t.title,
                "titleAr": t.title_ar,
                "durationMin": t.duration_min,
                "passMark": t.pass_mark,
                "questionCount": t.question_count,
                "isExample": t.is_example,
            }
            for t in skilltests.available_tests()
        ]
        return Response(_list(rows))


@extend_schema(tags=["trust"], request=OpenApiTypes.OBJECT, responses=_OK)
class SkillTestStartView(_Base):
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "skilltest_start"

    def post(self, request, uuid):
        test = skilltests.available_tests().filter(uuid=uuid).first()
        if test is None:
            raise NotFound("Test not found.")
        attempt = skilltests.start(request.user, test)
        return Response(skilltests.taking_view(attempt))


@extend_schema(tags=["trust"], request=OpenApiTypes.OBJECT, responses=_OK)
class SkillAttemptView(_Base):
    def get(self, request, uuid):
        attempt = (
            Attempt.objects.select_related("test").filter(user=request.user, uuid=uuid).first()
        )
        if attempt is None:
            raise NotFound("Attempt not found.")
        return Response(
            {**skilltests.taking_view(attempt), "result": skilltests.result_view(attempt)}
        )


@extend_schema(tags=["trust"], request=OpenApiTypes.OBJECT, responses=_OK)
class SkillAttemptAnswersView(_Base):
    def post(self, request, uuid):
        attempt = skilltests.save_answers(request.user, uuid, request.data.get("answers"))
        return Response({"saved": len(attempt.answers or {})})


@extend_schema(tags=["trust"], request=OpenApiTypes.OBJECT, responses=_OK)
class SkillAttemptSubmitView(_Base):
    def post(self, request, uuid):
        attempt = skilltests.submit(request.user, uuid, request.data.get("answers"))
        return Response(skilltests.result_view(attempt))


@extend_schema(tags=["trust"], request=OpenApiTypes.OBJECT, responses=_OK)
class SkillAttemptListView(_Base):
    """The caller's own results. Other people only ever see the public badge."""

    def get(self, request):
        rows = [
            {**skilltests.result_view(a), "test": a.test.title, "skill": a.test.skill.name}
            for a in Attempt.objects.filter(user=request.user).select_related(
                "test", "test__skill"
            )[:50]
        ]
        return Response(_list(rows))


# ── vetting ───────────────────────────────────────────────────────────────────
@extend_schema(tags=["trust"], request=OpenApiTypes.OBJECT, responses=_OK)
class VettingMeView(_Base):
    def get(self, request):
        case = vetting.open_case(_provider(request.user))
        if case is None:
            last = _provider(request.user).vetting_cases.first()
            return Response({"case": vetting.case_view(last) if last else None})
        return Response({"case": vetting.case_view(case)})

    def post(self, request):
        """Start a vetting."""
        case = vetting.start_case(_provider(request.user), request.data.get("role") or "general")
        return Response({"case": vetting.case_view(case)})


@extend_schema(tags=["trust"], request=OpenApiTypes.OBJECT, responses=_OK)
class VettingInterviewView(_Base):
    def post(self, request):
        case = vetting.open_case(_provider(request.user))
        if case is None:
            raise NotFound("No vetting in progress.")
        answers = request.data.get("answers")
        if answers is None:
            session = vetting.start_interview(case)
            return Response(vetting.interview_view(session))
        session = vetting.submit_interview(case, answers)
        return Response(vetting.interview_view(session))


# ── disputes ──────────────────────────────────────────────────────────────────
@extend_schema(tags=["trust"], request=OpenApiTypes.OBJECT, responses=_OK)
class DisputeListView(_Base):
    def get(self, request):
        rows = [
            disputes.party_view(request.user, d)
            for d in disputes.visible_disputes(request.user)
            .select_related("project__provider")
            .prefetch_related("evidence_items", "proposals")
            .order_by("-created_at")[:50]
        ]
        return Response(_list(rows))


@extend_schema(tags=["trust"], request=OpenApiTypes.OBJECT, responses=_OK)
class DisputableMilestonesView(_Base):
    """Funded milestones of the caller's contracts with no open dispute: what they may dispute."""

    def get(self, request):
        return Response(_list(disputes.disputable_milestones(request.user)))


@extend_schema(tags=["trust"], request=OpenApiTypes.OBJECT, responses=_OK)
class DisputeOpenView(_Base):
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "dispute_open"

    def post(self, request):
        d = disputes.open_dispute(
            request.user,
            request.data.get("milestoneId"),
            request.data.get("reasonCode") or "",
            request.data.get("reason") or "",
        )
        return Response(disputes.party_view(request.user, d))


@extend_schema(tags=["trust"], request=OpenApiTypes.OBJECT, responses=_OK)
class DisputeDetailView(_Base):
    def get(self, request, uuid):
        d, _ = disputes.party_dispute(request.user, uuid)
        return Response(disputes.party_view(request.user, d))


@extend_schema(tags=["trust"], request=OpenApiTypes.OBJECT, responses=_OK)
class DisputeEvidenceView(_Base):
    def post(self, request, uuid):
        data = request.data
        item = disputes.add_evidence(
            request.user,
            uuid,
            kind=data.get("kind") or "text",
            text=data.get("text") or "",
            file_ref=data.get("fileRef") or "",
            message_ref=data.get("messageRef") or "",
        )
        return Response({"id": str(item.uuid)})


@extend_schema(tags=["trust"], request=OpenApiTypes.OBJECT, responses=_OK)
class DisputeProposalView(_Base):
    def post(self, request, uuid):
        if "amountToClient" not in request.data:
            raise ValidationError({"amountToClient": "Required."})
        p = disputes.propose_split(
            request.user, uuid, request.data["amountToClient"], request.data.get("note") or ""
        )
        return Response({"id": str(p.uuid), "status": p.status})


@extend_schema(tags=["trust"], request=OpenApiTypes.OBJECT, responses=_OK)
class DisputeProposalRespondView(_Base):
    """Accepting a split moves money, so it needs a fresh step-up like other money actions."""

    def post(self, request, uuid):
        accept = bool(request.data.get("accept"))
        if accept and not step_up.is_verified(request.user, request.META.get(step_up.HEADER)):
            raise StepUpRequired()
        p = disputes.respond_to_split(request.user, uuid, accept)
        return Response({"id": str(p.uuid), "status": p.status})
