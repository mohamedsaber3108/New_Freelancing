from django.urls import path

from .views import (
    BookConsultationView,
    CancelConsultationView,
    CompleteConsultationView,
    ConsultationRecapTextView,
    ConsultationView,
    CreateSlotView,
    EstimateRequestView,
    ExpertSlotsView,
    InvitedEstimateRequestsView,
    MyConsultationsView,
    PayConsultationView,
    SolutionEstimateRequestsView,
    SquadProposalView,
    SubmitEstimateView,
    TeamContractView,
    TeamInvoiceView,
    TeamRequestsView,
)

urlpatterns = [
    # Solution price band from estimates
    path(
        "buying/solutions/<uuid:solution_uuid>/estimate-requests",
        SolutionEstimateRequestsView.as_view(),
        name="buying-estimate-open",
    ),
    path(
        "buying/estimate-requests/invited",
        InvitedEstimateRequestsView.as_view(),
        name="buying-estimate-invited",
    ),
    path(
        "buying/estimate-requests/<uuid:request_uuid>",
        EstimateRequestView.as_view(),
        name="buying-estimate-detail",
    ),
    path(
        "buying/estimate-requests/<uuid:request_uuid>/estimates",
        SubmitEstimateView.as_view(),
        name="buying-estimate-submit",
    ),
    # Consultations
    path("consultations/mine", MyConsultationsView.as_view(), name="consultation-mine"),
    path("consultations/slots", CreateSlotView.as_view(), name="consultation-slot-create"),
    path("consultations/bookings", BookConsultationView.as_view(), name="consultation-book"),
    path(
        "consultations/experts/<uuid:expert_uuid>/slots",
        ExpertSlotsView.as_view(),
        name="consultation-slots",
    ),
    path("consultations/<str:reference>", ConsultationView.as_view(), name="consultation-recap"),
    path(
        "consultations/<str:reference>/complete",
        CompleteConsultationView.as_view(),
        name="consultation-complete",
    ),
    path(
        "consultations/<str:reference>/recap",
        ConsultationRecapTextView.as_view(),
        name="consultation-recap-text",
    ),
    path(
        "consultations/<str:reference>/pay",
        PayConsultationView.as_view(),
        name="consultation-pay",
    ),
    path(
        "consultations/<str:reference>/cancel",
        CancelConsultationView.as_view(),
        name="consultation-cancel",
    ),
    # Squad builder
    path("buying/squads/propose", SquadProposalView.as_view(), name="squad-propose"),
    path("buying/team-requests", TeamRequestsView.as_view(), name="team-requests"),
    path(
        "buying/team-requests/<uuid:request_uuid>/contract",
        TeamContractView.as_view(),
        name="team-contract",
    ),
    path(
        "buying/team-requests/<uuid:request_uuid>/invoice",
        TeamInvoiceView.as_view(),
        name="team-invoice",
    ),
]
