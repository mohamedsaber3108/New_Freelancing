"""
Finance console (Spec 12, task 3): read views over the finance data plus the maker/checker actions.

Reads are audited like every staff list (filter names and count only). Money actions need the
named permission, the MFA claim, a fresh step-up and a reason, and write an audit row with
before/after (`@sensitive`). Nothing here moves money by itself:

- refunds: staff A asks (POST /refunds/<uuid>/execute, in apps.finance.governance_views) and a
  DIFFERENT staff B approves in `StaffApprovalDecisionView`; only then the ledger posting runs.
- payout batches: the maker drafts, a DIFFERENT checker approves (apps.billing.batches rule),
  then export and mark-paid, each with its own step-up and audit row.
"""

from __future__ import annotations

from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema
from rest_framework import serializers
from rest_framework import status as http
from rest_framework.response import Response

from apps.billing import batches
from apps.billing.models import PayoutBatch
from apps.core import staff_actions
from apps.core.models import MakerChecker
from apps.core.staff_actions import sensitive
from apps.finance.models import (
    LedgerTransaction,
    Order,
    PaymentIntent,
    ReconciliationMismatch,
    RefundCase,
)

from .views import StaffReadViewSet, StaffWriteView


def _status_filter(qs, params, field="status"):
    if params.get("status"):
        qs = qs.filter(**{field: params["status"][:32]})
    return qs


class IntentSerializer(serializers.ModelSerializer):
    class Meta:
        model = PaymentIntent
        fields = ["uuid", "reference", "gateway", "method", "amount", "currency", "status",
                  "created_at"]  # fmt: skip
        read_only_fields = fields


class OrderSerializer(serializers.ModelSerializer):
    class Meta:
        model = Order
        fields = ["uuid", "provider_name", "engagement", "currency", "subtotal", "platform_fee",
                  "total", "status", "created_at"]  # fmt: skip
        read_only_fields = fields


class LedgerEntrySerializer(serializers.Serializer):
    account = serializers.CharField(source="account.code")
    debit = serializers.DecimalField(max_digits=14, decimal_places=2)
    credit = serializers.DecimalField(max_digits=14, decimal_places=2)


class LedgerTransactionSerializer(serializers.ModelSerializer):
    entries = LedgerEntrySerializer(many=True, read_only=True)

    class Meta:
        model = LedgerTransaction
        fields = ["uuid", "reference", "kind", "memo", "created_at", "entries"]
        read_only_fields = fields


class MismatchSerializer(serializers.ModelSerializer):
    run = serializers.UUIDField(source="run.uuid")
    provider = serializers.CharField(source="run.provider")

    class Meta:
        model = ReconciliationMismatch
        fields = ["uuid", "run", "provider", "mismatch_type", "payment_reference",
                  "provider_reference", "detail", "status", "created_at"]  # fmt: skip
        read_only_fields = fields


class RefundCaseSerializer(serializers.ModelSerializer):
    pending_approval = serializers.SerializerMethodField()

    class Meta:
        model = RefundCase
        fields = ["uuid", "order_reference", "engagement_type", "amount_requested",
                  "amount_approved", "currency", "status", "reason", "created_at",
                  "pending_approval"]  # fmt: skip
        read_only_fields = fields

    def get_pending_approval(self, obj) -> str | None:
        return self.context.get("pending", {}).get(str(obj.uuid))


class BatchSerializer(serializers.ModelSerializer):
    maker = serializers.SerializerMethodField()
    checker = serializers.SerializerMethodField()

    class Meta:
        model = PayoutBatch
        fields = ["uuid", "reference", "currency", "total_amount", "item_count", "status",
                  "maker", "checker", "approved_at", "created_at"]  # fmt: skip
        read_only_fields = fields

    def get_maker(self, obj) -> str | None:
        return obj.maker.email if obj.maker_id else None

    def get_checker(self, obj) -> str | None:
        return obj.checker.email if obj.checker_id else None


class BatchItemSerializer(serializers.Serializer):
    reference = serializers.CharField()
    amount = serializers.DecimalField(max_digits=14, decimal_places=2)
    currency = serializers.CharField()
    status = serializers.CharField()
    provider = serializers.UUIDField(source="provider_user.uuid")


class BatchDetailSerializer(BatchSerializer):
    items = BatchItemSerializer(many=True, read_only=True)

    class Meta(BatchSerializer.Meta):
        fields = [*BatchSerializer.Meta.fields, "items"]
        read_only_fields = fields


class ApprovalSerializer(serializers.ModelSerializer):
    maker = serializers.EmailField(source="maker.email")
    checker = serializers.SerializerMethodField()

    class Meta:
        model = MakerChecker
        fields = ["uuid", "action", "resource_type", "resource_id", "payload", "status", "maker",
                  "maker_reason", "checker", "checker_reason", "decided_at", "result",
                  "created_at"]  # fmt: skip
        read_only_fields = fields

    def get_checker(self, obj) -> str | None:
        return obj.checker.email if obj.checker_id else None


class IntentViewSet(StaffReadViewSet):
    required_permission = "finance.read"
    audit_name = "finance.intents"
    resource_type = "payment_intent"
    list_serializer_class = IntentSerializer

    def get_queryset(self):
        p = self.request.query_params
        qs = PaymentIntent.objects.order_by("-created_at", "pk")
        qs = _status_filter(qs, p)
        if p.get("q"):
            qs = qs.filter(reference__icontains=p["q"][:64])
        return qs


class OrderViewSet(StaffReadViewSet):
    required_permission = "finance.read"
    audit_name = "finance.orders"
    resource_type = "order"
    list_serializer_class = OrderSerializer

    def get_queryset(self):
        return _status_filter(
            Order.objects.order_by("-created_at", "pk"), self.request.query_params
        )


class LedgerViewSet(StaffReadViewSet):
    """Ledger explorer. Read-only: the ledger models refuse updates and deletes."""

    required_permission = "ledger.read"
    audit_name = "finance.ledger"
    resource_type = "ledger_transaction"
    list_serializer_class = LedgerTransactionSerializer

    def get_queryset(self):
        p = self.request.query_params
        qs = LedgerTransaction.objects.prefetch_related("entries__account").order_by(
            "-created_at", "pk"
        )
        if p.get("kind"):
            qs = qs.filter(kind=p["kind"][:32])
        if p.get("q"):
            qs = qs.filter(reference__icontains=p["q"][:64])
        return qs


class MismatchViewSet(StaffReadViewSet):
    required_permission = "finance.read"
    audit_name = "finance.mismatches"
    resource_type = "reconciliation_mismatch"
    list_serializer_class = MismatchSerializer

    def get_queryset(self):
        qs = ReconciliationMismatch.objects.select_related("run").order_by("-created_at", "pk")
        return _status_filter(qs, self.request.query_params)


class RefundViewSet(StaffReadViewSet):
    required_permission = "finance.read"
    audit_name = "finance.refunds"
    resource_type = "refund_case"
    list_serializer_class = RefundCaseSerializer

    def get_queryset(self):
        return _status_filter(
            RefundCase.objects.order_by("-created_at", "pk"), self.request.query_params
        )

    def get_serializer_context(self):
        ctx = super().get_serializer_context()
        ctx["pending"] = dict(
            MakerChecker.objects.filter(action="refund.execute", status="pending").values_list(
                "resource_id", "uuid"
            )
        )
        ctx["pending"] = {k: str(v) for k, v in ctx["pending"].items()}
        return ctx


class PayoutBatchViewSet(StaffReadViewSet):
    required_permission = "payout.read"
    audit_name = "finance.payout_batches"
    resource_type = "payout_batch"
    list_serializer_class = BatchSerializer
    detail_serializer_class = BatchDetailSerializer

    def get_queryset(self):
        qs = (
            PayoutBatch.objects.select_related("maker", "checker")
            .prefetch_related("items__provider_user")
            .order_by("-created_at", "pk")
        )
        return _status_filter(qs, self.request.query_params)


class ApprovalViewSet(StaffReadViewSet):
    required_permission = "finance.read"
    audit_name = "finance.approvals"
    resource_type = "maker_checker"
    list_serializer_class = ApprovalSerializer

    def get_queryset(self):
        qs = MakerChecker.objects.select_related("maker", "checker").order_by("-created_at", "pk")
        return _status_filter(qs, self.request.query_params)


class ReasonOnly(serializers.Serializer):
    reason = serializers.CharField(max_length=500)


class DecisionSerializer(ReasonOnly):
    decision = serializers.ChoiceField(choices=["approve", "reject"])


class StaffApprovalDecisionView(StaffWriteView):
    """POST /staff/finance/approvals/<uuid>/decision {decision, reason}: the second approver.
    The maker is refused (403). Approving runs the money action in the same transaction."""

    required_permission = "finance.manage"

    @extend_schema(tags=["staff"], request=DecisionSerializer, responses={200: OpenApiTypes.OBJECT})
    @sensitive(
        "finance.manage", action="staff.finance.approval.decide", resource_type="maker_checker"
    )
    def post(self, request, uuid):
        data = DecisionSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        approve = data.validated_data["decision"] == "approve"
        try:
            row = staff_actions.decide(
                uuid, checker=request.user, approve=approve, reason=data.validated_data["reason"]
            )
        except staff_actions.MakerCheckerError as exc:
            return Response({"detail": str(exc)}, status=http.HTTP_409_CONFLICT)
        request.staff_action.change(
            resource_type="maker_checker",
            resource_id=row.uuid,
            before={"status": "pending", "action": row.action, "maker": row.maker.email},
            after={"status": row.status, "result": row.result, "resource": row.resource_id},
        )
        return Response(ApprovalSerializer(row).data)


class StaffBatchActionView(StaffWriteView):
    """POST /staff/finance/payout-batches/<uuid>/<act> for act in approve, export, paid, cancel.
    Approve needs a different person than the maker (enforced by apps.billing.batches)."""

    required_permission = "payout.manage"
    act = ""

    @extend_schema(tags=["staff"], request=ReasonOnly, responses={200: OpenApiTypes.OBJECT})
    @sensitive(
        "payout.manage",
        action=lambda view, request: f"staff.finance.payout_batch.{view.act}",
        resource_type="payout_batch",
    )
    def post(self, request, uuid):
        batch = PayoutBatch.objects.filter(uuid=uuid).first()
        if batch is None:
            return Response({"detail": "Not found."}, status=http.HTTP_404_NOT_FOUND)
        before = {"status": batch.status}
        out: dict = {}
        try:
            if self.act == "approve":
                batch = batches.approve_batch(batch, request.user)
            elif self.act == "export":
                out["csv"] = batches.export_batch(batch)
                batch.refresh_from_db()
            elif self.act == "paid":
                batch = batches.mark_batch_paid(batch)
            else:
                batch = batches.cancel_batch(batch)
        except batches.BatchError as exc:
            return Response({"detail": str(exc)}, status=http.HTTP_409_CONFLICT)
        request.staff_action.change(
            resource_type="payout_batch",
            resource_id=batch.uuid,
            before=before,
            after={"status": batch.status, "total": str(batch.total_amount)},
        )
        return Response({"uuid": str(batch.uuid), "status": batch.status, **out})


class StaffBatchBuildView(StaffWriteView):
    """POST /staff/finance/payout-batches {reason}: draft a batch. The caller is the maker."""

    required_permission = "payout.manage"

    @extend_schema(tags=["staff"], request=ReasonOnly, responses={201: OpenApiTypes.OBJECT})
    @sensitive(
        "payout.manage", action="staff.finance.payout_batch.build", resource_type="payout_batch"
    )
    def post(self, request):
        batch, skipped = batches.build_batch(maker=request.user)
        request.staff_action.change(
            resource_type="payout_batch",
            resource_id=batch.uuid,
            after={"status": batch.status, "items": batch.item_count, "skipped": skipped},
        )
        return Response(
            {"uuid": str(batch.uuid), "status": batch.status, "skipped": skipped},
            status=http.HTTP_201_CREATED,
        )
