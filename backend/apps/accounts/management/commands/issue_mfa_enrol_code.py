"""Issue a one-time MFA enrolment code for a staff user (run on the server).

This is the bootstrap for the FIRST superuser (no other superuser exists to issue a code):
    python manage.py issue_mfa_enrol_code admin@example.com
The code is printed once, stored hashed, expires (default MFA_ENROL_CODE_TTL_MIN) and works once.
"""

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError

from apps.accounts import mfa
from apps.core import audit

MAX_TTL_MINUTES = 60


class Command(BaseCommand):
    help = "Issue a one-time MFA enrolment code for a staff user."

    def add_arguments(self, parser):
        parser.add_argument("email")
        parser.add_argument("--ttl-minutes", type=int, default=None)

    def handle(self, *args, email, ttl_minutes, **options):
        if ttl_minutes is not None and not 1 <= ttl_minutes <= MAX_TTL_MINUTES:
            raise CommandError(f"--ttl-minutes must be between 1 and {MAX_TTL_MINUTES}.")
        user = get_user_model().objects.filter(email__iexact=email, is_active=True).first()
        if user is None or not mfa.is_staff_user(user):
            raise CommandError("No active staff user with that email.")
        if mfa.has_confirmed_device(user):
            raise CommandError("Already enrolled. Delete the MfaDevice in the admin to reset.")
        code = mfa.issue_enrolment_code(user, ttl_minutes)
        audit.record("auth.mfa.enrol_code_issued", resource_type="user", resource_id=str(user.uuid))
        self.stdout.write(code)
