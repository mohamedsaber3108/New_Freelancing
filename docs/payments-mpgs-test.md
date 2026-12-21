# MPGS test-merchant checklist (spec 06, task 13)

Status: **NOT RUN: needs the Alex Bank test merchant.** The adapter (`backend/apps/finance/mpgs.py`)
is tested against faked HTTP and recorded-shape JSON only (`backend/tests/test_payments_mpgs.py`).
No call has been made to a real gateway and no browser checkout has been done. Only after every row
below passes does the owner switch to production credentials.

## Spec drift

Where spec 06 (`requirements.md`, `design.md`, `tasks.md`) and the code differ. Items marked
"to confirm" are things the spec or the public docs state and the test merchant must prove.

1. **No encrypted field.** The design says to store `session.id` and `successIndicator` on the
   intent in an encrypted field. This code base has no field encryption helper, so both are kept in
   `PaymentIntent.provider_data` (JSON), never returned by an API and never logged. Move them to an
   encrypted field when one exists.
2. **No `RefundAttempt` wiring.** The design says the refund transaction id is our `RefundAttempt`
   uuid. `MpgsGateway.refund(intent, amount, attempt_id=None)` takes the id as an argument
   (a new uuid when none is given). `refunds._return_money` still calls `refund(intent, amount)`
   without an id, so a retry of that call is not idempotent at the gateway yet. Pass the attempt
   uuid there when the refund flow is next touched.
3. **`verify_webhook(headers)`.** The spec signature has no body; the older `MockGateway` takes
   `(headers, body)`. MPGS authenticates by header only, so the adapter takes headers.
4. **Checkout session route.** The design shows `POST /finance/checkout/{order}/session`. The code
   opens the session inside the existing fund calls (`/engagement/fund`, `/finance/milestones/fund`,
   payment links) through `funding.charge`, and returns the session in the `checkout` field. There
   is no separate session route.
5. **Poller interval and threshold.** The design says every 5 minutes. The existing schedule is every
   10 minutes (`usam-finance-poll-stuck-intents`); the MPGS threshold is 10 minutes in `processing`.
6. **A decline does not fail the intent at once.** Hosted Checkout lets the buyer try another card
   on the same order, and a notification for the declined attempt can arrive before the successful
   one. Failing the intent on that notification would leave a real payment unsettled. So a decline
   changes nothing; the poller fails an intent only when the gateway shows no capture and the
   intent is older than `MPGS_ABANDON_AFTER_MINUTES` (default 60). A payment that is captured after
   an intent was failed goes to `needs_review` with a reconciliation mismatch. Set the value at or
   above the merchant's session lifetime.
7. **No site-wide CSP exists.** The task says to add the gateway host to `script-src` and
   `frame-src`. Neither nginx (`deploy/nginx.conf`) nor Django nor the SSR server sets a
   `Content-Security-Policy` today (only `X-Frame-Options`, `X-Content-Type-Options`,
   `Referrer-Policy`, HSTS). Adding an enforcing policy blind could break the app, so none was
   added. When one is introduced it must include `script-src https://<MPGS_GATEWAY_HOST>` and
   `frame-src https://<MPGS_GATEWAY_HOST>` (and `connect-src` if the bank's page needs it). The
   frontend loads the script from the host the server sends, and refuses anything that is not
   `https://…/static/checkout/checkout.min.js`.
8. **Return address and `resultIndicator`** (to confirm). The `returnUrl` sent is
   `{PAYMENT_RETURN_URL}?intent=<intent uuid>`. The gateway is expected to add
   `resultIndicator=…` to it (with `&`). If the bank's gateway drops our `intent` parameter or
   rewrites the query, the return page cannot name the intent.
9. **Per-order `notificationUrl`** (to confirm). When `PAYMENT_NOTIFICATION_URL` is set it is sent
   as `order.notificationUrl`. If the merchant's webhook is configured only in Merchant
   Administration, leave it empty and set the URL and secret there.
10. **Field names and enums** (to confirm). The order statuses, `result` values,
    `totalCapturedAmount` / `totalAuthorizedAmount`, the `transaction[]` shape used by `void`, and
    the `error.cause` text come from the public version 100 reference, not from the bank's gateway.
    The design asks for a check against `/api/documentation/apiDocumentation/rest-json/version/100/`
    on the bank's host before first use.
11. **Retrieve Transaction** is not implemented; Retrieve Order is enough for settlement. Daily
    reconciliation (task 9) still reads Paymob only (`reconcile_paymob`); the MPGS settlement-report
    reconciliation is not part of tasks 2, 3 and 3b.
12. **Payment links** pay without an account, but the return page and the confirm endpoint need a
    signed-in owner. For MPGS a payment-link buyer is settled by the notification and the poller,
    and the return page will show an error until the link flow has its own status route.

## Before you start

- [ ] Alex Bank test merchant id, API password, notification secret and gateway host. Server only,
      never in git.
- [ ] A public HTTPS URL for the staging backend; the gateway cannot call localhost.
- [ ] Set on staging: `PAYMENT_GATEWAY=mpgs`, `MPGS_MERCHANT_ID`, `MPGS_API_PASSWORD`,
      `MPGS_NOTIFICATION_SECRET`, `MPGS_GATEWAY_HOST`, `MPGS_API_VERSION=100`,
      `PAYMENT_RETURN_URL` (`https://<host>/checkout/return`), `PAYMENT_NOTIFICATION_URL`
      (`https://<host>/api/v1/finance/webhooks/mpgs`).
- [ ] In Merchant Administration: enable webhook notifications, send the same secret in the
      `X-Notification-Secret` header.
- [ ] The test cards and 3-D Secure test numbers from the bank's integration pack.
- [ ] A staging account that can fund a milestone of a small EGP amount (for example 10.00).

## Checklist

Mark a row only when you saw the result. Every row starts as NOT RUN.

| # | Case | Steps | Expect | Result |
|---|---|---|---|---|
| 1 | Success | Fund a milestone, pay with a success card | Return page shows "Payment received"; intent `succeeded`; milestone funded; one escrow ledger posting; one invoice | NOT RUN: needs the Alex Bank test merchant |
| 2 | Decline | Pay with a declined card, then with a good card on the same page | After the decline the intent stays `processing`; after the good card it is `succeeded` once | NOT RUN: needs the Alex Bank test merchant |
| 3 | Decline, give up | Pay with a declined card and close the page; wait past `MPGS_ABANDON_AFTER_MINUTES` plus one poll | Intent `failed`; milestone still unfunded; no ledger lines | NOT RUN: needs the Alex Bank test merchant |
| 4 | 3-DS challenge | Pay with a 3-D Secure test card and finish the challenge | Same as row 1 | NOT RUN: needs the Alex Bank test merchant |
| 5 | 3-DS fail | Fail the 3-D Secure challenge | Not funded; the return page does not show success | NOT RUN: needs the Alex Bank test merchant |
| 6 | Abandoned checkout | Open the payment page and close it without paying | Intent stays `processing`, then `failed` after the window; a new Fund starts a new session | NOT RUN: needs the Alex Bank test merchant |
| 7 | Duplicate notification | Replay one notification with the same `X-Notification-ID` (curl, with the secret) | Answer 200 `duplicate: true`; no second settlement; one `PaymentWebhookEvent` row | NOT RUN: needs the Alex Bank test merchant |
| 8 | Bad notification | Send a notification with a wrong or missing `X-Notification-Secret` | 401; nothing stored | NOT RUN: needs the Alex Bank test merchant |
| 9 | Notification before return | Pay, and stop the browser before it returns | The notification settles the intent without the return page | NOT RUN: needs the Alex Bank test merchant |
| 10 | Forged return | Open the return address with a made-up `resultIndicator` | 400 from the confirm call; status unchanged | NOT RUN: needs the Alex Bank test merchant |
| 11 | Poller | Pay, block the notification and the return, wait 10+ minutes | The poller settles it from Retrieve Order | NOT RUN: needs the Alex Bank test merchant |
| 12 | Full refund | Cancel a funded, not started milestone | Gateway shows a REFUND for the full amount; intent `refunded`; ledger reversed | NOT RUN: needs the Alex Bank test merchant |
| 13 | Partial refund | Agree a partial refund on both sides | Gateway shows a REFUND for that amount; intent stays `succeeded` | NOT RUN: needs the Alex Bank test merchant |
| 14 | Refund retry | Repeat a refund call with the same attempt id | One refund at the gateway (see drift item 2) | NOT RUN: needs the Alex Bank test merchant |
| 15 | Amount check | Change the amount in the gateway's Merchant Administration test tool, or capture less | Intent `needs_review`, reconciliation mismatch, nothing funded | NOT RUN: needs the Alex Bank test merchant |
| 16 | AUTHORIZE mode | Set `MPGS_INTERACTION_OPERATION=AUTHORIZE`; pay; capture; void a second one | Funding on authorisation; `capture` and `void` calls accepted | NOT RUN: needs the Alex Bank test merchant |
| 17 | Wrong currency | Fund in a currency not in `MPGS_CURRENCIES` | 422 `PAYMENT_CURRENCY_NOT_SUPPORTED`, no gateway call | NOT RUN: needs the Alex Bank test merchant |
| 18 | Gateway down | Block the gateway host from the server | Fund answers 503 and nothing is left open; after 5 failures the breaker opens | NOT RUN: needs the Alex Bank test merchant |
| 19 | Script load | Open checkout in a browser with the real CSP (when one exists) | The page loads `checkout.min.js` and opens the payment page | NOT RUN: needs the Alex Bank test merchant |
| 20 | Logs | Search the application logs and Sentry for the API password and the success indicator | Not found | NOT RUN: needs the Alex Bank test merchant |

## After the run

- Fix `mpgs.py` and its fixtures wherever the live gateway differs, and update the drift list above.
- Only then change the environment to production credentials. Production refuses to start with
  `PAYMENT_GATEWAY=mpgs` when any of the five values is missing.
