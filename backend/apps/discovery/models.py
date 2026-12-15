"""
Discovery & Matching domain (blueprint Domain 5, spec 07).

- Problem: normalized customer demand (goal/constraints/budget/skills/outcome).
- DiscoverySession + DiscoveryTurn: the AI-assisted conversation that structures demand.
- RoutingDecision: Solution Router output (path + confidence + alternatives).
- MatchRequest + CandidateMatch + MatchFactor: explainable matching (score/confidence/
  risk + per-factor reasons). Persisted so matches are auditable and feed the learning loop.
- MatchFeedback / Recommendation: the closed feedback loop.

Matching optimizes for expected successful outcome, not keyword overlap. Scores are
engine-computed and explainable (never an opaque model number in M4).
"""

from __future__ import annotations

from django.conf import settings
from django.db import models

from apps.core.models import BaseModel


class Intent(models.TextChoices):
    FIND_TALENT = "find_talent", "Find talent"
    FIND_SERVICE = "find_service", "Find service"
    FIND_SOLUTION = "find_solution", "Find solution"
    FIND_TEAM = "find_team", "Find team"
    GET_CONSULTATION = "get_consultation", "Get consultation"
    DIAGNOSE = "diagnose", "Diagnose a problem"
    FIX = "fix", "Fix something"
    BUILD = "build", "Build a project"
    CONTINUE = "continue", "Continue a project"
    MANAGED_OUTCOME = "managed_outcome", "Managed outcome"
    RETAINER = "retainer", "Retainer"
    COMPARE = "compare", "Compare options"
    GET_QUOTE = "get_quote", "Get a quote"
    UNKNOWN = "unknown", "Unknown"


class Priority(models.TextChoices):
    SPEED = "speed", "Speed"
    COST = "cost", "Cost"
    QUALITY = "quality", "Quality"
    RISK = "risk", "Risk"


class Problem(BaseModel):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="problems",
    )
    organization_id = models.CharField(max_length=64, blank=True, default="", db_index=True)
    workspace_id = models.CharField(max_length=64, blank=True, default="")

    raw_input = models.TextField(blank=True, default="")
    goal = models.CharField(max_length=500, blank=True, default="")
    scope = models.TextField(blank=True, default="")
    desired_outcome = models.CharField(max_length=500, blank=True, default="")
    intent = models.CharField(max_length=24, choices=Intent.choices, default=Intent.UNKNOWN)
    industry = models.CharField(max_length=120, blank=True, default="")
    skills = models.JSONField(default=list, blank=True)
    technologies = models.JSONField(default=list, blank=True)
    constraints = models.JSONField(default=list, blank=True)
    dependencies = models.JSONField(default=list, blank=True)
    budget_min = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    budget_max = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    currency = models.CharField(max_length=3, default="USD")
    timeline = models.CharField(max_length=120, blank=True, default="")
    priority = models.CharField(max_length=12, choices=Priority.choices, default=Priority.QUALITY)
    confidence = models.PositiveIntegerField(default=0)  # 0..100
    clarifications = models.JSONField(default=list, blank=True)

    class Meta:
        db_table = "discovery_problem"
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return self.goal or self.raw_input[:60]


class DiscoverySession(BaseModel):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="discovery_sessions",
    )
    problem = models.ForeignKey(Problem, on_delete=models.CASCADE, related_name="sessions")
    status = models.CharField(max_length=24, default="active")
    # Anonymous intake (Spec 11 req 1.3): a session with no user lives until `expires_at`, then
    # the purge removes it. Registering claims it (user set, expiry cleared).
    expires_at = models.DateTimeField(null=True, blank=True, db_index=True)
    claimed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "discovery_session"
        ordering = ["-created_at"]


class DiscoveryTurn(BaseModel):
    session = models.ForeignKey(DiscoverySession, on_delete=models.CASCADE, related_name="turns")
    role = models.CharField(max_length=12)  # user|assistant
    content = models.TextField()
    suggestions = models.JSONField(default=list, blank=True)
    position = models.PositiveIntegerField(default=0)

    class Meta:
        db_table = "discovery_turn"
        ordering = ["position"]


class RoutingDecision(BaseModel):
    problem = models.ForeignKey(Problem, on_delete=models.CASCADE, related_name="routing_decisions")
    recommended_path = models.CharField(max_length=24)  # RoutePathId
    options = models.JSONField(default=list)  # [RoutingOption]
    confidence = models.PositiveIntegerField(default=0)
    reason = models.TextField(blank=True, default="")

    class Meta:
        db_table = "discovery_routing_decision"


class MatchStatus(models.TextChoices):
    DONE = "done", "Done"  # a plain, immediate match (no recruiter step)
    SEARCHING = "searching", "Searching"
    COLLECTING = "collecting", "Collecting confirmations"
    PUBLISHED = "published", "Published"


class MatchRequest(BaseModel):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="match_requests",
    )
    problem = models.ForeignKey(
        Problem, on_delete=models.SET_NULL, null=True, blank=True, related_name="match_requests"
    )
    mode = models.CharField(max_length=16, default="talent")  # search mode / kind
    filters = models.JSONField(default=dict, blank=True)
    ranking_version = models.CharField(max_length=32, default="v1")
    # Recruiter shortlist (Spec 04 req 6). Plain match requests leave these at their defaults.
    brief = models.JSONField(default=dict, blank=True)
    status = models.CharField(
        max_length=12, choices=MatchStatus.choices, default=MatchStatus.DONE, db_index=True
    )
    sla_deadline = models.DateTimeField(null=True, blank=True, db_index=True)
    published_at = models.DateTimeField(null=True, blank=True)
    shortlist = models.JSONField(default=list, blank=True)  # [{providerId, score, reasons, why}]
    outcome_note = models.CharField(max_length=500, blank=True, default="")
    widen_suggestions = models.JSONField(default=list, blank=True)  # [code]

    class Meta:
        db_table = "discovery_match_request"
        ordering = ["-created_at"]


class CandidateMatch(BaseModel):
    match_request = models.ForeignKey(
        MatchRequest, on_delete=models.CASCADE, related_name="candidates"
    )
    kind = models.CharField(max_length=16)  # talent|service|solution|team|expert
    target_uuid = models.CharField(max_length=64, db_index=True)  # provider/service/... uuid
    score = models.FloatField(default=0)  # 0..100
    confidence = models.FloatField(default=0)  # 0..100
    risk_level = models.CharField(max_length=12, default="low")
    risk_note = models.CharField(max_length=255, blank=True, default="")
    reasons = models.JSONField(default=list, blank=True)  # [{type,label}]
    missing_requirements = models.JSONField(default=list, blank=True)
    rank = models.PositiveIntegerField(default=0)
    ranking_version = models.CharField(max_length=32, blank=True, default="")

    class Meta:
        db_table = "discovery_candidate_match"
        ordering = ["rank"]


class InviteStatus(models.TextChoices):
    INVITED = "invited", "Invited"
    INTERESTED = "interested", "Interested"
    DECLINED = "declined", "Declined"
    EXPIRED = "expired", "Expired"


class MatchInvite(BaseModel):
    """An invite-to-confirm sent to one provider for a recruiter shortlist."""

    match_request = models.ForeignKey(
        MatchRequest, on_delete=models.CASCADE, related_name="invites"
    )
    provider = models.ForeignKey(
        "talent.Provider", on_delete=models.CASCADE, related_name="match_invites"
    )
    status = models.CharField(
        max_length=12, choices=InviteStatus.choices, default=InviteStatus.INVITED, db_index=True
    )
    rank = models.PositiveIntegerField(default=0)
    score = models.FloatField(default=0)
    reasons = models.JSONField(default=list, blank=True)
    note = models.CharField(max_length=500, blank=True, default="")
    earliest_start = models.DateField(null=True, blank=True)
    responded_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "discovery_match_invite"
        ordering = ["rank"]
        constraints = [
            models.UniqueConstraint(fields=["match_request", "provider"], name="uq_match_invite")
        ]


class MatchFeedbackKind(models.TextChoices):
    IMPRESSION = "impression", "Impression"
    CLICK = "click", "Click"
    SAVE = "save", "Save"
    SHORTLIST = "shortlist", "Shortlist"
    INVITE = "invite", "Invite"
    HIRE = "hire", "Hire"
    REJECT = "reject", "Reject"
    OUTCOME_SUCCESS = "outcome_success", "Outcome success"


class MatchFeedback(BaseModel):
    match_request = models.ForeignKey(
        MatchRequest, on_delete=models.CASCADE, related_name="feedback", null=True, blank=True
    )
    candidate_uuid = models.CharField(max_length=64, db_index=True)
    kind = models.CharField(max_length=20, choices=MatchFeedbackKind.choices)
    reason = models.CharField(max_length=255, blank=True, default="")

    class Meta:
        db_table = "discovery_match_feedback"


class Recommendation(BaseModel):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="recommendations"
    )
    context = models.CharField(max_length=64, default="home")
    kind = models.CharField(max_length=16, default="talent")
    target_uuid = models.CharField(max_length=64)
    title = models.CharField(max_length=255)
    reason = models.CharField(max_length=255, blank=True, default="")
    score = models.FloatField(default=0)
    shown = models.BooleanField(default=False)
    accepted = models.BooleanField(default=False)

    class Meta:
        db_table = "discovery_recommendation"
        ordering = ["-score"]
