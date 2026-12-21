"""
Commercial & Delivery domain (blueprint Domains 6+7, spec 06/07).

- ClientRequest: demand intake at the org/client level (discovery → matching → quoted →
  approved → in_delivery → closed), with clarifications, recommended routes, quotes, matches.
- Project: the delivery workspace (state machine + health), with Milestones, Deliverables,
  Tasks (kanban), ChangeRequests, ProjectRisks, an Outcome, QA checks, and collaboration
  (messages/meetings/approvals/files/activity).
- ContractRecord: a versioned, signed, immutable commercial contract.
- Dispute: structured dispute with evidence/messages/timeline/resolution.
- Procurement: enterprise procurement (request/approvals/vendors/quotes/PO/invoice).
- Integration: connected third-party systems (per org).

Money that is displayed (finance projections) is formatted string; amounts on delivery
records are Decimal.
"""

from __future__ import annotations

from decimal import Decimal

from django.conf import settings
from django.db import models
from django.utils import timezone
from django_fsm import FSMField, FSMModelMixin, transition

from apps.core.models import BaseModel

ZERO = Decimal("0.00")


# ── Client request (demand intake) ────────────────────────────────────────────
class RequestStatus(models.TextChoices):
    DRAFT = "draft", "Draft"
    IN_DISCOVERY = "in_discovery", "In discovery"
    MATCHING = "matching", "Matching"
    QUOTED = "quoted", "Quoted"
    APPROVED = "approved", "Approved"
    IN_DELIVERY = "in_delivery", "In delivery"
    CLOSED = "closed", "Closed"


class ClientRequest(BaseModel):
    organization = models.ForeignKey(
        "organizations.Organization",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="client_requests",
    )
    owner_user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="client_requests",
    )
    reference = models.CharField(max_length=64, db_index=True)
    title = models.CharField(max_length=255)
    problem = models.TextField(blank=True, default="")
    status = models.CharField(
        max_length=16, choices=RequestStatus.choices, default=RequestStatus.DRAFT
    )
    budget = models.CharField(max_length=120, blank=True, default="")
    timeline = models.CharField(max_length=120, blank=True, default="")
    owner_name = models.CharField(max_length=200, blank=True, default="")

    approval = models.JSONField(default=dict, blank=True)  # {required,approver,status,note}
    clarifications = models.JSONField(default=list, blank=True)
    recommended_routes = models.JSONField(default=list, blank=True)
    quotes = models.JSONField(default=list, blank=True)
    matches = models.JSONField(default=list, blank=True)
    activity = models.JSONField(default=list, blank=True)

    class Meta:
        db_table = "engagement_client_request"
        ordering = ["-created_at"]


# ── Project (delivery workspace) ──────────────────────────────────────────────
class ProjectState(models.TextChoices):
    KICKOFF = "kickoff", "Kickoff"
    IN_PROGRESS = "in_progress", "In progress"
    QA = "qa", "QA"
    CLIENT_REVIEW = "client_review", "Client review"
    ACCEPTED = "accepted", "Accepted"


class ProjectHealth(models.TextChoices):
    HEALTHY = "healthy", "Healthy"
    AT_RISK = "at_risk", "At risk"
    BLOCKED = "blocked", "Blocked"
    CRITICAL = "critical", "Critical"


class Project(BaseModel):
    organization = models.ForeignKey(
        "organizations.Organization",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="projects",
    )
    client_user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="client_projects",
    )
    provider = models.ForeignKey(
        "talent.Provider", on_delete=models.SET_NULL, null=True, blank=True, related_name="projects"
    )
    order = models.ForeignKey(
        "finance.Order", on_delete=models.SET_NULL, null=True, blank=True, related_name="projects"
    )
    contract = models.ForeignKey(
        "ContractRecord", on_delete=models.SET_NULL, null=True, blank=True, related_name="projects"
    )
    request = models.ForeignKey(
        ClientRequest, on_delete=models.SET_NULL, null=True, blank=True, related_name="projects"
    )

    reference = models.CharField(max_length=64, db_index=True)
    name = models.CharField(max_length=255)
    client_name = models.CharField(max_length=200, blank=True, default="")
    provider_name = models.CharField(max_length=200, blank=True, default="")
    engagement_type = models.CharField(max_length=64, default="project")
    state = models.CharField(
        max_length=16, choices=ProjectState.choices, default=ProjectState.KICKOFF
    )
    health = models.CharField(
        max_length=12, choices=ProjectHealth.choices, default=ProjectHealth.HEALTHY
    )
    health_explanation = models.CharField(max_length=500, blank=True, default="")
    progress = models.PositiveIntegerField(default=0)
    summary = models.TextField(blank=True, default="")
    currency = models.CharField(max_length=3, default="USD")
    budget_amount = models.DecimalField(max_digits=14, decimal_places=2, default=ZERO)
    paid_amount = models.DecimalField(max_digits=14, decimal_places=2, default=ZERO)
    started_at = models.DateField(null=True, blank=True)
    due_at = models.DateField(null=True, blank=True)

    # Collaboration + AI-PM snapshots (denormalized JSON for the workspace view).
    files = models.JSONField(default=list, blank=True)
    messages = models.JSONField(default=list, blank=True)
    meetings = models.JSONField(default=list, blank=True)
    approvals = models.JSONField(default=list, blank=True)
    dependencies = models.JSONField(default=list, blank=True)
    activity = models.JSONField(default=list, blank=True)
    metrics = models.JSONField(default=list, blank=True)
    ai_pm = models.JSONField(default=dict, blank=True)

    class Meta:
        db_table = "engagement_project"
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"{self.reference} {self.name}"


class MilestonePayment(models.TextChoices):
    UNFUNDED = "unfunded", "Unfunded"
    FUNDED = "funded", "Funded"
    RELEASED = "released", "Released"
    REFUNDED = "refunded", "Refunded"


class MilestoneAcceptance(models.TextChoices):
    PENDING = "pending", "Pending"
    IN_REVIEW = "in_review", "In review"
    ACCEPTED = "accepted", "Accepted"


class MilestoneState(models.TextChoices):
    DRAFT = "draft", "Draft"
    FUNDED = "funded", "Funded"
    IN_PROGRESS = "in_progress", "In progress"
    SUBMITTED = "submitted", "Submitted"
    REVISION_REQUESTED = "revision_requested", "Revision requested"
    ACCEPTED = "accepted", "Accepted"
    RELEASED = "released", "Released"
    DISPUTED = "disputed", "Disputed"
    REFUNDED = "refunded", "Refunded"
    SPLIT = "split", "Split"


_S = MilestoneState
# States from which a dispute may be opened (anything still in play, before money has settled).
_DISPUTABLE = [_S.FUNDED, _S.IN_PROGRESS, _S.SUBMITTED, _S.REVISION_REQUESTED, _S.ACCEPTED]


def milestone_state_from_legacy(payment: str, acceptance: str, progress: int = 0) -> str:
    """Map the old `payment` + `acceptance` pair onto the single FSM state."""
    if payment == MilestonePayment.RELEASED:
        return _S.RELEASED
    if payment == MilestonePayment.REFUNDED:
        return _S.REFUNDED
    if acceptance == MilestoneAcceptance.ACCEPTED:
        return _S.ACCEPTED
    if acceptance == MilestoneAcceptance.IN_REVIEW:
        return _S.SUBMITTED
    if payment == MilestonePayment.FUNDED:
        return _S.IN_PROGRESS if progress > 0 else _S.FUNDED
    return _S.DRAFT


class Milestone(FSMModelMixin, BaseModel):
    """
    `state` is the state machine (django-fsm-2, protected: change it only through the
    transition methods). `payment` and `acceptance` are the legacy fields: other code still
    reads them, so every transition keeps them in step. Do not remove them yet.
    """

    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name="milestones")
    name = models.CharField(max_length=255)
    due = models.DateField(null=True, blank=True)
    progress = models.PositiveIntegerField(default=0)
    amount = models.DecimalField(max_digits=14, decimal_places=2, default=ZERO)
    currency = models.CharField(max_length=3, default="USD")
    payment = models.CharField(
        max_length=12, choices=MilestonePayment.choices, default=MilestonePayment.UNFUNDED
    )
    acceptance = models.CharField(
        max_length=12, choices=MilestoneAcceptance.choices, default=MilestoneAcceptance.PENDING
    )
    state = FSMField(
        max_length=20,
        choices=MilestoneState.choices,
        default=_S.DRAFT,
        protected=True,
        db_index=True,
    )
    deliverable_labels = models.JSONField(default=list, blank=True)
    position = models.PositiveIntegerField(default=0)
    # Escrow timing (spec 06). `auto_release_at` is set when the provider submits and cleared when
    # the client asks for changes. The auto-release engine accepts the milestone after it.
    submitted_at = models.DateTimeField(null=True, blank=True)
    auto_release_at = models.DateTimeField(null=True, blank=True, db_index=True)
    reminders_sent = models.JSONField(default=list, blank=True)  # days before release: [3, 1]
    released_at = models.DateTimeField(null=True, blank=True)
    platform_fee = models.DecimalField(max_digits=14, decimal_places=2, default=ZERO)
    warranty_held = models.DecimalField(max_digits=14, decimal_places=2, default=ZERO)
    warranty_until = models.DateTimeField(null=True, blank=True, db_index=True)
    # Spec 08: revisions the client may ask for before it counts as a change request.
    revisions_included = models.PositiveIntegerField(default=2)
    revisions_used = models.PositiveIntegerField(default=0)

    class Meta:
        db_table = "engagement_milestone"
        ordering = ["position"]

    def save(self, *args, **kwargs):
        # A row created with legacy values (builders, fixtures) starts in the matching state.
        if self._state.adding and self.state == _S.DRAFT:
            self.__dict__["state"] = milestone_state_from_legacy(
                self.payment, self.acceptance, self.progress
            )
        super().save(*args, **kwargs)

    @transition(field=state, source=_S.DRAFT, target=_S.FUNDED)
    def fund(self):
        self.payment = MilestonePayment.FUNDED

    @transition(field=state, source=_S.FUNDED, target=_S.IN_PROGRESS)
    def start(self):
        pass

    @transition(field=state, source=_S.IN_PROGRESS, target=_S.SUBMITTED)
    def submit(self):
        self.acceptance = MilestoneAcceptance.IN_REVIEW

    @transition(field=state, source=_S.SUBMITTED, target=_S.ACCEPTED)
    def accept(self):
        self.acceptance = MilestoneAcceptance.ACCEPTED
        self.progress = 100

    @transition(field=state, source=_S.SUBMITTED, target=_S.REVISION_REQUESTED)
    def request_revision(self):
        self.acceptance = MilestoneAcceptance.PENDING

    @transition(field=state, source=_S.REVISION_REQUESTED, target=_S.IN_PROGRESS)
    def resume(self):
        pass

    @transition(field=state, source=_S.ACCEPTED, target=_S.RELEASED)
    def release(self):
        self.payment = MilestonePayment.RELEASED

    @transition(field=state, source=_DISPUTABLE, target=_S.DISPUTED)
    def dispute(self):
        pass

    @transition(field=state, source=_S.DISPUTED, target=_S.RELEASED)
    def resolve_release(self):
        self.payment = MilestonePayment.RELEASED

    @transition(field=state, source=_S.DISPUTED, target=_S.REFUNDED)
    def resolve_refund(self):
        self.payment = MilestonePayment.REFUNDED

    @transition(field=state, source=_S.DISPUTED, target=_S.SPLIT)
    def resolve_split(self):
        self.payment = MilestonePayment.RELEASED

    @transition(field=state, source=_S.FUNDED, target=_S.REFUNDED)
    def cancel_refund(self):
        """Client cancels a funded milestone before work starts: full refund."""
        self.payment = MilestonePayment.REFUNDED

    @transition(
        field=state,
        source=[_S.FUNDED, _S.IN_PROGRESS, _S.SUBMITTED, _S.REVISION_REQUESTED],
        target=_S.SPLIT,
    )
    def agree_split(self):
        """Both parties agree a partial refund; the rest goes to the provider."""
        self.payment = MilestonePayment.RELEASED


class DeliverableStatus(models.TextChoices):
    SUBMITTED = "submitted", "Submitted"
    IN_REVIEW = "in_review", "In review"
    REVISION_REQUESTED = "revision_requested", "Revision requested"
    ACCEPTED = "accepted", "Accepted"
    REJECTED = "rejected", "Rejected"


class Deliverable(BaseModel):
    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name="deliverables")
    milestone = models.ForeignKey(
        Milestone, on_delete=models.SET_NULL, null=True, blank=True, related_name="deliverables"
    )
    name = models.CharField(max_length=255)
    submitted_at = models.DateTimeField(null=True, blank=True)
    status = models.CharField(
        max_length=20, choices=DeliverableStatus.choices, default=DeliverableStatus.SUBMITTED
    )
    reviewer = models.CharField(max_length=200, blank=True, default="")
    note = models.CharField(max_length=500, blank=True, default="")

    class Meta:
        db_table = "engagement_deliverable"
        ordering = ["-created_at"]


class TaskColumn(BaseModel):
    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name="task_columns")
    name = models.CharField(max_length=120)
    position = models.PositiveIntegerField(default=0)

    class Meta:
        db_table = "engagement_task_column"
        ordering = ["position"]


class Task(BaseModel):
    column = models.ForeignKey(TaskColumn, on_delete=models.CASCADE, related_name="cards")
    title = models.CharField(max_length=255)
    assignee = models.CharField(max_length=200, blank=True, default="")
    priority = models.CharField(max_length=12, default="medium")  # low|medium|high|urgent
    due = models.DateField(null=True, blank=True)
    depends_on = models.CharField(max_length=64, blank=True, default="")
    position = models.PositiveIntegerField(default=0)
    milestone = models.ForeignKey(
        Milestone, on_delete=models.SET_NULL, null=True, blank=True, related_name="tasks"
    )

    class Meta:
        db_table = "engagement_task"
        ordering = ["position"]


class ChangeRequest(BaseModel):
    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name="change_requests")
    title = models.CharField(max_length=255)
    original_scope = models.CharField(max_length=500, blank=True, default="")
    requested_change = models.CharField(max_length=500, blank=True, default="")
    timeline_impact = models.CharField(max_length=120, blank=True, default="")
    budget_impact = models.CharField(max_length=120, blank=True, default="")
    dependencies = models.JSONField(default=list, blank=True)
    status = models.CharField(max_length=12, default="pending")  # pending|approved|rejected
    raised_by = models.CharField(max_length=200, blank=True, default="")

    class Meta:
        db_table = "engagement_change_request"
        ordering = ["-created_at"]


class ProjectRisk(BaseModel):
    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name="risks")
    title = models.CharField(max_length=255)
    severity = models.CharField(max_length=8, default="low")  # low|medium|high
    probability = models.FloatField(default=0)
    impact = models.CharField(max_length=255, blank=True, default="")
    owner = models.CharField(max_length=200, blank=True, default="")
    mitigation = models.CharField(max_length=500, blank=True, default="")
    ai_recommendation = models.CharField(max_length=500, blank=True, default="")
    # Spec 08: "monitor" for flags raised by the risk monitor, "manual" for the rest.
    source = models.CharField(max_length=16, default="manual")
    # e.g. "milestone_due_soon:<milestone uuid>" (55 characters)
    code = models.CharField(max_length=80, blank=True, default="", db_index=True)
    resolved_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "engagement_project_risk"


class QACheck(BaseModel):
    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name="qa_checks")
    label = models.CharField(max_length=255)  # serialized as "check" (frontend key)
    status = models.CharField(max_length=8, default="pending")  # passed|failed|pending
    detail = models.CharField(max_length=500, blank=True, default="")

    class Meta:
        db_table = "engagement_qa_check"


class ProjectOutcome(BaseModel):
    project = models.OneToOneField(Project, on_delete=models.CASCADE, related_name="outcome")
    metric = models.CharField(max_length=255, blank=True, default="")
    baseline = models.CharField(max_length=120, blank=True, default="")
    target = models.CharField(max_length=120, blank=True, default="")
    current = models.CharField(max_length=120, blank=True, default="")
    measurement = models.CharField(max_length=255, blank=True, default="")
    evidence = models.JSONField(default=list, blank=True)
    dependencies = models.JSONField(default=list, blank=True)
    confidence = models.FloatField(default=0)
    acceptance = models.CharField(max_length=20, default="not_started")

    class Meta:
        db_table = "engagement_project_outcome"


# ── Contract (versioned, signed, immutable) ───────────────────────────────────
class ContractStatus(models.TextChoices):
    """Values of `ContractRecord.status`. The longest must fit `max_length` (a test checks it)."""

    DRAFT = "draft", "Draft"
    PENDING_SIGNATURES = "pending_signatures", "Waiting for signatures"
    ACTIVE = "active", "Active"
    SUPERSEDED = "superseded", "Superseded by a newer version"
    TERMINATED = "terminated", "Ended"


class ContractRecord(BaseModel):
    organization = models.ForeignKey(
        "organizations.Organization",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="contract_records",
    )
    owner_user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="contract_records",
    )
    finance_contract = models.ForeignKey(
        "finance.Contract",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="delivery_contracts",
    )
    reference = models.CharField(max_length=64, db_index=True)
    title = models.CharField(max_length=255)
    counterparty = models.CharField(max_length=200, blank=True, default="")
    status = models.CharField(max_length=32, default=ContractStatus.DRAFT)  # ContractStatus
    contract_type = models.CharField(max_length=64, default="Fixed price")
    value_amount = models.DecimalField(max_digits=14, decimal_places=2, default=ZERO)
    currency = models.CharField(max_length=3, default="USD")
    starts_at = models.DateField(null=True, blank=True)
    ends_at = models.DateField(null=True, blank=True)

    version = models.PositiveIntegerField(default=1)
    scope = models.JSONField(default=list, blank=True)
    milestones = models.JSONField(default=list, blank=True)
    terms = models.JSONField(default=list, blank=True)
    signatures = models.JSONField(default=list, blank=True)
    documents = models.JSONField(default=list, blank=True)
    is_signed = models.BooleanField(default=False)
    # Spec 08. `finance_contract` stays the commercial summary; this row is the legal document.
    proposal = models.ForeignKey(
        "Proposal", on_delete=models.SET_NULL, null=True, blank=True, related_name="contracts"
    )
    template = models.ForeignKey(
        "ContractTemplate", on_delete=models.SET_NULL, null=True, blank=True, related_name="+"
    )
    parent = models.ForeignKey(
        "self", on_delete=models.SET_NULL, null=True, blank=True, related_name="next_versions"
    )
    change_request = models.ForeignKey(
        "ChangeRequest", on_delete=models.SET_NULL, null=True, blank=True, related_name="+"
    )
    provider_user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="provider_contract_records",
    )
    billing_mode = models.CharField(max_length=8, default="fixed")  # fixed|hourly
    hourly_rate = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    weekly_cap_minutes = models.PositiveIntegerField(null=True, blank=True)
    ip_transfer = models.CharField(max_length=16, default="on_payment")  # on_payment|on_accept|none
    revisions_included = models.PositiveIntegerField(default=2)
    # The clauses as they were filled in, [{code, title_en, title_ar, body_en, body_ar,
    # legal_review_required}]. Signatures bind to the hash of this and the commercial terms.
    content = models.JSONField(default=list, blank=True)
    content_sha256 = models.CharField(max_length=64, blank=True, default="")
    legal_review_required = models.BooleanField(default=True)
    # The service was sold with a replacement guarantee (Spec 08 req 8.3): if the client ends the
    # contract, the replacement shortlist gets the shorter REPLACEMENT_GUARANTEE_SLA_HOURS.
    replacement_guarantee = models.BooleanField(default=False)
    ended_at = models.DateTimeField(null=True, blank=True)
    end_reason = models.CharField(max_length=500, blank=True, default="")

    class Meta:
        db_table = "engagement_contract_record"
        ordering = ["-created_at"]


# ── Dispute ────────────────────────────────────────────────────────────────────
class Dispute(FSMModelMixin, BaseModel):
    """Status moves through the transition methods below (open -> evidence -> mediation ->
    escalated -> resolved). The field is `protected`: assigning it directly raises."""

    project = models.ForeignKey(
        Project, on_delete=models.SET_NULL, null=True, blank=True, related_name="disputes"
    )
    opened_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="disputes",
    )
    project_label = models.CharField(max_length=255, blank=True, default="")
    reason = models.TextField(blank=True, default="")
    status = FSMField(  # open|evidence|mediation|escalated|resolved
        max_length=12, default="open", protected=True
    )
    amount = models.CharField(max_length=120, blank=True, default="")
    evidence = models.JSONField(default=list, blank=True)
    deliverables = models.JSONField(default=list, blank=True)
    messages = models.JSONField(default=list, blank=True)
    timeline = models.JSONField(default=list, blank=True)
    resolution = models.CharField(max_length=500, blank=True, default="")
    # Spec 09. The disputed milestone (its funds are frozen while the dispute is open), a reason
    # code the opener picks, the deadline of the current stage and the reminders already sent.
    # Stage names: open/evidence = negotiation (7 days), mediation, escalated = decision waiting
    # for a second staff approval, resolved = closed.
    milestone = models.ForeignKey(
        Milestone, on_delete=models.SET_NULL, null=True, blank=True, related_name="disputes"
    )
    reason_code = models.CharField(max_length=32, blank=True, default="")
    stage_due_at = models.DateTimeField(null=True, blank=True, db_index=True)
    reminders_sent = models.JSONField(default=list, blank=True)  # ["negotiation:1d", ...]

    class Meta:
        db_table = "engagement_dispute"
        ordering = ["-created_at"]

    @transition(field=status, source="open", target="evidence")
    def collect_evidence(self):
        pass

    @transition(field=status, source=["open", "evidence"], target="mediation")
    def start_mediation(self):
        pass

    @transition(field=status, source=["evidence", "mediation"], target="escalated")
    def escalate(self):
        pass

    @transition(field=status, source="escalated", target="mediation")
    def reopen_mediation(self):
        """The second approver refused the proposed decision: back to the mediator."""

    @transition(
        field=status, source=["open", "evidence", "mediation", "escalated"], target="resolved"
    )
    def resolve(self):
        pass


# ── Procurement (enterprise) ──────────────────────────────────────────────────
class Procurement(BaseModel):
    organization = models.ForeignKey(
        "organizations.Organization",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="procurements",
    )
    request = models.JSONField(default=dict, blank=True)
    approvals = models.JSONField(default=list, blank=True)
    vendors = models.JSONField(default=list, blank=True)
    quotes = models.JSONField(default=list, blank=True)
    recommendation = models.CharField(max_length=500, blank=True, default="")
    po = models.JSONField(default=dict, blank=True)
    invoice = models.JSONField(default=dict, blank=True)

    class Meta:
        db_table = "engagement_procurement"
        ordering = ["-created_at"]


# ── Proposal (freelancer -> client request) ───────────────────────────────────
class ProposalStatus(models.TextChoices):
    DRAFT = "draft", "Draft"
    SENT = "sent", "Sent"
    WITHDRAWN = "withdrawn", "Withdrawn"
    SHORTLISTED = "shortlisted", "Shortlisted"
    ACCEPTED = "accepted", "Accepted"
    REJECTED = "rejected", "Declined"
    NOT_SELECTED = "not_selected", "Not selected"
    EXPIRED = "expired", "Expired"


# A proposal in one of these states is still open to a decision by the client.
PROPOSAL_LIVE = (ProposalStatus.SENT, ProposalStatus.SHORTLISTED)


class Proposal(FSMModelMixin, BaseModel):
    """A freelancer's offer on a client request. No money moves here (payments are stubbed).

    Price and currency are typed by the freelancer; both are required before sending and are
    never guessed. Accept/reject by the client is a later slice (statuses exist for it).
    """

    freelancer = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="proposals"
    )
    request = models.ForeignKey(ClientRequest, on_delete=models.CASCADE, related_name="proposals")
    cover_letter = models.TextField(blank=True, default="")
    price = models.DecimalField(max_digits=14, decimal_places=2, null=True, blank=True)
    currency = models.CharField(max_length=3, blank=True, default="")
    timeline = models.CharField(max_length=120, blank=True, default="")
    # Moves through the transition methods below (protected: no direct assignment).
    status = FSMField(
        max_length=12,
        choices=ProposalStatus.choices,
        default=ProposalStatus.DRAFT,
        protected=True,
    )
    sent_at = models.DateTimeField(null=True, blank=True)
    withdrawn_at = models.DateTimeField(null=True, blank=True)
    # Spec 08: the client's decision and the date after which an unanswered proposal expires.
    decision_reason = models.CharField(max_length=500, blank=True, default="")
    decided_at = models.DateTimeField(null=True, blank=True)
    expires_at = models.DateTimeField(null=True, blank=True, db_index=True)

    class Meta:
        db_table = "engagement_proposal"
        ordering = ["-created_at"]
        constraints = [
            # One live proposal per freelancer per request; a withdrawn one can be redone.
            models.UniqueConstraint(
                fields=["freelancer", "request"],
                condition=models.Q(status__in=["draft", "sent", "shortlisted"]),
                name="uniq_live_proposal_per_request",
            )
        ]

    @transition(field=status, source=ProposalStatus.DRAFT, target=ProposalStatus.SENT)
    def send(self):
        self.sent_at = timezone.now()

    @transition(
        field=status,
        source=[ProposalStatus.DRAFT, *PROPOSAL_LIVE],
        target=ProposalStatus.WITHDRAWN,
    )
    def withdraw(self):
        self.withdrawn_at = timezone.now()

    @transition(field=status, source=ProposalStatus.SENT, target=ProposalStatus.SHORTLISTED)
    def shortlist(self):
        pass

    @transition(field=status, source=list(PROPOSAL_LIVE), target=ProposalStatus.ACCEPTED)
    def accept(self):
        self.decided_at = timezone.now()

    @transition(field=status, source=list(PROPOSAL_LIVE), target=ProposalStatus.REJECTED)
    def reject(self):
        self.decided_at = timezone.now()

    @transition(field=status, source=list(PROPOSAL_LIVE), target=ProposalStatus.NOT_SELECTED)
    def not_select(self):
        self.decided_at = timezone.now()

    @transition(field=status, source=list(PROPOSAL_LIVE), target=ProposalStatus.EXPIRED)
    def expire(self):
        self.decided_at = timezone.now()


# ── Integration (connected systems) ────────────────────────────────────────────
class Integration(BaseModel):
    organization = models.ForeignKey(
        "organizations.Organization",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="integrations",
    )
    external_id = models.CharField(max_length=64, db_index=True)
    name = models.CharField(max_length=160)
    category = models.CharField(max_length=32, default="CRM")
    description = models.CharField(max_length=500, blank=True, default="")
    status = models.CharField(max_length=12, default="available")  # connected|available|attention
    owner = models.CharField(max_length=200, blank=True, default="")
    connected_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "engagement_integration"
        ordering = ["name"]


# ── Spec 08: clause library, signatures, deliveries, timesheets, handover ─────────
class ContractTemplate(BaseModel):
    """A versioned set of clauses. Only `approved` templates are free of the legal-review flag."""

    code = models.CharField(max_length=40)
    version = models.PositiveIntegerField(default=1)
    locale = models.CharField(max_length=8, default="en-ar")
    status = models.CharField(max_length=12, default="draft")  # draft|approved|retired
    note = models.CharField(max_length=500, blank=True, default="")

    class Meta:
        db_table = "engagement_contract_template"
        constraints = [
            models.UniqueConstraint(fields=["code", "version"], name="uniq_contract_template_ver")
        ]
        ordering = ["code", "-version"]


class Clause(BaseModel):
    template = models.ForeignKey(ContractTemplate, on_delete=models.CASCADE, related_name="clauses")
    code = models.CharField(max_length=40)
    version = models.PositiveIntegerField(default=1)
    title_en = models.CharField(max_length=200)
    title_ar = models.CharField(max_length=200)
    body_en = models.TextField(blank=True, default="")
    body_ar = models.TextField(blank=True, default="")
    variables = models.JSONField(default=list, blank=True)  # names usable as {name} in the body
    required = models.BooleanField(default=False)
    position = models.PositiveIntegerField(default=0)
    # Placeholder text is never final: counsel sets this to "approved" after review.
    legal_status = models.CharField(max_length=24, default="LEGAL_REVIEW_REQUIRED")

    class Meta:
        db_table = "engagement_clause"
        constraints = [
            models.UniqueConstraint(
                fields=["template", "code", "version"], name="uniq_clause_per_template"
            )
        ]
        ordering = ["position", "code"]


class Signature(BaseModel):
    contract = models.ForeignKey(
        ContractRecord, on_delete=models.CASCADE, related_name="signature_rows"
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="contract_signatures"
    )
    role = models.CharField(max_length=8)  # client|provider
    signed_at = models.DateTimeField(default=timezone.now)
    ip = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.CharField(max_length=300, blank=True, default="")
    step_up_ref = models.CharField(max_length=64, blank=True, default="")  # sha256 of the proof
    # SHA-256 of the English agreement PDF as it was when this person signed (no signature block).
    # Empty when the host could not render a PDF at that moment.
    document_sha256 = models.CharField(max_length=64, blank=True, default="")
    content_sha256 = models.CharField(max_length=64)

    class Meta:
        db_table = "engagement_signature"
        constraints = [
            models.UniqueConstraint(fields=["contract", "user"], name="uniq_signature_per_user")
        ]


class MilestoneSubmission(BaseModel):
    """One hand-in of a milestone: files, links, notes, the checklist and the QA result."""

    milestone = models.ForeignKey(Milestone, on_delete=models.CASCADE, related_name="submissions")
    number = models.PositiveIntegerField(default=1)
    submitted_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL, related_name="+"
    )
    files = models.JSONField(default=list, blank=True)  # [{id, name}]
    links = models.JSONField(default=list, blank=True)
    notes = models.TextField(blank=True, default="")
    checklist = models.JSONField(default=list, blank=True)  # [{text, done}]
    qa = models.JSONField(default=dict, blank=True)  # {status, score, checks:[...]}
    review_comments = models.TextField(blank=True, default="")  # the client's request for changes

    class Meta:
        db_table = "engagement_milestone_submission"
        ordering = ["-number"]
        constraints = [
            models.UniqueConstraint(fields=["milestone", "number"], name="uniq_submission_number")
        ]


class Timesheet(BaseModel):
    contract = models.ForeignKey(
        ContractRecord, on_delete=models.CASCADE, related_name="timesheets"
    )
    week_start = models.DateField()  # a Monday
    status = models.CharField(max_length=12, default="open")  # open|submitted|approved|disputed
    submitted_at = models.DateTimeField(null=True, blank=True)
    auto_approve_at = models.DateTimeField(null=True, blank=True, db_index=True)
    approved_at = models.DateTimeField(null=True, blank=True)
    approved_by_system = models.BooleanField(default=False)
    total_minutes = models.PositiveIntegerField(default=0)
    amount = models.DecimalField(max_digits=14, decimal_places=2, default=ZERO)
    billing_status = models.CharField(max_length=16, default="none")  # none|pending|billed

    class Meta:
        db_table = "engagement_timesheet"
        ordering = ["-week_start"]
        constraints = [
            models.UniqueConstraint(fields=["contract", "week_start"], name="uniq_timesheet_week")
        ]


class TimeEntry(BaseModel):
    contract = models.ForeignKey(
        ContractRecord, on_delete=models.CASCADE, related_name="time_entries"
    )
    timesheet = models.ForeignKey(
        Timesheet, null=True, blank=True, on_delete=models.SET_NULL, related_name="entries"
    )
    provider_user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="time_entries"
    )
    date = models.DateField()
    minutes = models.PositiveIntegerField()
    description = models.CharField(max_length=500)

    class Meta:
        db_table = "engagement_time_entry"
        ordering = ["date", "created_at"]


class HandoverPack(BaseModel):
    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name="handover_packs")
    from_provider = models.ForeignKey(
        "talent.Provider", null=True, on_delete=models.SET_NULL, related_name="+"
    )
    to_provider = models.ForeignKey(
        "talent.Provider", null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )
    content = models.JSONField(default=dict, blank=True)
    match_request = models.ForeignKey(
        "discovery.MatchRequest", null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )
    approved_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "engagement_handover_pack"
        ordering = ["-created_at"]


class ProjectMeetingRecap(BaseModel):
    """A recap of a meeting about a project, built from text a member pasted or uploaded (Spec 05
    meeting.recap, no video needed). The text itself is not kept, only the recap. The handover
    pack carries these recaps to the next provider."""

    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name="meeting_recaps")
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL, related_name="+"
    )
    kind = models.CharField(max_length=12, default="notes")  # notes | transcript
    recap = models.JSONField(default=dict, blank=True)

    class Meta:
        db_table = "engagement_project_meeting_recap"
        ordering = ["created_at"]


class InterviewStatus(models.TextChoices):
    PROPOSED = "proposed", "Waiting for the provider"
    CONFIRMED = "confirmed", "Confirmed"
    DECLINED = "declined", "Declined"
    CANCELLED = "cancelled", "Cancelled"


class InterviewSchedule(BaseModel):
    """An interview the client proposes to a provider (Spec 11 task 8, Req 3.2).

    No video is built. The client offers up to three time slots; the provider picks one. Both
    people get a calendar entry, and either side can add a meeting link (any https address).
    """

    client = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="interviews_proposed"
    )
    provider = models.ForeignKey(
        "talent.Provider", on_delete=models.CASCADE, related_name="interviews"
    )
    slots = models.JSONField(default=list)  # [{start, end}] ISO, UTC
    chosen_start = models.DateTimeField(null=True, blank=True, db_index=True)
    chosen_end = models.DateTimeField(null=True, blank=True)
    meeting_link = models.URLField(max_length=300, blank=True, default="")
    note = models.CharField(max_length=500, blank=True, default="")
    status = models.CharField(
        max_length=10, choices=InterviewStatus.choices, default=InterviewStatus.PROPOSED
    )

    class Meta:
        db_table = "engagement_interview_schedule"
        ordering = ["-created_at"]
