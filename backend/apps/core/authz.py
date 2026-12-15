"""Who may see and act on projects, requests and milestones.

One place for the rules, so views do not each write their own. A user who cannot see a thing
gets 404 (nothing is revealed). A user who can see it but may not act gets 403.
"""

from __future__ import annotations

from django.db.models import Q


def _active_memberships(user):
    from apps.organizations.models import Membership

    return Membership.objects.filter(user=user, status="active").select_related("role")


def org_ids(user) -> list:
    if not getattr(user, "is_authenticated", False):
        return []
    return list(_active_memberships(user).values_list("organization_id", flat=True))


def has_org_permission(user, organization_id, permission: str) -> bool:
    """True when the user is an active member of the organization and their role has it."""
    if not getattr(user, "is_authenticated", False) or organization_id is None:
        return False
    for membership in _active_memberships(user).filter(organization_id=organization_id):
        if permission in (membership.role.permissions or []):
            return True
    return False


def visible_requests(user):
    """Client requests the user owns, or that belong to an organization they are active in."""
    from apps.engagement.models import ClientRequest

    if not getattr(user, "is_authenticated", False):
        return ClientRequest.objects.none()
    return ClientRequest.objects.filter(
        Q(owner_user=user) | Q(organization_id__in=org_ids(user))
    ).distinct()


def visible_projects(user):
    """Projects the user is the client of, belongs to through an organization, or delivers."""
    from apps.engagement.models import Project

    if not getattr(user, "is_authenticated", False):
        return Project.objects.none()
    return Project.objects.filter(
        Q(client_user=user) | Q(organization_id__in=org_ids(user)) | Q(provider__owner_user=user)
    ).distinct()


def can_accept_milestone(user, project) -> bool:
    """Only the client, or an organization member allowed to accept and release money.

    A project with no client and no organization cannot be accepted by anyone here.
    """
    if not getattr(user, "is_authenticated", False):
        return False
    if project.client_user_id is not None and project.client_user_id == user.id:
        return True
    org_id = project.organization_id
    return bool(
        org_id
        and has_org_permission(user, org_id, "milestone.accept")
        and has_org_permission(user, org_id, "payment.release")
    )
