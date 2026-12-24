# Design: Currency and markets

Checked against `main` at `c7858cf`. If a named file has moved, find its replacement and note it in the PR.

- `backend/apps/plans/markets.py`: `quote(plan, interval, country, currency) -> {charge, display, usd_base, rate, rate_at, tax}`. The server returns ready values. The browser never does the maths.
- Keep `finance/fx.py` as it is: it reports finished payments in EGP. That is accounting, not pricing. Do not merge the two.
- Reuse `ExchangeRate` with base USD. Provider behind an adapter `RateProvider.fetch()`. Before choosing one, read its current terms for commercial use, attribution and coverage of EGP, INR, PKR, BDT, IDR, NGN, KES, MYR, SAR and AED. Open the host in the server firewall. Start with manual entry in admin so launch does not wait for it.
- Rounding steps per currency in a table with a test for the 2% limit. The country tables in the source PDF are references for a sanity check, not seeds.
- Fix `formatMoney` in `src/i18n/provider.tsx`: 0 decimals only if the amount is whole. Check all callers (30 files) with the existing tests.
- The footer currency select is not connected to anything. Connect it to the preference store and `/pricing`. Project and contract amounts stay in their own currency.
- The bank confirms which currencies the merchant account can charge. If only EGP and USD, display is local and the charge is in USD.
