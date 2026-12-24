# Design: Subscription care

Checked against `main` at `c7858cf`. If a named file has moved, find its replacement and note it in the PR.

- Extends the lifecycle of Spec 16 with `paused_until`. Pause is a state of the same subscription, not a new one.
- Value counter: join `Proposal.origin=dalel` to released ledger rows. Nightly aggregate, currency kept separate.
- Messages use the existing lifecycle engine, consent and caps. Renewal notices are service messages and are always sent.
- Yearly payment in 3 or 4 parts is not built now. It needs the bank's answer about recurring charges, so it is a note in Spec 30.
