# Requirements: Client workspace real

Step 1.3. Priority: P0. Goal: A client who signs in finds their work.

Context: after sign-in a client lands on `/client`. That page, 11 other client pages and 10 business pages (22 routes marked `mock` in `route-status.ts`) call `/org/sections/<persona>/<key>`, which always returns `blocks: []`. The client sees "Nothing to show here yet" even with live projects. The real data already exists: `/org/requests`, `/org/projects`, `/org/proposals`, `/org/disputes`, invoices, contracts and consultations.

## Requirement 1: Home
1. `/client` SHALL show, in this order: what needs the client now (a proposal to read, a milestone to fund or review, a question to answer, an invoice), active projects with progress and next date, open requests with proposal count, money held and released.
2. A new client SHALL see one action, "describe what you need", and three examples. No empty grid.
## Requirement 2: Lists
1. `/client/requests` and `/client/projects` SHALL list real records with status, filter and paging, and open the existing detail pages.
2. `/client/matches` SHALL show ranked providers for a chosen request with reasons, from the current matching service.
3. `/client/retainers` SHALL list the client's retainers with used and remaining time, renewal date and stop.
4. `/client/private-pool` SHALL use the existing private pool records. `/client/settings` SHALL open the real settings.
## Requirement 3: One place to browse
1. `/client/talent`, `services`, `solutions`, `teams` and `discover` SHALL redirect to the public catalogue, which already works, and keep the client's navigation. Do not build second catalogue pages.
## Requirement 4: Business
1. Business home, requests, projects and spend analytics SHALL use the same components with the organisation's scope and approval state. Pages without a backend leave the menu and the route returns not found.
## Requirement 5: Access
1. A client SHALL never see another client's record. Each endpoint has a test with two clients and one organisation member.
