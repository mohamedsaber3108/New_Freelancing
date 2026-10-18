"""factory_boy factories for tests."""

import factory
from django.contrib.auth import get_user_model

from apps.accounts.models import AccountStatus, Role
from apps.organizations.models import Membership, Organization, OrgRole, Workspace

User = get_user_model()


class UserFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = User
        skip_postgeneration_save = True

    email = factory.Sequence(lambda n: f"user{n}@usam.test")
    first_name = "Test"
    last_name = factory.Sequence(lambda n: f"User{n}")
    role = Role.INDIVIDUAL_CLIENT
    status = AccountStatus.ACTIVE
    email_verified = True

    @factory.post_generation
    def password(self, create, extracted, **kwargs):
        self.set_password(extracted or "testpass12345")
        if create:
            self.save()


class OrganizationFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = Organization

    name = factory.Sequence(lambda n: f"Org {n}")
    org_type = "company"
    owner = factory.SubFactory(UserFactory)


class WorkspaceFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = Workspace

    organization = factory.SubFactory(OrganizationFactory)
    name = "Default"
    slug = factory.Sequence(lambda n: f"ws-{n}")


class OrgRoleFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = OrgRole

    organization = factory.SubFactory(OrganizationFactory)
    key = "owner"
    label = "Owner"
    permissions = ["org.manage", "project.view"]
    is_system = True


class MembershipFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = Membership

    user = factory.SubFactory(UserFactory)
    organization = factory.SubFactory(OrganizationFactory)
    role = factory.SubFactory(OrgRoleFactory)
    status = "active"
    is_primary = True
