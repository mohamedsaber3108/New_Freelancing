# Requirements: Bank of alexandria subscriptions

Step 7.1. Priority: LAST. Goal: Switch real payments on.

Do this last, when the bank gives the test merchant and the owner says go. `finance/mpgs.py` already does hosted checkout, refunds, capture and signature checks for projects.

## Requirement 1: Bank questions first
1. The owner SHALL get written answers to `00_DECISIONS/07_OWNER_CHECKLIST_AR.md` section B: currencies, saved cards, recurring agreements, merchant-initiated charges, 3-D Secure, fees, settlement file.
## Requirement 2: Two safe modes
1. Mode A (works with hosted checkout alone): the user pays each period. Reminders 7, 3 and 1 days before, one tap to pay, then the grace period. No automatic charge.
2. Mode B (only after the bank enables it): first payment by the cardholder with consent and an agreement id, later payments started by the merchant with the token.
3. Yearly payment in 3 or 4 parts MAY be offered only if Mode B works and the owner approves. Otherwise it is not shown.
4. Consent text SHALL show amount, currency, interval and how to cancel. Card data never touches our servers.
## Requirement 3: Correct money
1. Access starts after a confirmed capture. Every charge has a ledger row and invoice (Spec 16).
2. Egypt is charged in EGP. Others are charged in USD, or in local currency if the bank confirms it. The user sees the exact amount first.
## Requirement 4: Proof before launch
1. All sandbox rows pass: success, decline, 3-D Secure fail, timeout, duplicate notification, wrong amount, refund, renewal, expired card, cancel, foreign card on the Egypt price.
2. One real small payment and refund in each currency by the owner, matched with the bank statement, before opening to users.
