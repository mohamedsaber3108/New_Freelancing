"""
Idempotent DEMO seed spanning M3–M9 so the real API returns rich, non-empty data for the
frontend. Clearly-labelled demo accounts only. Safe to run repeatedly.

Creates: skills, a freelancer provider (+skills), a published service, a solution, a team,
an expert, a client request, a funded project (+milestones/deliverables/QA/outcome), a
platform contract, a review + reputation snapshot, a subscription + retainer, notifications,
and CRM leads/clients.

Run after seed_dev / seed_taxonomy / seed_catalog (it will create what it needs if missing).
"""

from __future__ import annotations

from datetime import date, timedelta
from decimal import Decimal

from django.core.management.base import BaseCommand
from django.db import transaction


class Command(BaseCommand):
    help = "Seed idempotent demo data across all domains (M3–M9) for real-API frontend use."

    @transaction.atomic
    def handle(self, *args, **options):
        from apps.accounts.models import AccountStatus, Role, User

        # Demo actors.
        freelancer, _ = User.objects.get_or_create(
            email="demo.freelancer@usam.local",
            defaults={
                "first_name": "Dana",
                "last_name": "Freelancer",
                "role": Role.FREELANCER,
                "status": AccountStatus.ACTIVE,
                "email_verified": True,
                "onboarding_complete": True,
            },
        )
        client, _ = User.objects.get_or_create(
            email="demo.client@usam.local",
            defaults={
                "first_name": "Chris",
                "last_name": "Client",
                "role": Role.INDIVIDUAL_CLIENT,
                "status": AccountStatus.ACTIVE,
                "email_verified": True,
                "onboarding_complete": True,
            },
        )
        # Always (re)set demo passwords so the accounts are reliably usable.
        for u in (freelancer, client):
            u.set_password("demo12345")
            u.save(update_fields=["password"])

        provider = self._provider(freelancer)
        self._services(provider)
        self._solution_team_expert(provider)
        request = self._client_request(client)
        project, milestone = self._project(client, provider, request)
        self._contract(client, provider)
        self._trust(provider, project, client)
        self._billing(provider, client)
        self._platform(freelancer)

        self.stdout.write(
            self.style.SUCCESS(
                "Demo seed complete. Accounts: demo.freelancer@usam.local / demo.client@usam.local "
                "(password demo12345)."
            )
        )

    # ── M2/M3 ───────────────────────────────────────────────────────────────
    def _provider(self, user):
        from apps.skills.models import Skill
        from apps.talent.models import ProfileVisibility, Provider, ProviderSkill

        provider, _ = Provider.objects.get_or_create(
            owner_user=user,
            slug="dana-freelancer",
            defaults={
                "provider_type": "freelancer",
                "name": "Dana Freelancer",
                "headline": "Senior full-stack engineer",
                "title": "Full-stack engineer",
                "visibility": ProfileVisibility.MARKETPLACE,
                "rating": 4.9,
                "review_count": 24,
                "completed_projects": 37,
                "success_rate": 96,
                "repeat_hire_rate": 68,
                "availability": "available",
                "hourly_rate_amount": Decimal("95"),
                "currency": "USD",
                "response_time": "2h",
            },
        )
        for key, name in (("react", "React"), ("node", "Node.js"), ("python", "Python")):
            skill, _ = Skill.objects.get_or_create(key=key, defaults={"name": name})
            ProviderSkill.objects.get_or_create(provider=provider, skill=skill)
        return provider

    def _services(self, provider):
        from apps.marketplace.models import Service, ServicePackage, ServiceStatus

        svc, _ = Service.objects.get_or_create(
            slug="landing-page-build",
            defaults={
                "provider": provider,
                "title": "High-converting landing page",
                "status": ServiceStatus.PUBLISHED,
                "summary": "Design + build a fast marketing landing page.",
                "engagement_type": "service",
                "outcome": "Launch-ready page",
                "rating": 4.8,
                "review_count": 12,
            },
        )
        ServicePackage.objects.get_or_create(
            service=svc,
            tier="standard",
            defaults={
                "name": "Standard",
                "price_amount": Decimal("1200"),
                "delivery_days": 7,
                "revisions": 2,
                "deliverables": ["Design", "Build", "Deploy"],
            },
        )

    def _solution_team_expert(self, provider):
        from apps.marketplace.models import Expert, ServiceStatus, Solution, Team, TeamMember

        Solution.objects.get_or_create(
            slug="mvp-launch-demo",
            defaults={
                "owner_provider": provider,
                "title": "MVP Launch Program",
                "problem": "Need a market-ready MVP fast.",
                "outcome": "Launched MVP",
                "status": ServiceStatus.PUBLISHED,
                "duration_weeks": 8,
                "price_from_amount": Decimal("18000"),
                "confidence": 88,
            },
        )
        team, _ = Team.objects.get_or_create(
            slug="delivery-squad-demo",
            defaults={
                "provider": provider,
                "name": "Delivery Squad",
                "focus": "B2B SaaS",
                "rating": 4.9,
                "availability": "available",
                "sprint_amount": Decimal("12000"),
                "is_active": True,
            },
        )
        TeamMember.objects.get_or_create(
            team=team,
            name="Dana Freelancer",
            defaults={"initials": "DF", "role": "Tech lead", "years": 8},
        )
        Expert.objects.get_or_create(
            slug="dana-expert",
            defaults={
                "provider": provider,
                "name": "Dana Freelancer",
                "title": "Architecture advisor",
                "specialty": "Scalable web architecture",
                "rating": 4.9,
                "review_count": 9,
                "is_active": True,
            },
        )

    # ── M6 ───────────────────────────────────────────────────────────────────
    def _client_request(self, client):
        from apps.engagement.models import ClientRequest, RequestStatus

        req, _ = ClientRequest.objects.get_or_create(
            reference="REQ-DEMO-1",
            defaults={
                "owner_user": client,
                "title": "Rebuild our checkout flow",
                "problem": "Our checkout has a high drop-off rate.",
                "status": RequestStatus.MATCHING,
                "budget": "$15k–$25k",
                "timeline": "8 weeks",
                "owner_name": client.get_full_name(),
            },
        )
        return req

    def _project(self, client, provider, request):
        from apps.engagement.models import Deliverable, Milestone, Project, ProjectOutcome, QACheck

        project, created = Project.objects.get_or_create(
            reference="PRJ-DEMO-1",
            defaults={
                "client_user": client,
                "provider": provider,
                "request": request,
                "name": "Checkout rebuild",
                "client_name": client.get_full_name(),
                "provider_name": provider.name,
                "engagement_type": "project",
                "state": "in_progress",
                "health": "at_risk",
                "health_explanation": "Milestone 2 review pending.",
                "progress": 55,
                "summary": "Rebuild the checkout for higher conversion.",
                "currency": "USD",
                "budget_amount": Decimal("20000"),
                "paid_amount": Decimal("10000"),
                "started_at": date.today() - timedelta(days=30),
                "due_at": date.today() + timedelta(days=30),
            },
        )
        m1, _ = Milestone.objects.get_or_create(
            project=project,
            name="Discovery & design",
            defaults={
                "amount": Decimal("10000"),
                "payment": "released",
                "acceptance": "accepted",
                "progress": 100,
                "position": 0,
            },
        )
        m2, _ = Milestone.objects.get_or_create(
            project=project,
            name="Build & launch",
            defaults={
                "amount": Decimal("10000"),
                "payment": "funded",
                "acceptance": "in_review",
                "progress": 40,
                "position": 1,
            },
        )
        Deliverable.objects.get_or_create(
            project=project,
            name="Design system",
            defaults={"milestone": m1, "status": "accepted", "reviewer": client.get_full_name()},
        )
        QACheck.objects.get_or_create(
            project=project,
            label="Accessibility (WCAG AA)",
            defaults={"status": "passed", "detail": "Automated scan"},
        )
        ProjectOutcome.objects.get_or_create(
            project=project,
            defaults={
                "metric": "Checkout conversion",
                "baseline": "2.1%",
                "target": "3.0%",
                "current": "2.6%",
                "confidence": 0.7,
                "acceptance": "measuring",
            },
        )
        return project, m2

    def _contract(self, client, provider):
        from apps.engagement.models import ContractRecord

        ContractRecord.objects.get_or_create(
            reference="CTR-DEMO-1",
            defaults={
                "owner_user": client,
                "title": "Checkout rebuild — fixed scope",
                "counterparty": provider.name,
                "status": "active",
                "contract_type": "Milestone contract",
                "value_amount": Decimal("20000"),
                "currency": "USD",
                "is_signed": True,
                "starts_at": date.today() - timedelta(days=30),
                "scope": ["Discovery", "Design", "Build", "Launch"],
                "milestones": [
                    {
                        "id": "m1",
                        "name": "Discovery & design",
                        "amount": "$10,000",
                        "due": "",
                        "status": "released",
                    },
                    {
                        "id": "m2",
                        "name": "Build & launch",
                        "amount": "$10,000",
                        "due": "",
                        "status": "funded",
                    },
                ],
                "terms": [{"label": "Payment", "value": "Milestone escrow"}],
            },
        )

    # ── M7 ───────────────────────────────────────────────────────────────────
    def _trust(self, provider, project, client):
        from apps.trust.engines import update_reputation
        from apps.trust.models import Review

        Review.objects.get_or_create(
            provider=provider,
            project=project,
            author=client,
            defaults={
                "author_name": client.get_full_name(),
                "project_label": project.name,
                "rating": 5,
                "criteria": {
                    "quality": 5,
                    "communication": 5,
                    "reliability": 5,
                    "timeline": 4,
                    "outcome": 5,
                },
                "outcome": "Conversion improved",
                "body": "Excellent delivery.",
            },
        )
        update_reputation(provider)

    # ── M8 ───────────────────────────────────────────────────────────────────
    def _billing(self, provider, client):
        from apps.billing.models import BillingStatus, Retainer, Subscription

        Subscription.objects.get_or_create(
            user=provider.owner_user,
            plan="pro",
            defaults={
                "interval": "monthly",
                "amount": Decimal("49"),
                "status": BillingStatus.ACTIVE,
                "next_bill_at": date.today() + timedelta(days=15),
            },
        )
        Retainer.objects.get_or_create(
            provider=provider,
            client_name="Meridian Labs",
            defaults={
                "client_user": client,
                "monthly_amount": Decimal("4000"),
                "hours_included": 40,
                "hours_used": 22,
                "overage_rate": Decimal("100"),
                "deliverables": ["Support", "Enhancements"],
                "status": BillingStatus.ACTIVE,
                "next_bill_at": date.today() + timedelta(days=10),
                "renews_at": date.today() + timedelta(days=10),
            },
        )

    def _platform(self, freelancer):
        from apps.platform.models import (
            CalendarEvent,
            ClientRecord,
            DataRoom,
            Document,
            DocumentFolder,
            Lead,
            PlatformNotification,
        )

        PlatformNotification.objects.get_or_create(
            user=freelancer,
            title="New match available",
            defaults={
                "category": "matches",
                "body": "A new opportunity fits your profile.",
                "important": True,
            },
        )

        CalendarEvent.objects.get_or_create(
            user=freelancer,
            title="Kickoff: Checkout rebuild",
            defaults={
                "kind": "meeting",
                "date": date.today() + timedelta(days=2),
                "start": "10:00",
                "end": "10:30",
                "project": "Checkout rebuild",
                "attendees": ["Dana Freelancer", "Chris Client"],
                "location": "Video",
            },
        )
        CalendarEvent.objects.get_or_create(
            user=freelancer,
            title="Milestone 2 due",
            defaults={
                "kind": "deadline",
                "date": date.today() + timedelta(days=14),
                "project": "Checkout rebuild",
            },
        )

        folder, _ = DocumentFolder.objects.get_or_create(user=freelancer, name="Contracts")
        Document.objects.get_or_create(
            user=freelancer,
            name="Checkout rebuild — SOW.pdf",
            defaults={
                "folder": folder,
                "doc_type": "pdf",
                "size": "180 KB",
                "tags": ["contract", "sow"],
                "owner_name": "Dana Freelancer",
                "preview_text": "Statement of work for the checkout rebuild.",
            },
        )

        DataRoom.objects.get_or_create(
            user=freelancer,
            project="Checkout rebuild",
            defaults={
                "status": "active",
                "expires_at": date.today() + timedelta(days=60),
                "download_control": "watermarked",
                "files": [
                    {
                        "id": "f1",
                        "name": "Architecture.pdf",
                        "classification": "confidential",
                        "size": "2.1 MB",
                    }
                ],
                "roles": [{"role": "Client", "access": "view", "members": 2}],
                "access_log": [],
            },
        )
        Lead.objects.get_or_create(
            owner_user=freelancer,
            name="Prospect Co",
            defaults={
                "company": "Prospect Co",
                "source": "Referral",
                "stage": "qualified",
                "value": Decimal("8000"),
                "next_step": "Send proposal",
            },
        )
        ClientRecord.objects.get_or_create(
            owner_user=freelancer,
            name="Meridian Labs",
            defaults={
                "company": "Meridian Labs",
                "projects": 3,
                "lifetime_value": Decimal("42000"),
                "satisfaction": 4.8,
                "risk": "low",
                "payment_status": "current",
            },
        )
