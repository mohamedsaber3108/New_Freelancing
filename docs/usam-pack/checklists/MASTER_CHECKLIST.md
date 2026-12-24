# كل المهام بالترتيب

`[x]` بس لما يكون جنبها commit واسم اختبار. المهام اللي عليك انت في `00_DECISIONS/07_OWNER_CHECKLIST_AR.md`.

- [ ] 0.1 التجهيز

## فيز 1: موقع صادق وعربي

### 1.1 نشيل أي حالة مخترعة (سبيك 31)

- [ ] 1.1-1 Tests that fail today for status, risk, success message and guest pages
- [ ] 1.1-2 Public status endpoint and page on real checks
- [ ] 1.1-3 Remove invented risk, zero ratings and Emerging rank
- [ ] 1.1-4 Real success handling in the shared section page
- [ ] 1.1-5 Guest guard with safe return address, public parts of trust and support
- [ ] 1.1-6 Error map in ar and en
- [ ] 1.1-7 Empty-market states and filter-aware suggestions
- [ ] 1.1-8 Cookie notice and header on small screens, with screenshots at 360, 390 and 430 px

### 1.2 عربي في كل صفحة (سبيك 32)

- [ ] 1.2-1 Coverage test with today's baseline
- [ ] 1.2-2 Server-side locale by cookie and `?lang=`, no language flash
- [ ] 1.2-3 Shared page parts translate their own text
- [ ] 1.2-4 Public pages copy, titles and descriptions
- [ ] 1.2-5 Register, onboarding and emails
- [ ] 1.2-6 Client, business and freelancer pages (`features/org/kit.tsx` and `request-detail.tsx` have no translation call at all)
- [ ] 1.2-7 Mixed-direction fixes and glossary check
- [ ] 1.2-8 Raise the baseline to 95% and make the check blocking

### 1.3 مساحة العميل (سبيك 33)

- [ ] 1.3-1 Access tests with two clients and an organisation
- [ ] 1.3-2 Home endpoint with a query-count test
- [ ] 1.3-3 Client home and new-client state, ar and en
- [ ] 1.3-4 Requests and projects lists with filters and paging
- [ ] 1.3-5 Matches for a request with reasons
- [ ] 1.3-6 Retainers, private pool and settings
- [ ] 1.3-7 Redirect duplicated browse pages
- [ ] 1.3-8 Business pages on the same parts, remove what has no backend
- [ ] 1.3-9 Update the route matrix and retire the empty endpoint
- [ ] 1.3-10 E2E: a client posts a request, reads a proposal, funds and accepts a milestone from the home page

- [ ] فيز 1: كل الاختبارات مرة، تقرير عربي، وموافقتك

## فيز 2: أساس الفلوس والباقات

### 2.1 تصليح الاشتراك (سبيك 16)

- [ ] 2.1-1 Write the failing tests first: ended subscription, ledger and invoice rows, hosted processing, grace, concurrency, mock guard
- [ ] 2.1-2 Subscription fields, data migration and the one-live constraint
- [ ] 2.1-3 Calendar period function with table tests (month ends, leap year)
- [ ] 2.1-4 Billing run: end, renew, grace, retry schedule, notifications in ar and en
- [ ] 2.1-5 Settlement branch, ledger posting, invoice, refund reversal, reconciliation
- [ ] 2.1-6 Production guard against selling on the mock gateway
- [ ] 2.1-7 Coupon redemption rules
- [ ] 2.1-8 One fee rule for hourly work, stored per contract, with ledger tests for fixed and hourly side by side

### 2.2 الباقات كداتا (سبيك 17)

- [ ] 2.2-1 Models, constraints, migration and seed from `catalog/plans.json`
- [ ] 2.2-2 Capability registry plus the coverage test
- [ ] 2.2-3 Entitlement service, cache and safe fallback
- [ ] 2.2-4 Move existing callers (proposal quota, boost, custom address) without changing behaviour
- [ ] 2.2-5 Draft, validate, publish and rollback services
- [ ] 2.2-6 Upgrade, downgrade, price snapshot and notice rules
- [ ] 2.2-7 Hide-not-delete on downgrade, with a round-trip test
- [ ] 2.2-8 External grant endpoint with signature, replay protection, flag off
- [ ] 2.2-9 Shared PLAN_REQUIRED and LIMIT_REACHED component in ar and en

### 2.3 العملات من الدولار (سبيك 18)

- [ ] 2.3-1 Fix money formatting and add tests for 2.99, 99, 1690, ar and en
- [ ] 2.3-2 Market quote service with the no-EGP-derivation test
- [ ] 2.3-3 Rounding table and property test (2% limit)
- [ ] 2.3-4 Rate storage, adapter, daily job, stale and jump guards, staff alert
- [ ] 2.3-5 Country choice, mismatch flow and change limit
- [ ] 2.3-6 Tax rows, Egypt active, others inactive, tax line at checkout
- [ ] 2.3-7 Connect the currency select, "about" wording, USD beside local price
- [ ] 2.3-8 Admin pins with expiry (UI in Spec 19)

### 2.4 تحكم الأدمن الكامل (سبيك 19)

- [ ] 2.4-1 Permissions, endpoints and validation errors keyed by field
- [ ] 2.4-2 Prices and features tabs with inline limits, order and ar/en text
- [ ] 2.4-3 Preview, diff, affected count, publish and restore
- [ ] 2.4-4 Maker/checker rule with the single-staff path
- [ ] 2.4-5 Coupons, user grants and country pins
- [ ] 2.4-6 Results tab from real rows, empty states when there is no data
- [ ] 2.4-7 Move four env flags to switches and add plan and percentage audiences
- [ ] 2.4-8 E2E: change 2 to 3, publish, see 3 on `/pricing` and in the entitlement API, restore

- [ ] فيز 2: كل الاختبارات مرة، تقرير عربي، وموافقتك

## فيز 3: القيمة اللي تستاهل اشتراك

### 3.1 رصيد دليل (سبيك 21)

- [ ] 3.1-1 Usage tables, reserve/commit/release, idempotency, two-thread test on Postgres
- [ ] 3.1-2 Period opening, reset and Max carry-over with date tests
- [ ] 3.1-3 Plan cost scope and 80/100% behaviour
- [ ] 3.1-4 Usage endpoint, meter component and messages in ar and en
- [ ] 3.1-5 Staff cost view and alert
- [ ] 3.1-6 Refund of units on error, timeout and budget refusal

### 3.2 ملف يثبت الشغل (سبيك 24)

- [ ] 3.2-1 Specialty model, editor, per-specialty portfolio page
- [ ] 3.2-2 Case study draft from acceptance, editor, client approval, publish
- [ ] 3.2-3 Portfolio review and profile improvement engines with evals
- [ ] 3.2-4 Full translation with stale marks
- [ ] 3.2-5 View counting, aggregates, privacy threshold and Max screen
- [ ] 3.2-6 Tailored order on the proposal page
- [ ] 3.2-7 Plan badge separate from trust badges
- [ ] 3.2-8 Export, deletion and retention for all new data

### 3.3 فرص وأسعار حقيقية (سبيك 25)

- [ ] 3.3-1 Remove invented pricing numbers and hide the old widget until 4.2 is ready
- [ ] 3.3-2 Picks, monthly count, reasons, not-for-me
- [ ] 3.3-3 Turn on alerts with plan rule, quiet hours, load test at 10,000 saved searches
- [ ] 3.3-4 Demand stats engine and board
- [ ] 3.3-5 Price and scope tool with milestones and basis
- [ ] 3.3-6 Proposal viewed event, follow-up engine and stop control
- [ ] 3.3-7 Weekly report in ar and en

### 3.4 ترشيح أقل وأحسن (سبيك 34)

- [ ] 3.4-1 One scoring service with the current results as a baseline test
- [ ] 3.4-2 Three answers with reasons in the feed and match pages
- [ ] 3.4-3 Not-for-me and decline reasons with the monthly tip
- [ ] 3.4-4 Places for new people with a deterministic test
- [ ] 3.4-5 Anonymous evidence cards with consent
- [ ] 3.4-6 Replay command and release rule
- [ ] 3.4-7 Fairness report for staff
- [ ] 3.4-8 Arabic trial with written results, no production change

- [ ] فيز 3: كل الاختبارات مرة، تقرير عربي، وموافقتك

## فيز 4: دليل الحقيقي

### 4.1 دليل بيرد بجد (سبيك 22)

- [ ] 4.1-1 Remove the mock badge and the empty approve button, and hide the page when no engine is live
- [ ] 4.1-2 Read tools with per-user access tests
- [ ] 4.1-3 Agent loop with limits, streaming, source links
- [ ] 4.1-4 PendingAction, approval card, hash check, expiry, audit
- [ ] 4.1-5 Request understanding engine and panel
- [ ] 4.1-6 Memory view and action log with undo
- [ ] 4.1-7 Limits page, hand-over to a person, weekly message rule
- [ ] 4.1-8 Eval sets (30 or more per engine), 100-question exam, difficult users, injection cases, CI gate
- [ ] 4.1-9 Redaction upgrade and privacy text (owner approval before live)

### 4.2 دليل بيقدم عنك (سبيك 23)

- [ ] 4.2-1 Extract one send service from the view with no behaviour change
- [ ] 4.2-2 ApplyRule model, screen and validation
- [ ] 4.2-3 Pipeline from the event with idempotency
- [ ] 4.2-4 Code checks for price, claims, contact data and duplicates
- [ ] 4.2-5 Two versions, choice and comparison
- [ ] 4.2-6 Request cap and reserved places, with tests
- [ ] 4.2-7 Auto mode with unlock, pause and daily limit, plus the kill switch in admin flags
- [ ] 4.2-8 Client label and complaint button
- [ ] 4.2-9 E2E: approve each, auto inside rules, blocked below the lowest price

### 4.3 مفتاحك ومعرفتك وتيليجرام (سبيك 28)

- [ ] 4.3-1 Encrypted key storage, test call, remove, rotation command, leak tests
- [ ] 4.3-2 Route calls by credential and skip unit counting correctly
- [ ] 4.3-3 Help and policy knowledge index with source links and unanswered list
- [ ] 4.3-4 Private user files in the index with deletion test
- [ ] 4.3-5 Telegram link, alerts, approve/skip, stop
- [ ] 4.3-6 promptfoo or the current eval runner in CI (choose one, do not keep both)

- [ ] فيز 4: كل الاختبارات مرة، تقرير عربي، وموافقتك

## فيز 5: صفحة الأسعار والمشتركين

### 5.1 صفحة الأسعار (سبيك 20)

- [ ] 5.1-1 Public endpoint with cache and query-count test
- [ ] 5.1-2 Freelancer and client tabs, cards, table, mobile view, ar and en
- [ ] 5.1-3 Home page section
- [ ] 5.1-4 Terms block, FAQ and sources test
- [ ] 5.1-5 Upgrade prompts with frequency rules
- [ ] 5.1-6 My plan page and cancel flow
- [ ] 5.1-7 Structured data, hreflang, Lighthouse and axe checks
- [ ] 5.1-8 E2E in ar and en, mobile and desktop: Egypt sees 99, India sees a converted dollar price, US sees 2.99

### 5.2 نحافظ على المشترك (سبيك 35)

- [ ] 5.2-1 Value counter with a ledger-backed list
- [ ] 5.2-2 Renewal notices with exact amounts, ar and en
- [ ] 5.2-3 Pause and resume with date tests
- [ ] 5.2-4 Cancel page with pause and one-tap cancel
- [ ] 5.2-5 14-day yearly refund through the existing refund path
- [ ] 5.2-6 First-payment moment with frequency rule

- [ ] فيز 5: كل الاختبارات مرة، تقرير عربي، وموافقتك

## فيز 6: التوسع والمحتوى

### 6.1 محتوى وأول ناس (سبيك 37)

- [ ] 6.1-1 Founding invitation, checklist and staff approval
- [ ] 6.1-2 Category opening rule and "opening soon" state
- [ ] 6.1-3 Field guide template and the first 3 guides
- [ ] 6.1-4 For-freelancers and for-business pages on real screens
- [ ] 6.1-5 Public samples of contract, milestones and invoice
- [ ] 6.1-6 Blog from the CMS with the first 12 articles
- [ ] 6.1-7 Case study replacement flow
- [ ] 6.1-8 Speed and search checks for all new pages

### 6.2 العميل والنطاق (سبيك 27)

- [ ] 6.2-1 Change order model, API, UI, ledger-safe milestone creation
- [ ] 6.2-2 Scope guard engine with evals, private suggestions
- [ ] 6.2-3 Brief translator with voice input
- [ ] 6.2-4 Client and freelancer commitment figures with minimum sample
- [ ] 6.2-5 Trial milestone, available now, urgent
- [ ] 6.2-6 Six ready packages as content (owner approves prices)
- [ ] 6.2-7 Pre-delivery checks and next-step card
- [ ] 6.2-8 Neutral dispute summary shown to both sides

### 6.3 أمان أول مشروع (سبيك 36)

- [ ] 6.3-1 Working agreement form and contract attachment
- [ ] 6.3-2 Question-based review mapped to the current criteria
- [ ] 6.3-3 Client guide cards and prepared note
- [ ] 6.3-4 Personal invitations with monthly limit
- [ ] 6.3-5 Guarantee policy, staff screen and texts, flag off

### 6.4 إزاي تبقى فريلانسر (سبيك 26)

- [ ] 6.4-1 Models, progress detection, plan gate
- [ ] 6.4-2 Write the 8 steps in ar and en using `content/PROGRAMME_OUTLINE.md`
- [ ] 6.4-3 CMS editing with review date
- [ ] 6.4-4 Client rehearsal and project of the day
- [ ] 6.4-5 Starter projects with reviewer queue
- [ ] 6.4-6 Promise wording check in ar and en: no income or client guarantee anywhere
- [ ] 6.4-7 Replace the empty learning page and join it with the launchpad

### 6.5 أدوات النمو (سبيك 29)

- [ ] 6.5-1 Public price tool with SEO and rate limit
- [ ] 6.5-2 Fee-share referral behind a flag with ledger tests
- [ ] 6.5-3 Share images and approval check
- [ ] 6.5-4 Five lifecycle rules in ar and en, drafts first
- [ ] 6.5-5 AI-use note, quiet-month calculator
- [ ] 6.5-6 Monthly report page

- [ ] فيز 6: كل الاختبارات مرة، تقرير عربي، وموافقتك

## فيز 7: بنك الإسكندرية وفتح البيع

### 7.1 بنك الإسكندرية (سبيك 30)

- [ ] 7.1-1 Record the bank's written answers in `docs/payments-config.md` and set capability flags from them
- [ ] 7.1-2 Mode A end to end on the sandbox
- [ ] 7.1-3 Reminders, one-tap renewal, grace
- [ ] 7.1-4 Card country check with the Spec 18 flow
- [ ] 7.1-5 Mode B behind a capability flag
- [ ] 7.1-6 Run and paste all sandbox rows
- [ ] 7.1-7 Owner live test, then open sales with `plans.sale` flag

- [ ] فيز 7: كل الاختبارات مرة، تقرير عربي، وموافقتك
