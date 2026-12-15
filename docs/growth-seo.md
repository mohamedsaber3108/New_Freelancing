# Growth, SEO and analytics (Spec 15)

Backend: `backend/apps/growth`. Frontend: `src/components/seo`, `src/routes/sitemap[.]xml.tsx`,
`src/routes/sitemaps.$kind.$page.tsx`, `src/routes/hire.$skill.$city.tsx`, `src/features/admin/growth-page.tsx`.

## What is on by default

| Part | Default | Switch |
| --- | --- | --- |
| Page meta, JSON-LD, sitemap, robots | on | none |
| Programmatic landing pages | on, `noindex` below the threshold | `SEO_MIN_PROVIDERS_FOR_LANDING` (3) |
| Referrals | off | `REFERRALS_ENABLED`, `REFERRAL_REWARD_AMOUNT` (0 posts nothing) |
| Analytics events | on, stored only with `cookie_analytics` consent | consent record of the user |
| PostHog forwarder | off | `ANALYTICS_FORWARD_ENABLED`, `POSTHOG_HOST` (https), `POSTHOG_PROJECT_KEY` |
| Lifecycle rules | seeded, all off | staff turn each rule on in Admin > Growth (reason is audited) |

## Server-side rendering

Route loaders on the detail pages (`/talent/$username`, `/services/$slug`, `/solutions/$slug`,
`/teams/$teamId`, `/experts/$expertId`) call `GET /api/v1/seo/meta/<kind>/<id>?lang=` while the
page renders on the server. The frontend container needs `API_INTERNAL_URL` (compose sets
`http://web:8000`), and Django `ALLOWED_HOSTS` must include `web`. The request sends
`X-Forwarded-Proto: https`, so the SSL redirect does not apply. If the API is slow (2.5 s) or down,
the page falls back to its generic title and description.

Language is `?lang=ar|en`. hreflang links point at those URLs, and the app opens the page in that
language when the parameter is present.

## Sitemaps

`/sitemap.xml` (index) and `/sitemaps/<kind>/<page>` are proxied from `/api/v1/seo/sitemap.xml` and
`/api/v1/seo/sitemap/<kind>/<page>`. Kinds: pages, talent, services, solutions, teams, experts,
landing. A file holds at most `SEO_SITEMAP_PAGE_SIZE` (45,000) URLs. Hidden, private, suspended and
unpublished items are not listed because the feeds use the same querysets as the public catalog.
The static page list is checked against `docs/route-matrix.md` by a test.

## Referrals

`GET /growth/referrals/me` gives the signed-in user a code. `POST /growth/referrals/attach {code}`
(within 7 days of sign-up, once) links the new user. The reward is posted only when
`milestone.accepted` is processed for a milestone of the referred user, through
`growth.referral_milestone`: a ledger transaction of kind `referral_reward` (debit
`referral_rewards` expense, credit the user's `user_credits` liability) plus a `Credit` row, with a
unique reference per referral and role. Held referrals (IP burst, device reuse, referrer trading
with the referred user) never pay out by themselves; staff review them in Django admin.

## Analytics

Server events come from outbox events: `discovery.requested` (intake started), `proposal.sent`,
`order.funded`, `milestone.accepted`. The browser may report `brief_ready` and `route_chosen` to
`POST /growth/analytics/events`. "Contract signed" is not tracked: the finance `Contract` row has no
owner, so an event could not be tied to a user.

## Lifecycle messaging

`growth.lifecycle_scan` runs hourly (beat row `usam-growth-lifecycle-scan`). In-app messages are
written to `PlatformNotification`. Email messages stay `queued` for the notification sender (spec
07). AI-written rules only create `draft` messages, which staff release one by one.
