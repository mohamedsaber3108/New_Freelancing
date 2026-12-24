# Design: Client side and trust

Checked against `main` at `c7858cf`. If a named file has moved, find its replacement and note it in the PR.

- `engagement.ChangeOrder` with FSM (proposed, accepted, declined, expired). Acceptance creates a milestone through existing builders, and funding uses the existing path.
- Reuse `brief.extract`, `brief.clarify`, `scope.blueprint`, `monitoring.py`, `rehire.py`, `dss.py`, `disputes.py`. Do not add a second reputation score.
- Client record is visible to logged-in freelancers only, with a correction path.
- All client features are free. Clients never see plan prompts.
