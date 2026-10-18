# Escrow Terminology Audit

Per spec §27 / prompt §36: the word "escrow" must not be used in **user-facing** copy unless the
actual legal/payment structure confirms USAM may lawfully operate and describe it that way.
**Internal technical names** (ledger account codes, function names) may remain.

**Status:** `LEGAL_REVIEW_REQUIRED`. Every occurrence is enumerated below and classified. Nothing
was mass-renamed because the correct replacement (and whether "escrow" is permissible at all)
is a legal decision; renaming user-facing strings without that decision would be guesswork.

## Classification key
- **INTERNAL** — ledger account code / function / field / kind. Safe to keep; renaming is risky
  and changes nothing user-facing. Recommend keep.
- **USER-FACING** — appears in UI copy, API response text shown to users, or policy text.
  **Rename candidate** → "Payment Protection" / "Held Funds" / "Reserved Funds" pending counsel.

## Backend

| File | Occurrence | Class |
|---|---|---|
| `apps/finance/ledger.py` | `fund_escrow()`, `get_account("escrow", ASSET)`, memo "Escrow funding" | INTERNAL |
| `apps/finance/models.py` | `LedgerAccount.code` comment, `kind` choices `payment\|escrow\|...`, `Order` docstring | INTERNAL |
| `apps/finance/governance.py` | `ledger.get_account("escrow", ...)` in refund posting | INTERNAL |
| `apps/billing/engine.py` | escrow asset draw-down (payout/retainer), docstrings | INTERNAL |
| `apps/trust/engines.py` | `_release_escrow`, docstrings | INTERNAL |
| `apps/finance/commerce.py` | `payment="Milestone-based, funds held in escrow until acceptance."`, `paymentProtection[]` "Funds held in escrow…", `refundPolicy` "unspent escrow", `cancellation` "unspent escrow refunded" | **USER-FACING** |
| `apps/finance/pricing.py` | rationale fallback "Funds held in escrow until milestones are accepted." | **USER-FACING** |
| `apps/engagement/builders.py` | proposal terms "Milestone-based payments held in escrow" | **USER-FACING** |
| `apps/platform/projections.py` | help article "How payments and escrow work", "Funds are held in escrow…" | **USER-FACING** |
| `apps/core/management/commands/seed_demo.py` | demo "Milestone escrow" | DEMO DATA (not prod) |

## Frontend

| File | Occurrence | Class |
|---|---|---|
| `src/features/offering/service-customizer.tsx` | "funded into escrow", "Funds stay in escrow…", "Charged immediately into escrow." | **USER-FACING** |
| `src/features/auth/auth-shell.tsx` | "Escrowed funding released only against accepted work" | **USER-FACING** |
| `src/features/platform/finance.tsx` | "escrow", "Pending / in escrow" | **USER-FACING** |
| `src/features/org/project-workspace.tsx` | multiple "into escrow", "escrowed payment" | **USER-FACING** |
| `src/features/engagement/contract-checkout.tsx` | "Funds move into escrow now…", "Amount held in escrow", acknowledgement | **USER-FACING** |
| `src/routes/checkout.index.tsx`, `checkout.success.tsx`, `finance.index.tsx`, `business.finance.tsx` | meta/description "escrow" | **USER-FACING** |
| `src/routes/legal.payments.tsx` | meta "escrow" | **USER-FACING (policy)** |

## Recommendation
If counsel does NOT confirm regulated escrow, replace USER-FACING occurrences with
"Payment Protection" / "Held Funds" / "Reserved Funds" in a single pass (frontend copy +
`commerce.py`/`pricing.py`/`builders.py`/`projections.py` response text), leaving all INTERNAL
ledger codes/functions unchanged. This is a copy-only change with no financial-logic impact.

**Not done in this pass** because it is a `LEGAL_REVIEW_REQUIRED` decision, not an internal gap.
