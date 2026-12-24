# Design: Opportunities pricing and reports

Checked against `main` at `c7858cf`. If a named file has moved, find its replacement and note it in the PR.

- Reuse `freelancer_opportunities`, `freelancer_alerts`, `freelancer_pricing`. Add `MatchPick` for the monthly count and `MatchFeedback`.
- `freelancer_projections.growth` returns empty lists today. Fill `marketDemand` and `skillGaps` from the new nightly engine `demand.stats` with the minimum sample.
- `proposal viewed` is needed for follow-ups: record the first client open.
- Reports run through the engine registry as batch jobs. Text comes from computed facts, and AI only phrases it.
- One rule object for nudges: at most one unasked message a day for all Dalel types.
