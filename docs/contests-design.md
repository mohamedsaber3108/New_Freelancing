# Contests (design only)

Spec 11 requirement 2.6, task 7. Nothing in this document is built. It records the design so a
later change can build it without re-deciding the rules.

## Scope

- Design categories only. A `ServiceCategory` gets a `contest_allowed` flag (default off). A
  contest can only be opened in a category with the flag on. Software, data and any work that
  needs access to client systems are out of scope: unpaid speculative work there is not fair to
  providers and is hard to judge.
- One client, one brief, one prize, one winner. No multi-prize or guaranteed-runner-up prizes in
  the first version.

## Models (planned, `apps/buying`)

```
Contest(uuid, client, organization?, category, title, brief, prize_amount, currency,
        submission_deadline, decision_deadline, status, winner_entry?, escrow_reference)
Entry(uuid, contest, provider, files[], note, status, submitted_at)
```

`Contest.status` is a state machine (django-fsm-2, like `Milestone`):

```
draft -> funded -> open -> judging -> awarded -> ip_transferred
                    \-> cancelled (refund)      \-> no_winner (refund rule below)
```

`Entry.status`: `submitted -> shortlisted -> won | not_selected | withdrawn`.

## Money

- The prize is paid into escrow when the contest moves `draft -> funded`, through the same path
  as a milestone: a `PaymentIntent` settled by `commerce.settle_intent`, a ledger posting with a
  unique `(kind, reference)` (`kind="escrow"`, reference = the intent reference). The contest
  opens only after the escrow posting exists.
- Award: one `post_release` to the winner's provider account, platform fee taken the same way as
  milestone release (`apps.finance.fees`).
- Cancel before any entry: full refund (`post_refund`).
- No winner chosen by `decision_deadline`: the prize is released to the best-ranked shortlisted
  entry if any exists; with no shortlist, refund minus the platform fee. The rule is shown to the
  client before funding, in English and Arabic.
- Organization contests go through the Spec 11 approval policies and budgets
  (`apps.organizations.business.enforce_funding`) before the payment starts.

## IP transfer

- Entries stay the provider's property until the award. Files are stored privately
  (`apps.files`), shown to the client as watermarked previews with short-lived signed links.
- On award the winner uploads the final source files, the client accepts them, and a transfer
  record (provider, client, contest, files, timestamp, terms version) is stored. The legal text
  comes from `apps.legal`, versioned like other terms.
- Non-winning entries are never released to the client and are deleted from the preview store
  30 days after the award.

## Abuse and fairness

- Minimum prize per category (staff-set). Maximum open contests per client.
- A provider sees only their own entries until the award.
- Plagiarism reports go to the dispute flow (Spec 12 admin screens).

## API (planned)

| Method | Path | Who |
| --- | --- | --- |
| POST | `/buying/contests` | client |
| POST | `/buying/contests/{id}/fund` | client |
| GET | `/buying/contests/{id}` | client, or a provider (own entries only) |
| POST | `/buying/contests/{id}/entries` | provider |
| POST | `/buying/contests/{id}/award` | client |
| POST | `/buying/contests/{id}/ip-transfer/accept` | client |

## Not decided

- Whether a client may extend `submission_deadline` after entries exist (suggest: once, by at
  most 7 days, with notice to entrants).
- Tax treatment of prizes paid to providers outside Egypt: needs the accountant who owns
  `TaxInvoiceProvider`.
