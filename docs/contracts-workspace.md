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

## Not done

- PDF output. WeasyPrint needs Pango and Cairo in the bulk worker image, so it is not installed.
  `GET /contracts/<id>/document?lang=en|ar` returns printable HTML (Arabic is right to left),
  escaped and sandboxed by CSP. The `pdf` field is `null`; no `pdf_file`/`pdf_sha256` exists. The
  signed hash is over the canonical contract content, not over a PDF.
- Hourly billing posts no money. Approval emits `timesheet.billing_requested` (unique reference
  `timesheet:<uuid>`) and sets `billing_status = pending`. The ledger posting is Spec 06 work.
- Applying a new contract version to live milestones, and escrow left when a contract ends.
- Replacement guarantee: no such flag exists, so the shortlist uses the normal recruiter SLA.
- Meeting recaps (the video spec) feed no decisions into the handover pack yet.

## Engines (queues in `engines.py`)

| Engine | Queue | What |
| --- | --- | --- |
| `engagement.expire_proposals` | default | expires sent or shortlisted proposals past `expires_at` |
| `engagement.auto_approve_timesheets` | default | approves sheets after 5 days unless disputed |
| `engagement.risk_scan` | default | due in 48h and not submitted; no provider activity 5 days; more than 2 change requests on a milestone |
| `engagement.progress_digest` | bulk | deterministic Spec 05 `progress.digest` baseline, by notification preference |

Beat rows are seeded by `apps/engine` migration 0005.
