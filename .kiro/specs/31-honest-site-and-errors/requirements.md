# Requirements: Honest site and errors

Step 1.1. Priority: P0. Goal: Remove every invented state and broken first impression from the live site.

Context: the live site (`c7858cf`) was opened on 24 Dec 2026 on a 390 px screen in Arabic. Every item below was seen there or read in the code.

## Requirement 1: No invented state
1. `/status` SHALL show only measured state. Today `src/features/marketing/content.ts::statusServices` is a fixed list, so the page always says "Partially degraded service" and describes a queue migration that is typed into the page.
2. A public status endpoint SHALL return database, queue, email and payment-provider checks with the time of the check. If a check is unknown, the page says "unknown", never "operational".
3. `clientRisk: "low"` with empty reasons in the opportunities feed (`freelancer_opportunities.py`, `freelancer_projections.py`) SHALL be removed. Show a risk only when a rule produced it, with the reason. Client `rating 0`, `hires 0` and `verified false` SHALL be shown as "new client", not as zero.
4. `OrgSectionPage` shows "Recorded. ... everyone involved has been notified" without calling the server. A success message SHALL appear only after a successful API answer.
5. Growth `Emerging` rank with percentile 0 SHALL be hidden until it is computed.
## Requirement 2: Guests
1. WHEN a guest opens a private page (`/client`, `/freelancer`, `/business`, `/enterprise`, `/admin`, `/reviews`, `/skill-tests`), THE SYSTEM SHALL send them to sign in and bring them back after it. Today they see "Authentication credentials were not provided."
2. Public information SHALL not need an account: `/trust-center`, `/support` and `/status` SHALL show their public part to guests.
3. No raw server message SHALL reach a user. Map each error code to a short ar/en sentence with one next action.
## Requirement 3: Empty market
1. WHEN a catalogue has no items at all, THE SYSTEM SHALL say that the category is opening, and offer "describe your need" and "join as a freelancer". Today an empty catalogue advises the visitor to raise a budget that they never typed.
2. Budget, timeline and team suggestions SHALL appear only when the user set that filter.
## Requirement 4: First screen on a phone
1. The cookie notice SHALL take at most 25% of a 844 px high screen, with accept and reject equally visible. Today it covers about a third.
2. The header SHALL not overlap at 360 to 430 px (seen on `/trust-center`).
