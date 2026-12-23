"""Call rooms (Spec 07 requirement 6). One room belongs to one conversation or one project."""

from __future__ import annotations

from django.conf import settings
from django.db import models

from apps.core.models import BaseModel


class CallRoom(BaseModel):
    STATUS = [("open", "Open"), ("ended", "Ended")]
    RECORDING = [
        ("none", "Not recorded"),
        ("recording", "Recording"),
        ("stopped", "Stopped"),
        ("ready", "Recording ready"),
        ("failed", "Failed"),
    ]
    RECAP = [
        ("none", "No recap"),
        ("needs_transcript", "Waiting for a transcript"),
        ("ready", "Recap ready"),
    ]

    conversation = models.ForeignKey(
        "platform_shared.Conversation",
        null=True,
        blank=True,
        on_delete=models.CASCADE,
        related_name="call_rooms",
    )
    project = models.ForeignKey(
        "engagement.Project",
        null=True,
        blank=True,
        on_delete=models.CASCADE,
        related_name="call_rooms",
    )
    # Two more places a call can belong to: a paid consultation (billed on the measured minutes,
    # spec 11 task 5) and a confirmed interview (spec 11 task 8). Exactly one context is set.
    consultation = models.ForeignKey(
        "buying.ConsultationBooking",
        null=True,
        blank=True,
        on_delete=models.CASCADE,
        related_name="call_rooms",
    )
    interview = models.ForeignKey(
        "engagement.InterviewSchedule",
        null=True,
        blank=True,
        on_delete=models.CASCADE,
        related_name="call_rooms",
    )
    livekit_room = models.CharField(max_length=80, unique=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="+"
    )
    status = models.CharField(max_length=8, choices=STATUS, default="open", db_index=True)
    started_at = models.DateTimeField(null=True, blank=True)  # first person joined
    ended_at = models.DateTimeField(null=True, blank=True)
    # Whole minutes, rounded up and capped (CALL_MAX_MINUTES). Paid consultations bill on this.
    billable_minutes = models.PositiveIntegerField(null=True, blank=True)
    recording_state = models.CharField(max_length=10, choices=RECORDING, default="none")
    egress_id = models.CharField(max_length=120, blank=True, default="")
    recording_key = models.CharField(max_length=255, blank=True, default="")
    recap_status = models.CharField(max_length=16, choices=RECAP, default="none")
    recap = models.JSONField(default=dict, blank=True)

    class Meta:
        db_table = "realtime_call_room"
        ordering = ["-created_at"]
        constraints = [
            models.CheckConstraint(
                condition=(
                    models.Q(
                        conversation__isnull=False,
                        project__isnull=True,
                        consultation__isnull=True,
                        interview__isnull=True,
                    )
                    | models.Q(
                        conversation__isnull=True,
                        project__isnull=False,
                        consultation__isnull=True,
                        interview__isnull=True,
                    )
                    | models.Q(
                        conversation__isnull=True,
                        project__isnull=True,
                        consultation__isnull=False,
                        interview__isnull=True,
                    )
                    | models.Q(
                        conversation__isnull=True,
                        project__isnull=True,
                        consultation__isnull=True,
                        interview__isnull=False,
                    )
                ),
                name="call_room_one_context",
            )
        ]


class CallConsent(BaseModel):
    """A member's answer to "may this call be recorded". Recording needs every member to say yes."""

    room = models.ForeignKey(CallRoom, on_delete=models.CASCADE, related_name="consents")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="+")
    recording = models.BooleanField(default=False)

    class Meta:
        db_table = "realtime_call_consent"
        constraints = [
            models.UniqueConstraint(fields=["room", "user"], name="uq_call_consent_room_user")
        ]
