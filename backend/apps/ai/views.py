"""
AI surface APIs matching the frontend aiService: /ai/messages, /ai/suggestions, /ai/reply.
All authenticated + per-user scoped. Uses the deterministic provider by default (no key needed).
"""

from __future__ import annotations

from django.core.exceptions import ValidationError as DjangoValidationError
from drf_spectacular.utils import OpenApiResponse, extend_schema, inline_serializer
from rest_framework import serializers as drf
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from apps.core.staff_actions import sensitive
from apps.staffapi.permissions import IsStaffWithPermission

from . import engines


def _list(results):
    return {"count": len(results), "next": None, "previous": None, "results": results}


@extend_schema(tags=["ai"], responses={200: OpenApiResponse(description="AIMessage list")})
class AIMessagesView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response(_list(engines.messages(request.user)))


@extend_schema(tags=["ai"], responses={200: OpenApiResponse(description="AISuggestion list")})
class AISuggestionsView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response(_list(engines.suggestions(request.user)))


@extend_schema(
    tags=["ai"],
    request=inline_serializer(name="AIReplyRequest", fields={"prompt": drf.CharField()}),
    responses={200: OpenApiResponse(description="AIMessage")},
)
class AIReplyView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        prompt = (request.data or {}).get("prompt", "")
        return Response(engines.reply(request.user, prompt))


@extend_schema(
    tags=["ai"],
    request=inline_serializer(
        name="ProposalDraftRequest",
        fields={
            "project": drf.CharField(),
            "clientName": drf.CharField(required=False, allow_blank=True),
        },
    ),
    responses={200: OpenApiResponse(description="Requirements analysis, fit and proposal draft")},
)
class AIProposalDraftView(APIView):
    """Freelancer proposal assistant. Drafts only; the freelancer sends it themselves."""

    permission_classes = [IsAuthenticated]
    # The letter step may call an external LLM, so cap it well below the global user rate.
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "ai_proposal"

    def post(self, request):
        from .proposal import build_proposal

        data = request.data
        client_name = data.get("clientName", "") if isinstance(data, dict) else None
        project = data.get("project") if isinstance(data, dict) else None
        if not isinstance(project, str) or not isinstance(client_name or "", str):
            return Response(
                {"detail": "project and clientName must be text."},
                status=400,
            )
        project = project.strip()
        if len(project) < 10:
            return Response(
                {"detail": "Paste the client's project description (at least 10 characters)."},
                status=400,
            )
        from .dalel import runtime

        project, client_name = project[:8000], (client_name or "")[:120]
        result = build_proposal(request.user, project, client_name)
        # The letter above is deterministic. When a model is enabled, a refined letter arrives
        # later through GET /ai/runs/{id}; no model call runs in this request.
        ai = runtime.submit(
            "proposal.draft",
            {"project": project, "clientName": client_name},
            actor=request.user,
            baseline=result,
        )
        return Response({**result, "ai": ai})


# ── Dalel engines: run + poll (Spec 05) ───────────────────────────────────────
_USER_ENGINES = (
    "brief.extract",
    "brief.clarify",
    "route.explain",
    "scope.blueprint",
    "match.explain",
    "proposal.draft",
    "contract.draft",
    "meeting.recap",
)
_MAX_PAYLOAD_CHARS = 20000


def _run_response(defn, payload, user):
    """Baseline now (deterministic, no network), refinement queued only when the engine is live."""
    from .dalel import runtime

    try:
        baseline = defn.baseline(payload, user)
    except (KeyError, TypeError, ValueError, AttributeError):
        return Response({"detail": "The payload does not match this engine."}, status=400)
    ai = runtime.submit(defn.name, payload, actor=user, baseline=baseline)
    return Response({"engine": defn.name, "baseline": runtime.public(baseline), "ai": ai})


@extend_schema(
    tags=["ai"],
    request=inline_serializer(
        name="AIRunRequest", fields={"engine": drf.CharField(), "payload": drf.DictField()}
    ),
    responses={200: OpenApiResponse(description="{engine, baseline, ai: {status, runId}}")},
)
class AIRunCreateView(APIView):
    """POST /ai/runs: the deterministic answer at once, plus a run id when a model is enabled."""

    permission_classes = [IsAuthenticated]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "ai_run"

    def post(self, request):
        import json

        from .dalel.base import ENGINES

        data = request.data if isinstance(request.data, dict) else {}
        name, payload = data.get("engine"), data.get("payload")
        defn = ENGINES.get(name) if isinstance(name, str) else None
        if defn is None or name not in _USER_ENGINES:
            return Response({"engine": ["Unknown engine."]}, status=400)
        if not isinstance(payload, dict):
            return Response({"payload": ["Send an object."]}, status=400)
        if any(str(k).startswith("_") for k in payload):
            return Response({"payload": ["Keys may not start with an underscore."]}, status=400)
        if len(json.dumps(payload, default=str)) > _MAX_PAYLOAD_CHARS:
            return Response({"payload": ["Too large."]}, status=400)
        return _run_response(defn, payload, request.user)


@extend_schema(tags=["ai"], responses={200: OpenApiResponse(description="AI run")})
class AIRunDetailView(APIView):
    """GET /ai/runs/{id}: poll a refinement. Only the user who started it can read it."""

    permission_classes = [IsAuthenticated]

    def get(self, request, run_id):
        from rest_framework.exceptions import NotFound

        from .dalel import runtime
        from .models import AIJob

        job = AIJob.objects.filter(uuid=run_id, actor=request.user).first()
        if job is None:
            raise NotFound("Run not found.")
        return Response(runtime.read_run(job))


STREAM_MAX_SECONDS = 30  # then the client goes back to polling GET /ai/runs/{id}
STREAM_POLL_SECONDS = 1.0


def _run_frames(run_id, user_id):
    """Server-sent events for one run: the current state at once, then again whenever it changes,
    until it is done or failed. Async, so under ASGI a waiting stream holds no worker thread
    (requirement 1.4 allows streaming endpoints on the ASGI process only)."""
    import asyncio
    import json

    from asgiref.sync import sync_to_async

    from .dalel import runtime
    from .models import AIJob

    @sync_to_async
    def read():
        job = AIJob.objects.filter(uuid=run_id, actor_id=user_id).first()
        return None if job is None else runtime.read_run(job)

    async def frames():
        waited, last = 0.0, None
        while True:
            state = await read()
            if state is None:
                yield b"event: error\ndata: {}\n\n"
                return
            snapshot = json.dumps(state, sort_keys=True, default=str)
            if snapshot != last:
                last = snapshot
                yield f"event: run\ndata: {snapshot}\n\n".encode()
            if state["status"] in ("done", "failed"):
                yield b"event: end\ndata: {}\n\n"
                return
            if waited >= STREAM_MAX_SECONDS:
                yield b"event: timeout\ndata: {}\n\n"  # keep polling GET /ai/runs/{id}
                return
            yield b": waiting\n\n"
            await asyncio.sleep(STREAM_POLL_SECONDS)
            waited += STREAM_POLL_SECONDS

    return frames()


@extend_schema(
    tags=["ai"], responses={200: OpenApiResponse(description="text/event-stream of run states")}
)
class AIRunStreamView(APIView):
    """GET /ai/runs/{id}/stream: the same run as the poll endpoint, pushed as server-sent events.
    Only the user who started the run can read it."""

    permission_classes = [IsAuthenticated]

    def get(self, request, run_id):
        from django.http import StreamingHttpResponse
        from rest_framework.exceptions import NotFound

        from .models import AIJob

        if not AIJob.objects.filter(uuid=run_id, actor=request.user).exists():
            raise NotFound("Run not found.")
        resp = StreamingHttpResponse(
            _run_frames(run_id, request.user.pk), content_type="text/event-stream"
        )
        resp["Cache-Control"] = "no-cache"
        resp["X-Accel-Buffering"] = "no"  # nginx: do not hold the frames back
        return resp


@extend_schema(
    tags=["ai"],
    request=inline_serializer(
        name="StaffDisputeSummaryRequest", fields={"disputeId": drf.UUIDField()}
    ),
    responses={200: OpenApiResponse(description="{engine, baseline, ai}")},
)
class StaffDisputeSummaryView(APIView):
    """POST /staff/ai/dispute-summary: neutral summary for a mediator. Staff only."""

    permission_classes = [IsStaffWithPermission]
    required_permission = "dispute.manage"
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "ai_run"

    @sensitive(
        "dispute.manage",
        action="staff.ai.dispute_summary",
        resource_type="dispute",
        reason_required=False,
        step_up=False,
    )
    def post(self, request):
        from rest_framework.exceptions import NotFound

        from apps.engagement.models import Dispute

        from .dalel.base import ENGINES
        from .dalel.dispute import payload_from_dispute

        try:
            dispute = (
                Dispute.objects.select_related("project")
                .filter(uuid=(request.data or {}).get("disputeId"))
                .first()
            )
        except (ValueError, TypeError, DjangoValidationError):
            dispute = None
        if dispute is None:
            raise NotFound("Dispute not found.")
        return _run_response(
            ENGINES["dispute.summarise"], payload_from_dispute(dispute), request.user
        )


@extend_schema(tags=["ai"], responses={200: OpenApiResponse(description="AI cost dashboard")})
class StaffAIOverviewView(APIView):
    """GET /staff/ai/overview: cost, cache hit rate, failures, budget use, engine routing, evals."""

    permission_classes = [IsStaffWithPermission]
    required_permission = "config.manage"
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "staff_read"

    def get(self, request):
        from apps.core import audit

        from .dashboard import overview

        data = overview()
        audit.record(
            "staff.ai.overview",
            resource_type="ai",
            after={"calls": data["totals"]["calls"]},
            actor=request.user,
            ip=request.META.get("REMOTE_ADDR") or None,
        )
        return Response(data)
