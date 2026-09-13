"""
Idempotent development seed: a superuser + system org roles.

Creates NO fake financial transactions and NO fake production users beyond a clearly
labelled local admin/demo account. Safe to run repeatedly.
"""

from __future__ import annotations

from django.core.management.base import BaseCommand
from django.db import transaction


class Command(BaseCommand):
    help = "Seed idempotent development data (superuser + full system org roles)."

    @transaction.atomic
    def handle(self, *args, **options):
        from apps.accounts.models import AccountStatus, Role, User
        from apps.organizations.models import Membership, Organization, OrgRole, Workspace

        admin_email = "admin@usam.local"
        admin, created = User.objects.get_or_create(
            email=admin_email,
            defaults={
                "first_name": "USAM",
                "last_name": "Admin",
                "role": Role.PLATFORM_ADMIN,
                "status": AccountStatus.ACTIVE,
                "is_staff": True,
                "is_superuser": True,
                "email_verified": True,
                "onboarding_complete": True,
            },
        )
        if created:
            admin.set_password("admin12345")  # local dev only; change in real environments
            admin.save()
            self.stdout.write(self.style.SUCCESS(f"Created superuser {admin_email} / admin12345"))
        else:
            self.stdout.write(f"Superuser {admin_email} already exists")

        org, _ = Organization.objects.get_or_create(
            name="USAM Demo Org",
            defaults={"org_type": "company", "owner": admin, "country": "EG"},
        )
        ws, _ = Workspace.objects.get_or_create(
            organization=org, slug="default", defaults={"name": "Default Workspace"}
        )
        from apps.core.permissions_catalog import ORG_SYSTEM_ROLES

        for key, (label, perms) in ORG_SYSTEM_ROLES.items():
            OrgRole.objects.update_or_create(
                organization=org,
                key=key,
                defaults={"label": label, "permissions": perms, "is_system": True},
            )
        owner_role = OrgRole.objects.get(organization=org, key="owner")
        Membership.objects.get_or_create(
            user=admin,
            organization=org,
            workspace=ws,
            defaults={"role": owner_role, "status": "active", "is_primary": True},
        )
        self.stdout.write(self.style.SUCCESS("Seed complete."))
