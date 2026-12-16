"""Helpers shared by the Spec 10 (freelancer growth OS) tests."""

from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken

from apps.skills.models import Skill
from apps.talent.models import Provider, ProviderSkill


class Client(APIClient):
    """Unwraps the {success, data} envelope so tests read the payload directly."""

    def request(self, **kwargs):
        resp = super().request(**kwargs)
        raw = resp.json
        resp.json = lambda: (lambda b: b["data"] if isinstance(b, dict) and "data" in b else b)(
            raw()
        )
        return resp


def client_for(user) -> Client:
    c = Client()
    c.credentials(HTTP_AUTHORIZATION=f"Bearer {RefreshToken.for_user(user).access_token}")
    return c


def make_provider(user, slug, skills=(), **kw) -> Provider:
    kw.setdefault("provider_type", "freelancer")
    kw.setdefault("visibility", "marketplace")
    kw.setdefault("name", slug.title())
    p = Provider.objects.create(owner_user=user, slug=slug, **kw)
    for s in skills:
        sk, _ = Skill.objects.get_or_create(key=s.lower(), defaults={"name": s})
        ProviderSkill.objects.create(provider=p, skill=sk)
    return p
