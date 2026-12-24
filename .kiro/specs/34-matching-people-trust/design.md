# Design: Matching people trust

Checked against `main` at `c7858cf`. If a named file has moved, find its replacement and note it in the PR.

- Extend `discovery/matching.py`, and make `freelancer_opportunities.score` call it, so there is one scoring service. Weights stay in the existing governed config.
- `MatchFeedback` from Spec 25 is reused. Add `Proposal.decline_reason`.
- Snapshot features at decision time, so the replay does not use later data.
- Not now: LightGBM ranking (needs about 2,000 outcomes), Vowpal Wabbit, OR-Tools. The reasons are in the open-source decisions file.
