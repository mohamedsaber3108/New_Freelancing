# USAM Master Ecosystem — Feature Link Catalogue

**Platform:** USAM Freelancing (`usam-freelancing`) · أُسام للعمل الحر
**Base URL:** `https://freelancing-platform.usamif.com`
**Machine-readable twin:** [`usam-master-feature-links.json`](./usam-master-feature-links.json)
**Generated from:** `src/features/catalog/feature-registry.ts` (single source of truth)

> This catalogue tells the USAM Master Ecosystem website how to present and link to every real feature of this platform. Each feature has a **public overview URL** (safe to link from anywhere) and a **direct application URL** (may require sign-in). All paths are root-relative and also valid against the base URL above.

---

## ⚠️ Integration notes (read first)

**1. Base URL is not browser-verified.**
The domain `https://freelancing-platform.usamif.com` is taken from the server config (`deploy/nginx.conf`). HTTPS wiring exists in the repo, but a live `HTTPS 200` at this host was **not** confirmed from this environment. The Master site should re-verify the live origin, or use the relative routes (which are stable regardless of domain).

**2. There is no shared sign-on yet.**
This platform authenticates with its own JWT session. The Master Ecosystem does **not** share a session with it today. To link a protected feature, use the **Login URL** column, which carries a validated return path:

```
https://freelancing-platform.usamif.com/login?redirect=<url-encoded-internal-path>
```

After the user signs in (and passes email-verification + onboarding gates), the platform returns them to that destination. The return path is validated to be internal/same-origin only (`src/lib/safe-redirect.ts`) — absolute URLs, protocol-relative URLs, and auth-loop targets are rejected. **Never** put tokens or user data in these URLs.

**3. Public vs direct.**
- Link **public overview URLs** freely (marketing, cards, menus). They never expose private data.
- Link **direct app URLs** for eligible users. For `access: public` features the overview and app URLs are usually the same page. For gated features, prefer the **Login URL**.

**4. Status is honest.** `live` = usable now; `beta` = usable but still maturing; `planned`/`unavailable` = not linkable yet (none in this catalogue are planned/unavailable). `verified` means the route exists and typechecks/builds — not that it was click-tested in a browser.

---

## Suggested Master categories

| Category | Label (EN) | Label (AR) |
|---|---|---|
| `discover` | Discover | اكتشف |
| `hire` | Hire & buy | وظّف واشترِ |
| `deliver` | Deliver | نفّذ وسلّم |
| `sell` | Sell & grow | اعرض ونمِّ |
| `organization` | For organizations | للمنظمات |
| `trust` | Money & trust | المال والثقة |

A single public hub lists all of these by goal: **`/features`** (`https://freelancing-platform.usamif.com/features`).

---

## Feature catalogue

Columns: **ID** · **Name (EN / AR)** · **Overview** (public) · **App / Login** (direct) · **Access** · **Status**.
`Login` is shown when the destination requires sign-in; otherwise the App URL is directly linkable.

### Discover

| ID | Name | Overview | Direct | Access | Status |
|---|---|---|---|---|---|
| `dalel-ai-guide` | Dalel — AI guide / دليل | `/dalel` | `/dalel` | public | live |
| `ai-discovery` | AI discovery / الاكتشاف الذكي | `/explore` | `/discover` | public | live |
| `unified-search` | Unified search / البحث الموحّد | `/explore` | `/search` | public | live |
| `browse-categories` | Browse by category / التصفّح حسب التصنيف | `/categories` | `/categories` | public | live |

### Hire & buy

| ID | Name | Overview | Direct | Access | Status |
|---|---|---|---|---|---|
| `hire-talent` | Hire talent / توظيف الكفاءات | `/talent` | `/talent` | public | live |
| `buy-services` | Packaged services / الخدمات المُجهّزة | `/services` | `/services` | public | live |
| `build-solutions` | Solutions / الحلول | `/solutions` | `/solutions` | public | live |
| `assemble-teams` | Teams / الفِرق | `/teams` | `/teams` | public | live |
| `book-experts` | Expert consultations / استشارات الخبراء | `/experts` | `/experts` | public | live |
| `explainable-matching` | Explainable matching / المطابقة القابلة للتفسير | `/how-it-works` | `/discover/matches` | public | live |

### Deliver

| ID | Name | Overview | Direct (Login URL) | Access | Status |
|---|---|---|---|---|---|
| `project-delivery` | Project delivery / تسليم المشاريع | `/how-it-works` | `/login?redirect=%2Fclient%2Fprojects` | auth | live |
| `contracts` | Contracts / العقود | `/how-it-works` | `/login?redirect=%2Fcontracts` | auth | live |
| `messaging` | Messaging / المراسلة | `/how-it-works` | `/login?redirect=%2Fmessages` | auth | beta |

### Sell & grow

| ID | Name | Overview | Direct (Login URL) | Access | Status |
|---|---|---|---|---|---|
| `freelancer-workspace` | Freelancer workspace / مساحة عمل المستقل | `/for-freelancers` | `/login?redirect=%2Ffreelancer` | auth + role (freelancer) | live |
| `list-services` | Offer services / اعرض خدماتك | `/for-freelancers` | `/login?redirect=%2Ffreelancer%2Fservices` | auth + role | live |
| `freelancer-ai-agent` | Freelancer AI agent / وكيل المستقل الذكي | `/for-freelancers` | `/login?redirect=%2Ffreelancer%2Fai-agent` | auth + role | beta |
| `earnings-payouts` | Earnings & payouts / الأرباح والمدفوعات | `/for-freelancers` | `/login?redirect=%2Ffreelancer%2Fearnings` | auth + role | live |

### For organizations

| ID | Name | Overview | Direct (Login URL) | Access | Status |
|---|---|---|---|---|---|
| `business-workspace` | Business workspace / مساحة عمل الشركات | `/for-business` | `/login?redirect=%2Fbusiness` | auth + org | live |
| `vendors-procurement` | Vendors & procurement / المورّدون والمشتريات | `/for-business` | `/login?redirect=%2Fbusiness%2Fprocurement` | auth + org | live |
| `spend-analytics` | Spend analytics / تحليلات الإنفاق | `/for-business` | `/login?redirect=%2Fbusiness%2Fanalytics` | auth + org | live |
| `enterprise-workforce` | Enterprise workforce / القوى العاملة للمؤسسات | `/enterprise` | `/login?redirect=%2Fenterprise` | auth + org | beta |

### Money & trust

| ID | Name | Overview | Direct (Login URL) | Access | Status |
|---|---|---|---|---|---|
| `escrow-funding` | Escrow funding / التمويل عبر الضمان | `/trust` | `/login?redirect=%2Ffinance` | auth | live |
| `verification` | Verification / التوثيق | `/trust` | `/login?redirect=%2Fverification` | auth | live |
| `trust-center` | Trust & safety / الثقة والأمان | `/trust` | `/trust-center` | public | live |
| `disputes` | Disputes / النزاعات | `/trust` | `/login?redirect=%2Fclient%2Fdisputes` | auth | beta |

---

## Full-detail reference

Each entry below carries the short descriptions (EN + AR), audience, related features and limitations. Prepend the base URL to any path.

<details>
<summary>Expand all 26 features</summary>

- **`dalel-ai-guide` — Dalel — AI guide / دليل — المرشد الذكي** · _discover_ · everyone · **live**
  EN: Describe a goal in one sentence; Dalel turns it into a structured brief and shows the ways to deliver it.
  AR: صِف هدفك في جملة واحدة؛ يحوّله «دليل» إلى موجز منظّم ويعرض لك طرق تنفيذه.
  Overview `/dalel` · App `/dalel` · Related: ai-discovery, explainable-matching · _Limit: general questions public; personal/work answers need sign-in._

- **`ai-discovery` — AI discovery / الاكتشاف الذكي** · _discover_ · everyone · **live**
  EN: One problem, every way to solve it: compare talent, services, solutions and teams side by side.
  AR: مشكلة واحدة وكل طرق حلّها: قارن بين الكفاءات والخدمات والحلول والفِرق جنبًا إلى جنب.
  Overview `/explore` · App `/discover` · Related: dalel-ai-guide, unified-search.

- **`unified-search` — Unified search / البحث الموحّد** · _discover_ · everyone · **live**
  EN: Search talent, services, solutions and teams from one place with filters.
  AR: ابحث في الكفاءات والخدمات والحلول والفِرق من مكان واحد مع عوامل تصفية.
  Overview `/explore` · App `/search` · Related: ai-discovery, browse-categories.

- **`browse-categories` — Browse by category / التصفّح حسب التصنيف** · _discover_ · everyone · **live**
  EN: Explore the full catalogue organized by category and need.
  AR: استكشف الكتالوج الكامل مرتبًا حسب التصنيف والحاجة.
  Overview `/categories` · App `/categories` · Related: unified-search, hire-talent.

- **`hire-talent` — Hire talent / توظيف الكفاءات** · _hire_ · client, business, enterprise · **live**
  EN: Browse and hire verified freelancers and specialists, matched to your problem.
  AR: تصفّح ووظّف مستقلّين ومتخصصين موثّقين، مطابَقين لمشكلتك.
  Overview `/talent` · App `/talent` · Related: explainable-matching, buy-services, escrow-funding.

- **`buy-services` — Packaged services / الخدمات المُجهّزة** · _hire_ · client, business · **live**
  EN: Buy fixed-scope, fixed-price services with a clear deliverable.
  AR: اشترِ خدمات بنطاق وسعر ثابتين ومُخرج واضح.
  Overview `/services` · App `/services` · Related: hire-talent, build-solutions.

- **`build-solutions` — Solutions / الحلول** · _hire_ · client, business, enterprise · **live**
  EN: Multi-part outcomes composed of the roles, scope, timeline and price up front.
  AR: نتائج متعددة الأجزاء محدّدة الأدوار والنطاق والجدول والسعر مسبقًا.
  Overview `/solutions` · App `/solutions` · Related: assemble-teams, buy-services.

- **`assemble-teams` — Teams / الفِرق** · _hire_ · business, enterprise, client · **live**
  EN: Hire assembled squads that are ready to start as one unit.
  AR: وظّف فِرقًا مُجهّزة جاهزة للبدء كوحدة واحدة.
  Overview `/teams` · App `/teams` · Related: build-solutions, hire-talent.

- **`book-experts` — Expert consultations / استشارات الخبراء** · _hire_ · everyone · **live**
  EN: Book short advisory sessions with senior experts and get an outcome record.
  AR: احجز جلسات استشارية قصيرة مع كبار الخبراء واحصل على سجلّ نتيجة.
  Overview `/experts` · App `/experts` · Related: hire-talent, dalel-ai-guide.

- **`explainable-matching` — Explainable matching / المطابقة القابلة للتفسير** · _hire_ · client, business, enterprise · **live**
  EN: See why each provider is ranked — score, confidence, risk and the reasons behind the match.
  AR: اعرف سبب ترتيب كل مزوّد — الدرجة والثقة والمخاطرة والأسباب وراء المطابقة.
  Overview `/how-it-works` · App `/discover/matches` · Related: ai-discovery, hire-talent.

- **`project-delivery` — Project delivery / تسليم المشاريع** · _deliver_ · client, freelancer, business · **live** · 🔒 auth
  EN: Run projects with milestones, tasks, deliverables, QA and an activity trail.
  AR: أدِر المشاريع بالمراحل والمهام والمُخرجات وضبط الجودة وسجلّ النشاط.
  Overview `/how-it-works` · Login `/login?redirect=%2Fclient%2Fprojects` · Related: contracts, escrow-funding, disputes · _Limit: dashboard depends on role._

- **`contracts` — Contracts / العقود** · _deliver_ · all signed-in · **live** · 🔒 auth
  EN: Versioned, signed contract records tied to the work and its milestones.
  AR: سجلّات عقود موقّعة ومُصدَّرة بإصدارات، مرتبطة بالعمل ومراحله.
  Overview `/how-it-works` · Login `/login?redirect=%2Fcontracts` · Related: project-delivery, escrow-funding.

- **`messaging` — Messaging / المراسلة** · _deliver_ · everyone (signed-in) · **beta** · 🔒 auth
  EN: Keep conversations attached to the work in one place.
  AR: اجعل المحادثات مرتبطة بالعمل في مكان واحد.
  Overview `/how-it-works` · Login `/login?redirect=%2Fmessages` · Related: project-delivery · _Limit: tied to projects; dedicated real-time inbox maturing._

- **`freelancer-workspace` — Freelancer workspace / مساحة عمل المستقل** · _sell_ · freelancer · **live** · 🔒 auth + role
  EN: Run your freelance business: opportunities, proposals, clients, earnings and growth.
  AR: أدِر عملك المستقل: الفرص والعروض والعملاء والأرباح والنمو.
  Overview `/for-freelancers` · Login `/login?redirect=%2Ffreelancer` · Related: list-services, freelancer-ai-agent, earnings-payouts.

- **`list-services` — Offer services / اعرض خدماتك** · _sell_ · freelancer · **live** · 🔒 auth + role
  EN: Create and manage packaged services buyers can purchase directly.
  AR: أنشئ وأدِر خدمات مُجهّزة يمكن للمشترين شراؤها مباشرة.
  Overview `/for-freelancers` · Login `/login?redirect=%2Ffreelancer%2Fservices` · Related: freelancer-workspace, buy-services.

- **`freelancer-ai-agent` — Freelancer AI agent / وكيل المستقل الذكي** · _sell_ · freelancer · **beta** · 🔒 auth + role
  EN: Dalel ranks open opportunities against your profile and capacity, and drafts the next step.
  AR: يرتّب «دليل» الفرص المتاحة وفق ملفك وطاقتك، ويصيغ لك الخطوة التالية.
  Overview `/for-freelancers` · Login `/login?redirect=%2Ffreelancer%2Fai-agent` · Related: freelancer-workspace, dalel-ai-guide.

- **`earnings-payouts` — Earnings & payouts / الأرباح والمدفوعات** · _sell_ · freelancer · **live** · 🔒 auth + role
  EN: Track earnings, invoices and payouts in one finance view.
  AR: تابع الأرباح والفواتير والمدفوعات في عرض مالي واحد.
  Overview `/for-freelancers` · Login `/login?redirect=%2Ffreelancer%2Fearnings` · Related: freelancer-workspace, escrow-funding.

- **`business-workspace` — Business workspace / مساحة عمل الشركات** · _organization_ · business · **live** · 🔒 auth + org
  EN: Source talent and teams, route requests, approve work and track spend under one standard.
  AR: استقطب الكفاءات والفِرق، ووجّه الطلبات، واعتمد العمل، وتابع الإنفاق وفق معيار واحد.
  Overview `/for-business` · Login `/login?redirect=%2Fbusiness` · Related: vendors-procurement, spend-analytics, enterprise-workforce.

- **`vendors-procurement` — Vendors & procurement / المورّدون والمشتريات** · _organization_ · business, enterprise · **live** · 🔒 auth + org
  EN: Manage vendors, requests and procurement with approvals.
  AR: أدِر المورّدين والطلبات والمشتريات مع الاعتمادات.
  Overview `/for-business` · Login `/login?redirect=%2Fbusiness%2Fprocurement` · Related: business-workspace, spend-analytics.

- **`spend-analytics` — Spend analytics / تحليلات الإنفاق** · _organization_ · business, enterprise · **live** · 🔒 auth + org
  EN: See where spend is concentrated across projects, vendors and teams.
  AR: اعرف أين يتركّز الإنفاق عبر المشاريع والمورّدين والفِرق.
  Overview `/for-business` · Login `/login?redirect=%2Fbusiness%2Fanalytics` · Related: business-workspace, vendors-procurement.

- **`enterprise-workforce` — Enterprise workforce / القوى العاملة للمؤسسات** · _organization_ · enterprise · **beta** · 🔒 auth + org
  EN: Blended workforce, private talent pools, compliance, SSO/SCIM and spend governance.
  AR: قوى عاملة مدمجة، ومجمّعات كفاءات خاصة، وامتثال، وSSO/SCIM، وحوكمة إنفاق.
  Overview `/enterprise` · Login `/login?redirect=%2Fenterprise` · Related: business-workspace, vendors-procurement · _Limit: SSO/SCIM/compliance depth varies._

- **`escrow-funding` — Escrow funding / التمويل عبر الضمان** · _trust_ · everyone (signed-in) · **live** · 🔒 auth
  EN: Money is held before work starts and released only against accepted work.
  AR: تُحتجز الأموال قبل بدء العمل ولا تُصرف إلا مقابل عمل مقبول.
  Overview `/trust` · Login `/login?redirect=%2Ffinance` · Related: contracts, verification, disputes · _Limit: mock gateway by default; Stripe env-gated._

- **`verification` — Verification / التوثيق** · _trust_ · everyone (signed-in) · **live** · 🔒 auth
  EN: Identity, business and enterprise verification tiers you can see before you commit.
  AR: مستويات توثيق للهوية والأعمال والمؤسسات تراها قبل أن تلتزم.
  Overview `/trust` · Login `/login?redirect=%2Fverification` · Related: escrow-funding, trust-center.

- **`trust-center` — Trust & safety / الثقة والأمان** · _trust_ · everyone · **live**
  EN: How verification, escrow and dispute resolution protect every engagement.
  AR: كيف يحمي التوثيق والضمان وتسوية النزاعات كل تعاقد.
  Overview `/trust` · App `/trust-center` · Related: verification, escrow-funding, disputes.

- **`disputes` — Disputes / النزاعات** · _trust_ · client, freelancer, business · **beta** · 🔒 auth
  EN: Raise and resolve disputes with a clear, evidence-based process.
  AR: ارفع النزاعات وحُلّها عبر عملية واضحة قائمة على الأدلة.
  Overview `/trust` · Login `/login?redirect=%2Fclient%2Fdisputes` · Related: trust-center, contracts · _Limit: workflow depth maturing._

</details>

---

## How the Master site should link protected destinations

1. For a `public` feature → link the **App URL** directly (or the **Overview URL** for a marketing card).
2. For an `auth` / `auth+role` / `auth+org` feature → link the **Login URL** (`/login?redirect=<encoded path>`).
   - The user signs in on this platform (no shared SSO assumed).
   - On success, the platform validates the `redirect` (internal-only) and returns the user to the feature.
   - If the user lacks the required role/org, the platform shows its own in-app permission state — the link is still safe to publish.
3. Always URL-encode the redirect path. Never append tokens, emails, or any user data.
4. If/when shared SSO is introduced between the Master site and this platform, the same Login URLs continue to work; only the authentication step behind them changes.

---

## Verification status

- **Build:** `vite build` (production, `node-server` preset) — **passing**.
- **Type-check:** `tsc --noEmit` — **passing (0 errors)**.
- **Route existence:** every `overviewUrl` and `appUrl` was checked against `src/routes/*` — **all resolve**.
- **Browser click-through / live HTTPS / post-login return:** **not executed in this environment.** Recommended before go-live on the Master site. The base URL (`baseUrlVerified: false` in the JSON) in particular should be confirmed live.
