# Design: First project confidence

Checked against `main` at `c7858cf`. If a named file has moved, find its replacement and note it in the PR.

- Guarantee is a policy on top of the existing dispute, replacement and refund flows. No new money path.
- Working agreement: JSON on `ContractRecord`, shown in the contract PDF in both languages.
- Review questions map to `Review.criteria`. Old reviews stay as they are. Keep the two-sided hidden period.
- Invitation reuses the proposal invitation if one exists. Otherwise add `RequestInvitation` with a unique (request, provider).
