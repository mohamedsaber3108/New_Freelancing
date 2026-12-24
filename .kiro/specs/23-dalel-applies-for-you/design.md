# Design: Dalel applies for you

Checked against `main` at `c7858cf`. If a named file has moved, find its replacement and note it in the PR.

- `apps/engagement/autopilot.py` plus model `ApplyRule`. Trigger: the existing `request.published` event, not a timer.
- Flow: event, eligible rules (hard filters), match, `request.understand`, `proposal.draft` v2, code checks, PendingAction or send through the same service as the manual send view. Extract that service from `FreelancerProposalSendView`, so quota, FSM, audit and events stay in one place.
- Add `Proposal.origin` (manual, dalel), `versions` (child rows) and `match_snapshot`.
- Unique (rule owner, request) so an event delivered twice sends once.
- Similarity uses the existing embeddings when on, otherwise trigram.
