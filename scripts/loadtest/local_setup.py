#!/usr/bin/env python3
"""
Prepare a LOCAL database for scripts/loadtest/ws_load.py (Spec 07 task 12, local run only).

Run from backend/ with the project venv:

  LOADTEST_DB=/tmp/lt.sqlite3 DJANGO_SETTINGS_MODULE=config.settings.loadtest_local \
      python ../scripts/loadtest/local_setup.py --users 4 --tokens-file /tmp/lt-tokens.txt

It migrates the SQLite file, creates users, puts them all in one conversation and writes one
access token per user (valid two hours under the loadtest settings). It prints the conversation
uuid. Then start daphne with the same two environment variables and run ws_load.py against
http://127.0.0.1:<port> (see the "Local load run" section of docs/realtime.md).
"""

from __future__ import annotations

import argparse
import os
import sys

sys.path.insert(0, os.getcwd())
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.loadtest_local")

import django  # noqa: E402

django.setup()

from django.core.management import call_command  # noqa: E402
from rest_framework_simplejwt.tokens import RefreshToken  # noqa: E402

from apps.accounts.models import AccountStatus, Role, User  # noqa: E402
from apps.platform.models import Conversation  # noqa: E402


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--users", type=int, default=4)
    p.add_argument("--tokens-file", required=True)
    args = p.parse_args()
    if os.environ.get("DJANGO_SETTINGS_MODULE", "").endswith("production"):
        raise SystemExit("refusing to run with production settings")
    call_command("migrate", verbosity=0, interactive=False)
    users = [
        User.objects.create_user(
            email=f"lt{i}@loadtest.invalid",
            password="loadtest-only-pass-1",
            first_name="Load",
            last_name=f"User{i}",
            role=Role.INDIVIDUAL_CLIENT,
            status=AccountStatus.ACTIVE,
            email_verified=True,
        )
        for i in range(args.users)
    ]
    conv = Conversation.objects.create(title="Load test")
    conv.members.set(users)
    with open(args.tokens_file, "w") as fh:
        for u in users:
            fh.write(str(RefreshToken.for_user(u).access_token) + "\n")
    print(conv.uuid)


if __name__ == "__main__":
    main()
