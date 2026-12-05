# Release note: legal permission wildcard removed

Branch: `freelancing/fix-legal-perm-wildcard` (PR 18).

## What changed

`HasPlatformPermission` (`backend/apps/legal/permissions.py`) no longer treats
`admin.access` as a wildcard. Access now needs all of these:

1. `is_active` is true.
2. `is_staff` is true.
3. The user's platform role holds at least one of the view's explicit
   permissions.

`admin.access` alone opens nothing in these views.

## Which views are affected

| Class | Required permission | Used by |
| --- | --- | --- |
| `IsLegalPolicyAdmin` | `config.manage` | Defined; no view uses it yet |
| `IsPrivacyAdmin` | `compliance.manage` | Legal operator views (`apps/legal/operator_views.py`, 6 views) |
| `IsFinancePolicyAdmin` | `finance.manage` | Finance governance views (`apps/finance/governance_views.py`, 5 views, plus the owner-or-finance-admin check in the case view) |
| `CanModerate` | `moderation.manage` | Moderation queue and decision views (`apps/marketplace/moderation.py`) |

`CanModerate` extends `HasPlatformPermission`, so it gets the same check. It
needs `moderation.manage`, not one of the three names above.

## Who loses access

- Non-staff users who held `admin.access`.
- Staff users who held `admin.access` but none of `config.manage`,
  `compliance.manage` or `finance.manage`. For moderation, the missing name is
  `moderation.manage`.
- Inactive users (`is_active` false).

## How to grant access again

1. Set `is_staff` on the user.
2. Give the user a role that holds the explicit permission for the area:
   `config.manage`, `compliance.manage`, `finance.manage` or
   `moderation.manage`. Roles and their permissions are in
   `backend/apps/core/permissions_catalog.py`. The `platform_admin` role holds
   all of them.

## Who is not affected

Normal users. These views were never open to them. Ordinary users still act
only on their own records, as before.
