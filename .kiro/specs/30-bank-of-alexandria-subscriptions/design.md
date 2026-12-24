# Design: Bank of alexandria subscriptions

Checked against `main` at `c7858cf`. If a named file has moved, find its replacement and note it in the PR.

- Extend `MpgsGateway` with `create_agreement_checkout`, `charge_agreement` and `delete_token`. Capability flags per currency live in `PaymentProviderConfig`.
- Read the current Mastercard Gateway pages for credential-on-file and agreements for API version 100 before coding. Field names in blogs are not enough.
- Store the token encrypted, with last 4, brand, expiry and issuing country if the bank returns it.
- Keep `docs/payments-mpgs-test.md` as the run sheet and add the subscription rows.
