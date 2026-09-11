# USAM — Permission Matrix (M1)

Generated from apps/core/permissions_catalog.py. Authoritative decisions = apps.core.policy.

Total permissions: 111

## Platform roles

- **guest** (0 perms)
- **individual_client** (31 perms)
- **freelancer** (39 perms)
- **business_owner** (66 perms)
- **business_member** (31 perms)
- **enterprise_admin** (71 perms)
- **platform_admin** (112 perms)

## Organization system roals

- **owner** = Owner (66 perms)
- **admin** = Admin (18 perms)
- **hiring_manager** = Hiring Manager (16 perms)
- **project_manager** = Project Manager (12 perms)
- **finance** = Finance (11 perms)
- **procurement** = Procurement (8 perms)
- **compliance** = Compliance (6 perms)
- **member** = Member (8 perms)
- **viewer** = Viewer (6 perms)

## Step-up required

- apikey.create
- organization.billing.manage
- organization.ownership.transfer
- payment.release
- payout.manage
- refund.create
- security.manage
- user.delete

## Agent approval required

- contract.sign
- engagement.fund
- organization.billing.manage
- organization.ownership.transfer
- payment.authorize
- payment.create
- payment.release
- payout.manage
- refund.create
- user.delete