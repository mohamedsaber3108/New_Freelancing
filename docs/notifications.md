# Notifications (Spec 07)

## How a notification flows

1. Domain code calls `apps.platform.notify.notify(user, type, entity, data)`.
   `data` holds `title`, `body`, `category` (one of the categories in the preferences page),
   and optionally `important`.
2. `notify` writes the in-app row (`PlatformNotification`) and one outbox event
   `notification.created` in the same transaction. The same (user, type, entity) inside
   `NOTIFY_DEDUPE_WINDOW_MIN` (default 10) minutes returns `None` and writes nothing.
3. The engine `notify.fan_out` (queue `default`) sends the notification on the other channels.
   Every channel writes one `NotificationDelivery` row, unique per (notification, channel), so a
   retry never sends twice.

| Channel | Rule |
|---|---|
| in-app | Always. The row from step 2. |
| push (WebSocket) | When the user's `push` flag for the category is on. Sent to group `user.<uuid>`. |
| email | When the `email` flag is on. Sent at once if the user's digest setting is `off`, or the category is `security`. Otherwise held as an `email_digest` row. |
| WhatsApp | Cloud API template messages, off by default. See below. |

Security alerts always send email at once, ignore the `email` flag and carry no unsubscribe link.

## Digests

`notify.send_digests` (queue `bulk`) sends one email per user with pending items, then marks them
sent. Users with nothing pending get nothing. Two beat rows are seeded by migration
`platform_shared.0007`, both at 08:00 Africa/Cairo and editable in Django admin:

- `usam-digest-daily`: users whose digest is `daily` (and anyone who switched to `off` after items
  were queued).
- `usam-digest-weekly`: Sundays, users whose digest is `weekly`.

The default digest setting for a user is `daily` (set by the existing preferences code), so by
default non-security email arrives once a day. Quiet hours are stored but not applied to email
or push yet.

## Email provider

`EMAIL_BACKEND` decides. Default: the console backend (nothing leaves the server). For SES set

```
EMAIL_BACKEND=anymail.backends.amazon_ses.EmailBackend
AWS_SES_REGION=<region>
ANYMAIL_WEBHOOK_SECRET=<random string>     # turns the webhook route on
```

and give the process AWS credentials the usual way (instance role). The sender address must be a
verified SES identity. The webhook route `/api/v1/webhooks/email/` exists only when
`ANYMAIL_WEBHOOK_SECRET` is set. Point the SES event destination (SNS topic) at
`https://<user>:<secret>@<host>/api/v1/webhooks/email/amazon_ses/tracking/`.
A hard bounce, a complaint or a provider rejection adds the address to `EmailSuppression`, and no
email of any kind is sent to it afterwards.

## Unsubscribe

Every non-security email has `List-Unsubscribe` and `List-Unsubscribe-Post: List-Unsubscribe=One-Click`
headers and a link in the body: `/api/v1/notifications/unsubscribe/<signed token>`.
A GET shows a confirm button and changes nothing, so mail scanners that open links do no harm.
A POST (the button, or a mail client's one-click request) turns `email` off for that category.
The digest's link uses category `all`: every category except security. Tokens do not expire, so old
mail keeps working. `?lang=ar` shows the page in Arabic.

## WhatsApp (Cloud API, off)

`WHATSAPP_ENABLED` is false by default. A user is eligible only when the notification type is one
of the four below, the `whatsapp` flag of that category in their preferences is true (default
false) and they saved a number in international format (`whatsappNumber` on
`POST /api/v1/platform/notification-preferences`, checked as `+` and 8 to 15 digits). `send` posts
an approved template to `{WHATSAPP_API_BASE}/{WHATSAPP_API_VERSION}/{WHATSAPP_PHONE_NUMBER_ID}/messages`
with `Authorization: Bearer WHATSAPP_ACCESS_TOKEN`, in the user's language (`ar` or `en`), with
the notification title as the one body variable. The delivery row says `sent`, `skipped` (off, no
keys, no valid number, wrong event type) or `failed` (the API refused with a 4xx). A network error,
429 or 5xx raises so the engine retries.

Settings (environment only): `WHATSAPP_ENABLED`, `WHATSAPP_ACCESS_TOKEN`,
`WHATSAPP_PHONE_NUMBER_ID`, optional `WHATSAPP_API_VERSION` (default `v21.0`), `WHATSAPP_API_BASE`,
`WHATSAPP_TIMEOUT_SECONDS`.

**BLOCKED-OWNER:** a Meta Business account with verification, a WhatsApp phone number, the four
templates approved (category UTILITY, languages `en` and `ar`, one body variable each), the access
token, and a stored consent record. The request shape follows Meta's public Cloud API reference
and was only tested with a fake HTTP call. Send one real message to your own number before
turning the flag on. Add a row to `PROCESSOR_REGISTER.md` first. Templates to register:

| Notification type | Template name | Variables |
|---|---|---|
| `payment.received` | `usam_payment_received` | amount, project name |
| `milestone.submitted` | `usam_milestone_submitted` | milestone name, project name |
| `dispute.updated` | `usam_dispute_update` | dispute reference, new status |
| `security.alert` | `usam_security_alert` | alert kind (no codes or links) |

## Not wired yet

Only chat messages call `notify` (behind `MESSAGE_NOTIFICATIONS_ENABLED`, default off). The
payment, milestone and dispute events above must call `notify` from their own specs.

## WhatsApp lifecycle messages (spec 15 task 7)

Marketing messages from the lifecycle rules (finish your profile, continue your request, fund your
contract) can go out on WhatsApp. It is **off by default** and stricter than the account alerts above:

- `LIFECYCLE_WHATSAPP_ENABLED=true` and `WHATSAPP_ENABLED=true`, with `WHATSAPP_ACCESS_TOKEN` and
  `WHATSAPP_PHONE_NUMBER_ID` in the environment.
- The user opted in to **WhatsApp marketing** (`PUT /api/v1/legal/marketing-preferences` with
  `"whatsapp": true`; recorded as the consent purpose `marketing_whatsapp`) and is not suppressed.
  The per-category WhatsApp flag for account alerts is not marketing consent and does not count.
  Withdrawing every marketing channel sets the hard suppression flag. The opt-in is read again at
  the moment of sending.
- The user saved a valid number (`whatsappNumber` in notification preferences).
- The rule's channel is `whatsapp` and its `whatsapp_template` is the name of a **marketing**
  template Meta approved. The message body is the template's one variable. A rule with no template
  name sends nothing. Staff set the template name in the admin (Growth, Lifecycle rules).
- A network error, 429 or 5xx leaves the message queued and the next hourly scan retries it. A
  refusal (4xx: bad number, unapproved template) cancels the message.

Needs the owner (BLOCKED-OWNER): a WhatsApp Business account, the approved marketing templates in
English and Arabic, and the decision to switch it on. Nothing here was run against Meta; the tests
use a fake HTTP call. Opt-out by replying STOP is not handled: users withdraw in their settings.
