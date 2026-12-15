"""Who may see and act on contracts, proposals and projects of the Spec 08 flows.

One place, so every view says the same thing: a user who may not see a record gets 404 (nothing
is revealed); a user who sees it but may not act gets 403.
"""

from __future__ import annotations

from django.db.models import Q

from apps.core.authz import has_org_permission, org_ids


def notify_both(user, type: str, entity, en: tuple[str, str], ar: tuple[str, str], **extra):
    """In-app notification with the Arabic text in `data` (title and body: en first, then ar)."""
    from apps.platform.notify import notify

    if user is None:
        return None
    return notify(
        user,
        type,
        str(entity),
        {
            "title": en[0],
            "body": en[1],
            "titleAr": ar[0],
            "bodyAr": ar[1],
            "category": "projects",
            **extra,
        },
    )


def visible_contracts(user):
    from .models import ContractRecord

    if not getattr(user, "is_authenticated", False):
        return ContractRecord.objects.none()
    return ContractRecord.objects.filter(
        Q(owner_user=user) | Q(provider_user=user) | Q(organization_id__in=org_ids(user))
    ).distinct()


def is_client_side(user, contract_or_project) -> bool:
    """The client who owns it, or an organization member allowed to accept."""
    owner_id = getattr(contract_or_project, "owner_user_id", None)
    if owner_id is None:
        owner_id = getattr(contract_or_project, "client_user_id", None)
    if owner_id is not None and owner_id == getattr(user, "id", None):
        return True
    org_id = contract_or_project.organization_id
    return bool(org_id and has_org_permission(user, org_id, "engagement.accept"))


def party_role(user, contract) -> str | None:
    if contract.provider_user_id is not None and contract.provider_user_id == user.id:
        return "provider"
    if is_client_side(user, contract):
        return "client"
    return None


def provider_for(user):
    from apps.talent.models import Provider

    return Provider.objects.filter(owner_user=user).first()
