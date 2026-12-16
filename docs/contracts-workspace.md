# Proposals, contracts, milestones and the project workspace (Spec 08)

Code: `backend/apps/engagement/` (service modules named below), `src/features/workspace/`,
`src/features/contracts/`, `src/features/org/proposals-panel.tsx`, `src/i18n/workspace.ts`.

## Two contract tables, one meaning each

- `engagement.ContractRecord` is the legal document: clauses, versions, signatures.
- `finance.Contract` is the commercial summary the checkout reads. It is created when both parties
  have signed and linked through `ContractRecord.finance_contract`. When a funded order creates its
  project, `contracts.link_project` ties the project to the signed record and to the provider.

## Flow

1. Provider sends a proposal. `expires_at` = sent time + `PROPOSAL_EXPIRY_DAYS` (default 14).
2. Client shortlists, declines (optional reason) or accepts (`decisions.py`). Accepting moves the
   request to `approved`, moves the other live proposals to `not_selected` with a notification, and
   drafts a contract from the proposal (one milestone with the full price: a proposal has no
   milestone list yet).
3. A custom offer is a chat message of kind `offer`. Accepting it drafts the contract and sends it
   for signature at once.
4. `contracts.send_for_signature` freezes the content and stores its SHA-256. Each side signs with
   a fresh step-up proof (`X-Step-Up-Token`). A signature stores user, role, time, IP, user agent,
   a hash of the step-up proof and the content hash. When both have signed the contract is `active`.
5. A change request, once approved by the client, can produce version n+1 (`new_version`). Both
   sign again; the old version becomes `superseded`.
6. Funding: `POST /contracts/<id>/fund` builds the checkout from the server price.

## Clause library and legal review

The seeded library (`clause_seed.py`, migration 0009) is placeholder text. Every clause carries
`legal_status = LEGAL_REVIEW_REQUIRED` and starts with that marker. A contract made from it has
`legal_review_required = true`, prints a draft banner, and **cannot be signed** until counsel sets the
template and clauses to `approved` in the admin. `CONTRACT_ALLOW_UNREVIEWED_SIGNING` (default off)
is the operator switch for test environments only.

## PDF, hourly billing, continuity

- **PDF.** When both sign, `contracts.ensure_pdfs` makes an English and an Arabic PDF with
  `apps/core/pdf.py` (reportlab, real selectable text, vendored Noto Naskh Arabic for the Arabic
  copy) and stores them as platform files (`document` scope, readable by the two parties). The
  SHA-256 of each PDF file is in `documents` and in the contract JSON (`pdf`). Each signature also
  records `document_sha256`: the hash of the English agreement PDF without the signature block,
  which both parties saw. `GET /contracts/<id>/pdf?lang=en|ar` returns a short-lived download
  link and the hash. If a PDF cannot be made, signing still works, the `documents` list stays
  empty and the `/pdf` route answers 503. `GET /contracts/<id>/document` (printable HTML) stays.
- **Hourly billing.** Approval sets `billing_status = pending`; the `engagement.bill_timesheet`
  engine (queue `critical`) takes the amount from the client's funded balance with one balanced
  release posting (`timesheet:<uuid>`, fee and tax from the active `FeeSchedule`). A short balance
  gives `needs_funding`, tells the client, and the auto-approve engine retries on each run.
  Default taken, owner may change: the fee percentages and taking the fee out of the billed
  amount. How a client tops up the balance for an hourly contract is not built (Spec 06), so a sheet
  bills only when the funds are already there.
- **Replacement guarantee.** `ContractRecord.replacement_guarantee` (staff set it in admin) gives
  the replacement shortlist `REPLACEMENT_GUARANTEE_SLA_HOURS` (default 2) instead of
  `MATCH_SLA_HOURS`. Where the flag should come from (the service catalogue) is another spec.
- **Handover pack.** `callDecisions` (decisions and action items from ready call recaps) and
  `fundsHeld` (funded milestones not settled). Ending a contract does not move money: the client is
  told, and the refund or release goes through Spec 06 and 09.

## New versions and live milestones

When both sign version n+1, `contracts.apply_to_live_milestones` changes the live milestones of the
projects that used version n (matched by position). Settled milestones (released, refunded, accepted)
never change. A funded milestone keeps its amount (the escrow holds it) but may be renamed: to add
money, the new version adds a milestone. Unfunded milestones may change name, amount and due date.
Extra milestones are created unfunded. Live milestones missing from the version are removed only when
unfunded, untouched and without submissions. The same checks run when the version is drafted
(`new_version` refuses with 409) and again at signing. The project budget is the sum of the new
amounts. A due date moves only when the version changed that milestone's days.

## Not done

- Hourly contracts have no milestone list, so versions of them change terms only.

## Engines (queues in `engines.py`)

| Engine | Queue | What |
| --- | --- | --- |
| `engagement.expire_proposals` | default | expires sent or shortlisted proposals past `expires_at` |
| `engagement.auto_approve_timesheets` | default | approves sheets after 5 days unless disputed |
| `engagement.risk_scan` | default | due in 48h and not submitted; no provider activity 5 days; more than 2 change requests on a milestone |
| `engagement.progress_digest` | bulk | deterministic Spec 05 `progress.digest` baseline, by notification preference |

Beat rows are seeded by `apps/engine` migration 0005.
