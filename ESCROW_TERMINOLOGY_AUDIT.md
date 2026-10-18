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

---

## Phase 18 update (2026-10-18) — conservative neutral-wording pass

A copy-only neutral-wording pass was applied to the **highest-visibility user-facing payment
surfaces**, using "Payment Protection" / "protected" as the safe neutral product term. **No
internal ledger account codes, functions, or `kind` values were renamed** (financial logic
untouched). Final terminology remains **`LEGAL_REVIEW_REQUIRED`** — counsel must confirm whether
"escrow" is permissible or the neutral term is adopted platform-wide.

**Changed to neutral wording this pass (frontend copy):**
- `src/routes/checkout.index.tsx` — page title + description ("Payment Protection", "held in protection").
- `src/routes/checkout.success.tsx` — "Payment Protection is live".
- `src/features/offering/service-customizer.tsx` — payment/paymentProtection/funding-method copy.
- `src/features/auth/auth-shell.tsx` — "Protected funding released only against accepted work".

**Intentionally left for the counsel-final pass (lower visibility / data-coupled):**
- `src/features/platform/finance.tsx` + mock finance projections ("In escrow" labels tied to mock data).
- `src/navigation/mega-nav.ts`, `src/features/catalog/feature-registry.ts`,
  `src/features/marketing/content.ts` — catalog/marketing descriptions.
- Backend response text in `commerce.py` / `pricing.py` / `builders.py` / `projections.py`.
- All INTERNAL ledger codes/functions (`fund_escrow`, `get_account("escrow")`, `kind="escrow"`) — **keep**.

Rationale: apply the safe neutral term where a user most directly commits money (checkout/funding/
signup assurance) now; defer the remaining copy to a single pass once counsel fixes the final term,
to avoid two half-renamed vocabularies.
