/**
 * Source-string translation dictionary (English → Arabic).
 *
 * Rationale: the app has ~176 routes with mostly hardcoded English. Rewiring every string to a
 * typed key is impractical, so alongside the typed `t(key)` system (messages.ts) we translate by
 * the English source text itself via `tr("English text")`. When locale === "ar" and a phrase
 * exists here, its Arabic is returned; otherwise the original English is returned (safe fallback).
 *
 * Guidelines:
 * - Natural, professional Arabic for the real target users (not literal machine translation).
 * - Keep established technical/product terms in English where that reads more natural
 *   (e.g. "API", "SaaS", "MVP", brand names) — done intentionally and consistently.
 * - Keys are the EXACT English string as it appears in the UI (trim/normalize whitespace).
 */

export const phrasesAr: Record<string, string> = {
  // ── Brand / global ──────────────────────────────────────────────────────
  "USAM": "أُسام",
  "Problem in. Verified outcome out.": "ابدأ بالمشكلة واحصل على نتيجة موثقة.",

  // ── Marketing nav / mega-menu ─────────────────────────────────────────────
  "Explore": "استكشف",
  "For Business": "للشركات",
  "Solutions": "الحلول",
  "Talent": "الكفاءات",
  "Services": "الخدمات",
  "Teams": "الفِرق",
  "Experts": "الخبراء",
  "Outcomes": "النتائج",
  "Resources": "الموارد",
  "Pricing": "الأسعار",
  "Enterprise": "المؤسسات",
  "Coaching": "الإرشاد",
  "Consultation": "الاستشارة",
  "Sign in": "تسجيل الدخول",
  "Log in": "تسجيل الدخول",
  "Login": "تسجيل الدخول",
  "Sign up": "إنشاء حساب",
  "Get started": "ابدأ الآن",
  "Describe your problem": "اشرح مشكلتك",
  "Not specified yet": "لم يُحدد بعد",
  "Estimated confidence": "درجة الثقة التقديرية",
  "Low-confidence estimate: add the skills and budget to refine it":
    "تقدير منخفض الثقة: أضف المهارات والميزانية لتحسينه",
  "Low": "منخفضة",
  "Medium": "متوسطة",
  "High": "عالية",
  "weeks": "أسابيع",
  "currency not stated": "العملة غير مذكورة",
  "about": "حوالي",
  "AI confidence": "ثقة الذكاء الاصطناعي",
  "EGP": "جنيه مصري",
  "USD": "دولار أمريكي",
  "EUR": "يورو",
  "SAR": "ريال سعودي",
  "AED": "درهم إماراتي",
  "Ways to solve a problem": "طرق حل المشكلة",
  "Search everything": "ابحث في كل شيء",
  "One search across every way of working": "بحث واحد يشمل كل طرق العمل",
  "Freelancers, specialists and experts": "مستقلون ومتخصصون وخبراء",
  "Packaged, scoped and priced": "مُجهّزة ومحددة النطاق والسعر",
  "Outcome-based delivery programs": "برامج تسليم قائمة على النتائج",
  "Bigger capacity": "قدرة أكبر",
  "Assembled squads with real capacity": "فِرق جاهزة بقدرة تنفيذية حقيقية",
  "Senior advisory and diagnosis": "استشارات وتشخيص من كبار الخبراء",
  "Book a 45-minute diagnosis": "احجز جلسة تشخيص مدتها ٤٥ دقيقة",
  "Not sure what you need?": "غير متأكد مما تحتاجه؟",
  "Describe the problem in plain language. AI discovery routes it to the right way to solve it.":
    "اشرح مشكلتك بلغة بسيطة، وسيوجّهها الذكاء الاصطناعي إلى الطريقة الأنسب لحلها.",
  "Start AI discovery": "ابدأ التحليل الذكي",

  // ── Hero / landing ─────────────────────────────────────────────────────────
  "AI outcome platform": "منصة النتائج بالذكاء الاصطناعي",
  "Start with the problem, not the job post.": "ابدأ بالمشكلة، لا بإعلان الوظيفة.",
  "What are you trying to achieve?": "ما الذي تسعى إلى تحقيقه؟",
  "Explore the system": "استكشف النظام",
  "One continuous journey": "رحلة واحدة متصلة",
  "Freelance Smarter with USAM": "اعمل بذكاء أكبر مع أُسام",
  "Hire experts or offer your skills on USAM.": "وظّف الخبراء أو اعرض مهاراتك على أُسام.",
  "Hire Talent": "وظّف كفاءات",
  "I'm a Talent": "أنا كفاءة",
  "Find Jobs": "ابحث عن أعمال",
  "Find Freelancers": "ابحث عن مستقلين",
  "Post Job": "أضف مشروعًا",
  "Trusted by 12800+ users worldwide": "موثوق من أكثر من ١٢٨٠٠ مستخدم حول العالم",
  "Problem intake": "استلام المشكلة",
  "Problem Intake": "استلام المشكلة",
  "live": "مباشر",

  // ── Common actions / labels ────────────────────────────────────────────────
  "Search": "بحث",
  "Try again": "إعادة المحاولة",
  "Retry": "إعادة المحاولة",
  "Loading": "جارٍ التحميل",
  "Loading…": "جارٍ التحميل…",
  "View all": "عرض الكل",
  "View details": "عرض التفاصيل",
  "View": "عرض",
  "Notifications": "الإشعارات",
  "Theme": "المظهر",
  "Language": "اللغة",
  "Continue": "متابعة",
  "Cancel": "إلغاء",
  "Save": "حفظ",
  "Save changes": "حفظ التغييرات",
  "Submit": "إرسال",
  "Send": "إرسال",
  "Next": "التالي",
  "Back": "رجوع",
  "Close": "إغلاق",
  "Confirm": "تأكيد",
  "Delete": "حذف",
  "Edit": "تعديل",
  "Apply": "تطبيق",
  "Clear": "مسح",
  "Filter": "تصفية",
  "Filters": "عوامل التصفية",
  "Sort": "ترتيب",
  "All": "الكل",
  "Learn more": "اعرف المزيد",
  "Read more": "اقرأ المزيد",
  "See more": "عرض المزيد",
  "Get in touch": "تواصل معنا",
  "Contact us": "اتصل بنا",
  "Sign out": "تسجيل الخروج",
  "Settings": "الإعدادات",
  "Profile": "الملف الشخصي",
  "Dashboard": "لوحة التحكم",
  "Overview": "نظرة عامة",
  "Home": "الرئيسية",

  // ── Workspace / nav ─────────────────────────────────────────────────────────
  "Projects": "المشاريع",
  "Contracts": "العقود",
  "Finance": "المالية",
  "Messages": "الرسائل",
  "Calendar": "التقويم",
  "Documents": "المستندات",
  "Trust & verification": "الثقة والتوثيق",
  "Support": "الدعم",
  "AI assistant": "المساعد الذكي",
  "Clients": "العملاء",
  "Leads": "العملاء المحتملون",
  "Invoices": "الفواتير",
  "Payments": "المدفوعات",
  "Payouts": "المدفوعات الصادرة",
  "Earnings": "الأرباح",
  "Analytics": "التحليلات",
  "Reputation": "السمعة",
  "Portfolio": "معرض الأعمال",
  "Skills": "المهارات",
  "Availability": "التوفّر",
  "Opportunities": "الفرص",
  "Proposals": "العروض",
  "Reviews": "التقييمات",

  // ── States ─────────────────────────────────────────────────────────────────
  "Nothing here yet": "لا يوجد شيء بعد",
  "When there is activity, it will appear here.": "سيظهر المحتوى هنا عند توفره.",
  "Something went wrong": "حدث خطأ ما",
  "We couldn't load this section.": "تعذّر تحميل هذا القسم.",
  "Permission denied": "لا توجد صلاحية",
  "Your role doesn't have access to this area.": "دورك الحالي لا يملك صلاحية الوصول إلى هذا القسم.",
  "Not found": "غير موجود",
  "This resource no longer exists.": "لم يعد هذا العنصر متاحًا.",
  "You're offline": "أنت غير متصل بالإنترنت",
  "Check your connection and retry.": "تحقق من اتصالك ثم أعد المحاولة.",

  // ── Auth / forms ─────────────────────────────────────────────────────────────
  "Email": "البريد الإلكتروني",
  "Password": "كلمة المرور",
  "Confirm password": "تأكيد كلمة المرور",
  "Forgot password?": "نسيت كلمة المرور؟",
  "Remember me": "تذكّرني",
  "First name": "الاسم الأول",
  "Last name": "اسم العائلة",
  "Full name": "الاسم الكامل",
  "Country": "الدولة",
  "Create account": "إنشاء حساب",
  "Already have an account?": "لديك حساب بالفعل؟",
  "Don't have an account?": "ليس لديك حساب؟",
  "Welcome back": "مرحبًا بعودتك",
  "English": "الإنجليزية",
  "Arabic": "العربية",

  // ── Mega navigation (src/navigation/mega-nav.ts) ───────────────────────────
  "Dalel": "دليل",
  "Categories": "التصنيفات",
  "By need": "حسب الحاجة",
  "By type": "حسب النوع",
  "By problem": "حسب المشكلة",
  "By business stage": "حسب مرحلة العمل",
  "Build something": "ابنِ شيئًا",
  "New product, site or platform": "منتج أو موقع أو منصة جديدة",
  "Fix something": "أصلِح شيئًا",
  "Broken, slow or unreliable systems": "أنظمة معطلة أو بطيئة أو غير موثوقة",
  "Grow something": "طوّر نموّك",
  "More customers, revenue or reach": "المزيد من العملاء والإيرادات والانتشار",
  "Automate something": "أتمتة عمل ما",
  "Cut manual work out of operations": "تقليل العمل اليدوي في عملياتك",
  "Design something": "صمّم شيئًا",
  "Brand, product and interface work": "أعمال الهوية والمنتج والواجهات",
  "Launch something": "أطلِق شيئًا",
  "Go to market with a working plan": "انطلق إلى السوق بخطة عملية",
  "Individual specialists you hire directly": "متخصصون أفراد توظّفهم مباشرة",
  "Packaged work with a fixed scope and price": "أعمال مُجهّزة بنطاق وسعر ثابتين",
  "Multi-part outcomes with a delivery plan": "نتائج متعددة الأجزاء بخطة تسليم",
  "Assembled squads ready to start": "فِرق جاهزة للبدء فورًا",
  "Short advisory sessions with senior people": "جلسات استشارية قصيرة مع كبار الخبراء",
  "Browse the full catalogue": "تصفّح الكتالوج الكامل",
  "Start from the problem": "ابدأ من المشكلة",
  "Describe the outcome, not the job title": "صِف النتيجة، لا المسمى الوظيفي",
  "One sentence is enough. We route it to the delivery shape that actually fits.":
    "جملة واحدة تكفي. نوجّهها إلى نموذج التسليم الأنسب لها.",
  "Open discovery": "افتح التحليل الذكي",
  "Build": "بناء",
  "Ship something new end to end": "أطلِق شيئًا جديدًا من البداية إلى النهاية",
  "Transform": "تحوّل",
  "Modernise how the business runs": "طوّر طريقة عمل مؤسستك",
  "Scale": "توسّع",
  "Handle more demand without breaking": "استوعب طلبًا أكبر دون تعثّر",
  "Optimise": "تحسين",
  "Improve what already exists": "حسّن ما هو قائم بالفعل",
  "Research": "بحث",
  "Understand before committing": "افهم قبل الالتزام",
  "Develop": "تطوير",
  "Engineering delivery with accountability": "تنفيذ هندسي مع مساءلة واضحة",
  "Startup": "شركة ناشئة",
  "Move fast with a small trusted squad": "تحرّك بسرعة مع فريق صغير موثوق",
  "SME": "منشأة صغيرة ومتوسطة",
  "Delivery capacity without permanent headcount": "قدرة تنفيذية دون توظيف دائم",
  "Growing business": "عمل متنامٍ",
  "Repeatable delivery and vendor control": "تسليم متكرر وتحكم في المورّدين",
  "Workforce, procurement and compliance": "القوى العاملة والمشتريات والامتثال",
  "Outcome work": "العمل القائم على النتائج",
  "A solution is more than a service": "الحل أكبر من مجرد خدمة",
  "Scope, team, timeline, price and the outcome it is accountable for — visible before you commit.":
    "النطاق والفريق والجدول الزمني والسعر والنتيجة المسؤول عنها — كلها واضحة قبل أن تلتزم.",
  "Browse solutions": "تصفّح الحلول",
  "Ask Dalel": "اسأل دليل",
  "Describe a goal and get a route to it": "صِف هدفك واحصل على مسار لتحقيقه",
  "Find talent": "ابحث عن كفاءات",
  "The right person for the work": "الشخص المناسب للعمل",
  "Find a service": "ابحث عن خدمة",
  "Packaged work that matches the goal": "أعمال مُجهّزة تناسب هدفك",
  "Go deeper": "تعمّق أكثر",
  "Build a solution": "ابنِ حلًّا",
  "Compose a multi-part delivery plan": "كوّن خطة تسليم متعددة الأجزاء",
  "Understand USAM": "افهم أُسام",
  "How the platform actually works": "كيف تعمل المنصة فعليًا",
  "Get help": "احصل على مساعدة",
  "Answers, guides and support": "إجابات وأدلة ودعم",
  "Your AI guide": "دليلك الذكي",
  "Dalel turns a sentence into a plan": "يحوّل «دليل» جملةً واحدة إلى خطة",
  "Understanding, scope, options, price, timeline and the next step — with its reasoning shown.":
    "الفهم والنطاق والخيارات والسعر والجدول الزمني والخطوة التالية — مع عرض المنطق وراءها.",
  "Open Dalel": "افتح دليل",
  "Learn": "تعلّم",
  "How USAM works": "كيف تعمل أُسام",
  "Problem to verified outcome": "من المشكلة إلى نتيجة موثقة",
  "Case studies": "دراسات الحالة",
  "Real delivery, real numbers": "تسليم حقيقي وأرقام حقيقية",
  "Blog": "المدوّنة",
  "Notes on work and AI": "ملاحظات حول العمل والذكاء الاصطناعي",
  "Help centre": "مركز المساعدة",
  "Guides and answers": "أدلة وإجابات",
  "Trust & safety": "الثقة والأمان",
  "Verification, escrow and disputes": "التوثيق والضمان وتسوية النزاعات",
  "One search across the platform": "بحث واحد عبر المنصة بالكامل",
  "Search the platform": "ابحث في المنصة",
  "Go to dashboard": "اذهب إلى لوحة التحكم",
  "Workspace": "مساحة العمل",
  "Security center": "مركز الأمان",
  "Guest": "زائر",
  "Not signed in": "لم تسجّل الدخول",
  "Account menu": "قائمة الحساب",
  "Open menu": "افتح القائمة",

  // ── Landing page (src/routes/index.tsx) ────────────────────────────────────
  "Skip to content": "تخطَّ إلى المحتوى",
  "Say it in one sentence. Dalel finds the right way to get it done.":
    "قُلها في جملة واحدة، وسيجد «دليل» الطريقة الأنسب لإنجازها.",
  "e.g. I need to launch an ecommerce store before Ramadan":
    "مثال: أحتاج إطلاق متجر إلكتروني قبل رمضان",
  "Attach a file": "إرفاق ملف",
  "Speak instead": "التحدث بدلًا من الكتابة",
  "Start with a problem": "ابدأ بمشكلة",
  "Explore talent": "استكشف الكفاءات",
  "Guided by Dalel": "بإرشاد من «دليل»",
  "6 days": "٦ أيام",
  "median time from problem to funded plan": "الوقت الوسيط من المشكلة إلى خطة مموّلة",
  "94%": "٩٤٪",
  "of milestones accepted on first review": "من المراحل تُقبل من المراجعة الأولى",
  "38": "٣٨",
  "countries with verified providers": "دولة بها مزوّدون موثّقون",
  "The new way to get work done": "الطريقة الجديدة لإنجاز العمل",
  "You bring the problem. The platform brings the shape.":
    "أنت تقدّم المشكلة، والمنصة تحدّد الشكل المناسب لحلها.",
  "No job post. No spec. No guessing which category you belong in.":
    "بلا إعلان وظيفة، بلا مواصفات، وبلا تخمين للفئة التي تنتمي إليها.",
  "See how it works": "شاهد كيف تعمل",
  "Describe the problem": "صِف المشكلة",
  "Plain language. No job post, no spec required.": "لغة بسيطة. بلا إعلان وظيفة أو مواصفات.",
  "AI discovery": "التحليل الذكي",
  "Clarifying questions until the goal is unambiguous.": "أسئلة توضيحية حتى يصبح الهدف واضحًا تمامًا.",
  "Scope & price": "النطاق والسعر",
  "Deliverables, milestones and a price band you approve.":
    "المخرجات والمراحل ونطاق سعري توافق عليه.",
  "Provider or team": "مزوّد أو فريق",
  "Matched providers with explained reasoning.": "مزوّدون مطابقون مع شرح لأسباب الترشيح.",
  "Contract & funding": "العقد والتمويل",
  "Milestones funded into escrow before work starts.": "تمويل المراحل في الضمان قبل بدء العمل.",
  "Execution & QA": "التنفيذ وضبط الجودة",
  "AI monitoring flags slippage before it costs you.":
    "مراقبة ذكية تنبّهك للتأخير قبل أن يكلّفك.",
  "Verified outcome": "نتيجة موثقة",
  "Acceptance, proof of work and reputation.": "القبول وإثبات العمل والسمعة.",
  "Choose how you want to work": "اختر طريقة عملك",
  "Five ways. Dalel picks, you decide.": "خمس طرق. يرشّح «دليل» وأنت تقرّر.",
  "Hire an expert": "وظّف خبيرًا",
  "One accountable specialist, matched to the shape of your problem.":
    "متخصص واحد مسؤول، مطابق لطبيعة مشكلتك.",
  "Buy a service": "اشترِ خدمة",
  "A fixed, scoped, pre-priced package that ships on a known date.":
    "باقة ثابتة محددة النطاق ومسعّرة مسبقًا تُسلَّم في موعد معروف.",
  "Build a team": "كوّن فريقًا",
  "Compose a squad with the exact roles the outcome demands.":
    "شكّل فريقًا بالأدوار التي تتطلبها النتيجة تمامًا.",
  "Book a consultation": "احجز استشارة",
  "45 minutes of senior diagnosis before you commit a budget.":
    "٤٥ دقيقة من التشخيص المتخصص قبل أن تلتزم بميزانية.",
  "Let us manage it": "دعنا ندير الأمر",
  "A managed outcome: we own scope, delivery, QA and verification.":
    "نتيجة مُدارة: نتولى النطاق والتسليم وضبط الجودة والتوثيق.",
  "An AI guide that answers “what should I actually do?”":
    "دليل ذكي يجيب عن سؤال: «ما الذي ينبغي عليّ فعله فعلًا؟»",
  "It reads the goal, asks the few things that matter, and comes back with the delivery shape, the budget band, the timeline — and why.":
    "يقرأ الهدف، ويسأل عن الأمور المهمة القليلة، ثم يعود بشكل التسليم ونطاق الميزانية والجدول الزمني — مع الأسباب.",
  "Meet Dalel": "تعرّف على «دليل»",
  "Try it on my problem": "جرّبه على مشكلتي",
  "Understands": "يفهم",
  "“Launch an ecommerce store before Ramadan.”": "«أطلِق متجرًا إلكترونيًا قبل رمضان.»",
  "Clarifies": "يوضّح",
  "Catalogue size? Payments? Who runs it after launch?":
    "حجم الكتالوج؟ المدفوعات؟ من يديره بعد الإطلاق؟",
  "Recommends": "يوصي",
  "E-commerce Launch solution · 6 weeks · $18k–24k": "حل إطلاق متجر إلكتروني · ٦ أسابيع · ١٨–٢٤ ألف دولار",
  "Explains": "يشرح",
  "Why this shape beats hiring three freelancers separately.":
    "لماذا يتفوّق هذا الشكل على توظيف ثلاثة مستقلين بشكل منفصل.",
  "Proof of work": "إثبات العمل",
  "Real work, evidenced.": "عمل حقيقي، موثّق بالأدلة.",
  "Every accepted milestone files a record you can show anyone — including finance.":
    "كل مرحلة مقبولة تُنشئ سجلًا يمكنك عرضه على أي جهة — بما في ذلك الإدارة المالية.",
  "All outcomes": "كل النتائج",
  "People with proof behind them.": "أشخاص لديهم إثباتات تدعمهم.",
  "See all talent": "عرض كل الكفاءات",
  "Packaged work, priced before you commit.": "أعمال مُجهّزة ومسعّرة قبل أن تلتزم.",
  "Browse services": "تصفّح الخدمات",
  "Bigger problems, one accountable programme.": "مشكلات أكبر ببرنامج واحد مسؤول.",
  "See solutions": "عرض الحلول",
  "Squads composed around one outcome.": "فِرق مُشكّلة حول نتيجة واحدة.",
  "See teams": "عرض الفِرق",
  "For freelancers": "للمستقلين",
  "Run the business, not just the work.": "أدِر عملك بالكامل، لا مجرد المهام.",
  "Matched on the problem you solve. Contracts, milestones and payouts in one place.":
    "مطابقة على أساس المشكلة التي تحلّها. العقود والمراحل والمدفوعات في مكان واحد.",
  "For business": "للشركات",
  "Problem in, verified outcome out.": "أدخِل المشكلة، واحصل على نتيجة موثقة.",
  "Budgets, approvals and delivery under one standard your finance team accepts.":
    "الميزانيات والموافقات والتسليم وفق معيار واحد يقبله فريقك المالي.",
  "For enterprise": "للمؤسسات",
  "Workforce, vendors and procurement, unified.": "القوى العاملة والمورّدون والمشتريات في منظومة موحّدة.",
  "Blended capacity, private talent pools, compliance and spend analytics.":
    "قدرة مدمجة ومجمّعات كفاءات خاصة وامتثال وتحليلات إنفاق.",
  "Trust & quality": "الثقة والجودة",
  "Protection that runs quietly.": "حماية تعمل بهدوء.",
  "Verified providers": "مزوّدون موثّقون",
  "Identity, business and enterprise verification tiers.": "مستويات توثيق للهوية والأعمال والمؤسسات.",
  "Funded milestones": "مراحل ممولة",
  "Money is held before work begins, released on acceptance.":
    "تُحتجز الأموال قبل بدء العمل وتُصرف عند القبول.",
  "Structured QA": "ضبط جودة منظّم",
  "Review gates before anything reaches you for sign-off.":
    "بوابات مراجعة قبل أن يصلك أي شيء للاعتماد.",
  "Evidence, not adjectives": "أدلة لا أوصاف",
  "Reviews weighted by verified delivery.": "تقييمات مرجّحة حسب التسليم الموثّق.",
  "Example case studies.": "دراسات حالة توضيحية.",
  "Example": "مثال توضيحي",
  "Example: a wholesale brand launches a direct-to-consumer store": "مثال: علامة جملة تطلق متجرًا مباشرًا للمستهلك",
  "Example: a logistics team shortens first-response time": "مثال: فريق لوجستي يقصّر زمن الرد الأول",
  "Example: a SaaS team finds the real activation blocker": "مثال: فريق SaaS يكتشف عائق التفعيل الحقيقي",
  "Example only. A real case study shows the delivered result and the evidence behind it.": "مثال فقط. تعرض دراسة الحالة الحقيقية النتيجة المسلّمة والدليل عليها.",
  "Example only. A real case study shows the measured change and how it was verified.": "مثال فقط. تعرض دراسة الحالة الحقيقية التغيّر المقاس وكيف جرى التحقق منه.",
  "Example only. A real case study shows the verified cohort result.": "مثال فقط. تعرض دراسة الحالة الحقيقية نتيجة الفوج الموثقة.",
  "Example, no figures": "مثال بلا أرقام",
  "All case studies": "كل دراسات الحالة",
  "What are you trying to solve?": "ما الذي تحاول حلّه؟",
  "One sentence is enough to start. Nothing is committed until you approve it.":
    "جملة واحدة تكفي للبدء. لا شيء يُلتزم به حتى توافق عليه.",
  "Explore the platform": "استكشف المنصة",

  // ── Auth shell / login / register ──────────────────────────────────────────
  "Problems in. Verified outcomes out.": "ابدأ بمشكلاتك واحصل على نتائج موثّقة.",
  "One account covers hiring talent, buying services, assembling teams and running managed outcomes — with the same protection behind each of them.":
    "حساب واحد يغطّي توظيف الكفاءات وشراء الخدمات وتكوين الفِرق وإدارة النتائج — بالحماية نفسها خلف كل منها.",
  "Escrowed funding released only against accepted work":
    "تمويل مضمون لا يُصرف إلا مقابل عمل مقبول",
  "Verified identities, skills and companies": "هويات ومهارات وشركات موثّقة",
  "Every outcome ends with a proof-of-work record": "كل نتيجة تنتهي بسجلّ يثبت إنجاز العمل",
  "Demo environment — all data is mocked.": "بيئة تجريبية — جميع البيانات وهمية.",
  "Your payment is being confirmed. The project is funded once it clears.":
    "جارٍ تأكيد دفعتك. يتم تمويل المشروع بمجرد اكتمال الدفع.",
  "Sign in to pick up your problems, contracts and outcomes.":
    "سجّل الدخول لمتابعة مشكلاتك وعقودك ونتائجك.",
  "New here?": "جديد هنا؟",
  "Create an account": "إنشاء حساب",
  "Keep me signed in": "أبقِني مسجّلًا للدخول",
  "Your previous session expired for security. Sign in again to continue where you left off.":
    "انتهت جلستك السابقة لأسباب أمنية. سجّل الدخول مجددًا لمتابعة عملك من حيث توقفت.",
  "you@company.com": "you@company.com",
  "Demo hints: any email works. Use password": "تلميحات تجريبية: أي بريد يعمل. استخدم كلمة المرور",
  "for invalid credentials, an email starting with": "لبيانات دخول غير صحيحة، أو بريدًا يبدأ بـ",
  "for the rate-limit state, or": "لحالة تجاوز الحد، أو",
  "to land in onboarding.": "للانتقال إلى الإعداد الأولي.",

  // register
  "What are you here to do?": "ما الذي تريد إنجازه هنا؟",
  "This sets up your workspace, your matching and what you see first. You can add another workspace later.":
    "هذا يهيّئ مساحة عملك ومطابقتك وما تراه أولًا. يمكنك إضافة مساحة عمل أخرى لاحقًا.",
  "Create your account": "أنشئ حسابك",
  "Setting you up for": "نُهيّئ حسابك من أجل",
  "Change what you're here to do": "غيّر ما تريد إنجازه هنا",
  "Work email": "بريد العمل",
  "Select country": "اختر الدولة",
  "I agree to the": "أوافق على",
  "terms of service": "شروط الخدمة",
  "and": "و",
  "privacy notice": "إشعار الخصوصية",
  "Sign up with Google": "إنشاء حساب عبر Google",
  "Demo hint: an email ending in": "تلميح تجريبي: بريد ينتهي بـ",
  "shows the “already registered” state.": "يُظهر حالة «مسجّل بالفعل».",

  // form-parts
  "Password strength": "قوة كلمة المرور",
  "Weak": "ضعيفة",
  "Fair": "متوسطة",
  "Strong": "قوية",
  "Excellent": "ممتازة",
  "Too short": "قصيرة جدًا",
  "Too many attempts": "محاولات كثيرة جدًا",
  "We couldn't sign you in": "تعذّر تسجيل دخولك",
  "You appear to be offline": "يبدو أنك غير متصل بالإنترنت",
  "Account already exists": "الحساب موجود بالفعل",
  "or": "أو",

  // footer
  "Marketplace": "السوق",
  "Who it's for": "لمن هذه المنصة",
  "Company": "الشركة",
  "Legal": "الشؤون القانونية",
  "For clients": "للعملاء",
  "Status": "الحالة",
  "About": "من نحن",
  "Contact": "تواصل معنا",
  "Terms": "الشروط",
  "Terms of Service": "شروط الخدمة",
  "Privacy Notice": "إشعار الخصوصية",
  "Optional": "اختياري",
  "Privacy": "الخصوصية",
  "Cookies": "ملفات تعريف الارتباط",
  "Problem-first work. Describe the outcome you need — we route it to the right way to solve it, and prove it was delivered.":
    "العمل يبدأ من المشكلة. صِف النتيجة التي تريدها — نوجّهها إلى الطريقة الأنسب لحلّها، ونثبت أنها أُنجزت.",
  "All rights reserved.": "جميع الحقوق محفوظة.",
  "Currency": "العملة",

  // ── Features catalogue / discovery hub ─────────────────────────────────────
  "All features": "كل الميزات",
  "Every capability, by goal": "كل الإمكانات، حسب الهدف",
  "Platform features": "ميزات المنصة",
  "Features": "الميزات",
  "Everything USAM Freelancing can do": "كل ما تستطيع منصة أُسام للعمل الحر فعله",
  "Grouped by what you're trying to achieve. Open any feature directly — or learn how it works first.":
    "مُرتّبة حسب ما تحاول تحقيقه. افتح أي ميزة مباشرة — أو تعرّف على طريقة عملها أولًا.",
  "Not sure where to start?": "لست متأكدًا من أين تبدأ؟",
  "Describe your goal in one sentence and let Dalel route it to the right way to get it done.":
    "صِف هدفك في جملة واحدة ودع «دليل» يوجّهه إلى الطريقة الأنسب لإنجازه.",
  "Open": "افتح",
  "Coming soon": "قريبًا",
  "Beta": "تجريبي",
  "Planned": "مُخطّط له",
  "Unavailable": "غير متاح",

  // ── Explore page ───────────────────────────────────────────────────────────
  "Describe what you need to get done.": "صِف ما تحتاج إنجازه.",
  "No job post, no spec. Tell us the problem and the platform routes it to the delivery shape that fits — an expert, a service, a squad or a managed outcome.":
    "لا إعلان وظيفة ولا مواصفات. أخبرنا بالمشكلة وتوجّهها المنصة إلى نموذج التسليم الأنسب — خبير أو خدمة أو فريق أو نتيجة مُدارة.",
  "Browse by category": "التصفّح حسب التصنيف",
  "See all features": "اطّلع على كل الميزات",
  "Explore all features": "استكشف كل الميزات",

  // Feature registry notes (translated for AR UI)
  "General questions are open to everyone; questions about your own work require sign-in.":
    "الأسئلة العامة متاحة للجميع؛ أما الأسئلة عن عملك الخاص فتتطلب تسجيل الدخول.",
  "The exact dashboard depends on your role (client, freelancer, business, enterprise).":
    "تعتمد اللوحة الدقيقة على دورك (عميل، مستقل، شركة، مؤسسة).",
  "Messaging is tied to projects; a dedicated real-time inbox is still maturing.":
    "المراسلة مرتبطة بالمشاريع؛ وصندوق وارد لحظي مخصّص لا يزال قيد التطوير.",
  "Enterprise controls (SSO, SCIM, compliance) vary in depth; confirm readiness per account.":
    "تتفاوت أدوات المؤسسات (SSO وSCIM والامتثال) في عمقها؛ تحقق من الجاهزية لكل حساب.",

  // ── Cookie consent (CMP) ───────────────────────────────────────────────────
  "Your privacy choices": "خيارات الخصوصية",
  "Necessary cookies keep USAM working and secure. Optional analytics and marketing cookies stay off unless you accept them.":
    "ملفات تعريف الارتباط الضرورية تشغّل USAM وتحميها. أما ملفات التحليلات والتسويق الاختيارية فتبقى مغلقة ما لم توافق عليها.",
  "Accept optional cookies": "قبول الملفات الاختيارية",
  "Reject optional cookies": "رفض الملفات الاختيارية",
  "Manage preferences": "إدارة التفضيلات",
  "Cookie Policy": "سياسة ملفات الارتباط",
  "Cookie Settings": "إعدادات ملفات الارتباط",
  "Cookie preferences": "تفضيلات ملفات الارتباط",
  "Choose which optional technologies USAM may use. Strictly necessary technologies are always on because the service cannot run without them.":
    "اختر التقنيات الاختيارية التي قد تستخدمها USAM. التقنيات الضرورية تعمل دائمًا لأن الخدمة لا تعمل بدونها.",
  "Strictly necessary": "ضرورية تمامًا",
  "Required for core platform operation, authentication, security and essential service functions. These cannot be disabled.":
    "ضرورية لتشغيل المنصة والمصادقة والأمان والوظائف الأساسية. لا يمكن تعطيلها.",
  "Functional": "وظيفية",
  "Marketing": "تسويق",
  "Helps remember your choices and provide enhanced features. Availability depends on the technologies USAM currently uses.":
    "تساعد في تذكّر اختياراتك وتوفير ميزات محسّنة. يعتمد توفرها على التقنيات المستخدمة حاليًا في USAM.",
  "Helps us understand how USAM is used and improve the product. These stay off until you allow them.":
    "تساعدنا على فهم كيفية استخدام USAM وتحسين المنتج. تبقى متوقفة حتى تسمح بها.",
  "Used to measure or personalize marketing where USAM enables such technologies. These remain optional.":
    "تُستخدم لقياس أو تخصيص التسويق عند تفعيل USAM لهذه التقنيات. وتبقى اختيارية.",
  "Save preferences": "حفظ التفضيلات",

  // ── Signup legal hierarchy ─────────────────────────────────────────────────
  "By creating an account, you acknowledge that you have read the":
    "بإنشاء حساب، فإنك تقر بأنك اطّلعت على",
  ", which explains how USAM processes personal data.":
    " الذي يوضح كيفية معالجة USAM للبيانات الشخصية.",
  "Send me product news, offers, and marketing communications. I can unsubscribe at any time.":
    "أرغب في تلقي أخبار المنتج والعروض والرسائل التسويقية. يمكنني إلغاء الاشتراك في أي وقت.",

  // ── Legal center ───────────────────────────────────────────────────────────
  "Legal & Privacy": "الشؤون القانونية والخصوصية",
  "Legal & Privacy Center": "مركز الشؤون القانونية والخصوصية",
  "Everything about how USAM operates, how we handle your data, and the choices you have — in one place.":
    "كل ما يتعلق بطريقة عمل USAM وكيفية تعاملنا مع بياناتك والخيارات المتاحة لك — في مكان واحد.",
  "Legal Center": "المركز القانوني",
  "Core": "أساسية",
  "AI & data": "الذكاء الاصطناعي والبيانات",
  "By audience": "حسب الجمهور",
  "Review": "مراجعة",
  "Read": "اقرأ",
  "Manage your cookie choices": "أدر خيارات ملفات الارتباط",
  "You can review or change which optional cookies USAM may use at any time.":
    "يمكنك مراجعة أو تغيير ملفات الارتباط الاختيارية التي قد تستخدمها USAM في أي وقت.",

  // ── Point-of-action notices ────────────────────────────────────────────────
  "By confirming payment, you agree to the applicable": "بتأكيد الدفع، فإنك توافق على",
  "Payment, refund & cancellation terms": "شروط الدفع والاسترداد والإلغاء",
  ". Fees, taxes and any currency conversion are shown before you confirm.":
    ". تُعرض الرسوم والضرائب وأي تحويل عملة قبل التأكيد.",
  "How payments are secured": "كيف تُؤمَّن المدفوعات",
  "Payment and payout information may be processed by approved payment, banking or identity-verification providers. USAM stores provider references rather than raw payment credentials where supported.":
    "قد تتم معالجة معلومات الدفع والسحب بواسطة مزوّدي دفع أو بنوك أو جهات تحقق معتمدة. تحتفظ USAM بمراجع المزوّد بدلًا من بيانات الدفع الخام حيثما أمكن.",
  "Payment & card security": "أمان الدفع والبطاقات",
  "Dalel uses AI to understand your request and recommend options. AI outputs may be imperfect; marketplace facts are checked against USAM systems.":
    "يستخدم «دليل» الذكاء الاصطناعي لفهم طلبك واقتراح الخيارات. قد لا تكون المخرجات دقيقة دائمًا؛ وتُراجَع حقائق المنصة مقابل أنظمة USAM.",
  "How USAM uses AI": "كيف تستخدم USAM الذكاء الاصطناعي",

  // ── Legal page chrome (specs 11) ────────────────────────────────────────────
  "Version": "الإصدار",
  "Effective date": "تاريخ السريان",
  "Last updated": "آخر تحديث",
  "On this page": "في هذه الصفحة",
  "Draft — requires legal review": "مسودة — تتطلب مراجعة قانونية",
  "This document is a product-copy draft. Final wording, the responsible legal entity, named providers, retention periods and jurisdiction-specific terms must be confirmed by counsel before publication. It is not legal advice.":
    "هذه الوثيقة مسودة نصّية للمنتج. يجب أن يؤكّد المستشار القانوني الصياغة النهائية والكيان القانوني المسؤول والمزوّدين المذكورين وفترات الاحتفاظ والشروط الخاصة بكل اختصاص قبل النشر. وهي ليست استشارة قانونية.",
  "This document is provided for the product preview and is not legal advice.":
    "هذه الوثيقة مقدّمة لمعاينة المنتج وليست استشارة قانونية.",

  // ── Policy re-acceptance interstitial ───────────────────────────────────────
  "We've updated our Terms of Service": "لقد حدّثنا شروط الخدمة",
  "Please review the changes and accept the new version to continue using the features covered by these Terms.":
    "يرجى مراجعة التغييرات وقبول الإصدار الجديد لمواصلة استخدام الميزات المشمولة بهذه الشروط.",
  "Read the full Terms of Service": "اقرأ شروط الخدمة كاملة",
  "Accept and continue": "أوافق وأتابع",
  "Two-step verification": "التحقق بخطوتين",
  "Staff accounts must set this up before they can sign in to the admin console.":
    "يجب على حسابات الموظفين إعداد هذا قبل تسجيل الدخول إلى لوحة الإدارة.",
  "Back to sign in": "العودة إلى تسجيل الدخول",
  "Setup code": "رمز الإعداد",
  "A one-time code from a superuser. It expires and works once.":
    "رمز لمرة واحدة من المسؤول. ينتهي ويعمل مرة واحدة فقط.",
  "In your authenticator app, add a new account and enter this key by hand.":
    "في تطبيق المصادقة، أضف حسابًا جديدًا وأدخل هذا المفتاح يدويًا.",
  "Secret key": "المفتاح السري",
  "Show the setup link": "إظهار رابط الإعداد",
  "6-digit code from the app": "الرمز المكوّن من 6 أرقام من التطبيق",
  "Enter the current code to finish.": "أدخل الرمز الحالي لإنهاء الإعداد.",
  "Turn on two-step verification": "تفعيل التحقق بخطوتين",
  "Two-step verification is on.": "التحقق بخطوتين مفعّل.",
  "Save these recovery codes now. Each works once. They are not shown again.":
    "احفظ رموز الاسترداد هذه الآن. كل رمز يعمل مرة واحدة ولن يظهر مرة أخرى.",
  "Copy codes": "نسخ الرموز",
  "Copied": "تم النسخ",
  "Go to sign in": "الذهاب إلى تسجيل الدخول",
  "Verification code": "رمز التحقق",
  "The 6-digit code from your authenticator app, or a recovery code.":
    "الرمز المكوّن من 6 أرقام من تطبيق المصادقة، أو رمز استرداد.",
  "Staff accounts must set up two-step verification first.":
    "يجب على حسابات الموظفين إعداد التحقق بخطوتين أولاً.",
  "Set it up": "إعداده",
  "Providers who list this skill and work from this city.":
    "مقدّمو خدمات يذكرون هذه المهارة ويعملون من هذه المدينة.",
  "No providers listed yet": "لا يوجد مقدّمو خدمات بعد",
  "No public providers match this skill and city yet.":
    "لا يوجد مقدّمو خدمات معلنون لهذه المهارة وهذه المدينة بعد.",
  "No reviews yet": "لا توجد تقييمات بعد",
  "What similar work costs": "تكلفة الأعمال المشابهة",
  "Size of request": "حجم الطلب",
  "Lower quarter": "الربع الأدنى",
  "Upper quarter": "الربع الأعلى",
  "Accepted proposals": "العروض المقبولة",
  "Small request": "طلب صغير",
  "Medium request": "طلب متوسط",
  "Large request": "طلب كبير",
  "Prices are what clients accepted on USAM for this kind of work. They are not limited to": "هذه الأسعار هي ما قبله العملاء على أُسام لهذا النوع من العمل، وهي غير مقتصرة على",
  "A row appears only when enough proposals back it.": "لا يظهر صف إلا عندما تدعمه عروض كافية.",
  "Questions people ask": "أسئلة يطرحها الناس",
  "View profile": "عرض الملف الشخصي",
  "Published services in this category from providers who work in this industry.":
    "خدمات منشورة في هذا التصنيف من مقدّمي خدمات يعملون في هذا القطاع.",
  "No services listed yet": "لا توجد خدمات معلنة بعد",
  "No published services match this category and industry yet.":
    "لا توجد خدمات منشورة لهذا التصنيف وهذا القطاع بعد.",
  "View service": "عرض الخدمة",

  // ── Search and matching (Spec 04): shortlist, invitations, semantic fallback ──
  "Semantic search is unavailable. Showing keyword results.":
    "البحث الدلالي غير متاح حاليًا. نعرض نتائج البحث بالكلمات المفتاحية.",
  "Shortlist in progress": "القائمة المختصرة قيد الإعداد",
  "Collecting confirmations": "جارٍ جمع التأكيدات",
  "We asked providers to confirm they are available. The shortlist is published at the deadline, or sooner once enough providers confirm.":
    "طلبنا من مقدمي الخدمة تأكيد توفرهم. تُنشر القائمة المختصرة عند الموعد النهائي، أو قبله عند تأكيد عدد كافٍ منهم.",
  "Providers invited": "مقدمو الخدمة المدعوون",
  "Confirmed so far": "أكدوا حتى الآن",
  "Time left": "الوقت المتبقي",
  "Shortlist ready": "القائمة المختصرة جاهزة",
  "Fewer than 3 providers confirmed before the deadline.":
    "أكد أقل من 3 من مقدمي الخدمة قبل الموعد النهائي.",
  "To get more confirmations, you can:": "للحصول على تأكيدات أكثر، يمكنك:",
  "Raise the budget": "رفع الميزانية",
  "Ask for fewer required skills": "تقليل المهارات المطلوبة",
  "Allow more time": "منح وقت أطول",
  "Earliest start": "أقرب موعد للبدء",
  "No shortlist requests yet. When you ask for a shortlist it appears here.":
    "لا توجد طلبات قوائم مختصرة بعد. عند طلب قائمة مختصرة ستظهر هنا.",
  "Invitations to confirm": "دعوات بانتظار تأكيدك",
  "No invitations right now. When a client asks for a shortlist and you fit, it shows here.":
    "لا توجد دعوات حاليًا. عندما يطلب عميل قائمة مختصرة وتناسبه، ستظهر هنا.",
  "You confirmed": "أكدت توفرك",
  "You declined": "اعتذرت",
  "Closed": "مغلق",
  "I am interested": "أنا مهتم",
  "Not available": "غير متاح",
  "Your answer could not be saved. This request may have closed.":
    "تعذر حفظ إجابتك. ربما أُغلق هذا الطلب.",
  "Mobile number":
    "رقم الجوال",
  "Needed by the payment provider when you pay by card or wallet.":
    "يطلبه مزود الدفع عند الدفع بالبطاقة أو المحفظة.",
  "Requested by":
    "مطلوب من",
  "Amount":
    "المبلغ",
  "This payment link has been paid.":
    "تم دفع رابط الدفع هذا.",
  "This payment link can no longer be paid.":
    "لم يعد بالإمكان الدفع عبر رابط الدفع هذا.",
  "Payment received. Thank you.":
    "تم استلام الدفعة. شكراً لك.",
  "Your payment is being confirmed.":
    "جارٍ تأكيد دفعتك.",
  "Email for your receipt":
    "البريد الإلكتروني لإيصالك",
  "Pay":
    "ادفع",
  "The payment could not start. Nothing was charged.":
    "تعذّر بدء الدفع. لم يتم خصم أي مبلغ.",
  "No payment to show":
    "لا توجد دفعة لعرضها",
  "Open this page from the payment you just made, or check your projects.":
    "افتح هذه الصفحة من الدفعة التي أجريتها للتو، أو راجع مشاريعك.",
  "We could not check your payment":
    "تعذّر التحقق من دفعتك",
  "Your payment is safe. Try again in a moment.":
    "دفعتك في أمان. حاول مرة أخرى بعد قليل.",
  "Payment received":
    "تم استلام الدفعة",
  "The money is held in escrow until you accept the work.":
    "المبلغ محفوظ في الضمان إلى أن تقبل العمل.",
  "Go to my projects":
    "الذهاب إلى مشاريعي",
  "The payment did not go through":
    "لم تتم عملية الدفع",
  "Nothing was taken, or it was returned. You can try again.":
    "لم يُخصم أي مبلغ، أو تم رده. يمكنك المحاولة مرة أخرى.",
  "Back to checkout":
    "العودة إلى الدفع",
  "We are checking your payment":
    "نراجع دفعتك",
  "Our team is reviewing it. You do not need to pay again.":
    "يراجعها فريقنا. لا حاجة للدفع مرة أخرى.",
  "We could not open the payment page. Nothing was charged. Try again.":
    "تعذّر فتح صفحة الدفع. لم يتم خصم أي مبلغ. حاول مرة أخرى.",
  "Confirming your payment":
    "جارٍ تأكيد دفعتك",
  "This usually takes a few seconds. Keep this page open.":
    "يستغرق ذلك عادةً بضع ثوانٍ. أبقِ هذه الصفحة مفتوحة.",
  "Milestone funded into escrow.":
    "تم تمويل المرحلة في الضمان.",
  "Request changes":
    "طلب تعديلات",
  "Auto-approves if you do not respond:":
    "تُقبل تلقائياً إن لم تردّ:",
  "day left":
    "يوم متبقٍ",
  "days left":
    "أيام متبقية",
  "Auto-approval is due. Accept or request changes now.":
    "حان موعد القبول التلقائي. اقبل أو اطلب تعديلات الآن.",
  // ── AI refinement (Spec 05) ──────────────────────────────────────────────
  "Drafted with AI": "صيغ بالذكاء الاصطناعي",
  "Refining with AI…": "جارٍ التحسين بالذكاء الاصطناعي…",
  "Revert to the original": "الرجوع إلى النص الأصلي",
  "Use the AI version": "استخدام نسخة الذكاء الاصطناعي",
  "Questions that would sharpen your brief": "أسئلة تساعد على توضيح طلبك",
  "What we assumed": "ما افترضناه",
  // ── Messages: live chat (Spec 07) ───────────────────────────────────────
  "You": "أنت",
  "Reply": "رد",
  "Edited": "تم التعديل",
  "Sent": "أُرسلت",
  "Seen": "تمت القراءة",
  "Sending…": "جارٍ الإرسال…",
  "Typing…": "يكتب الآن…",
  "Reconnecting…": "جارٍ إعادة الاتصال…",
  "Uploading": "جارٍ الرفع",
  "Replying to": "رد على",
  "Load older messages": "تحميل رسائل أقدم",
  "Thread": "المحادثة",
  "This message was deleted": "تم حذف هذه الرسالة",
  "Delete this message?": "حذف هذه الرسالة؟",
  "Write something before sending.": "اكتب شيئًا قبل الإرسال.",
  "Could not send. Try again.": "تعذّر الإرسال. حاول مرة أخرى.",
  "Could not upload the file. Try again.": "تعذّر رفع الملف. حاول مرة أخرى.",
  "Could not save the change. Try again.": "تعذّر حفظ التغيير. حاول مرة أخرى.",
  "Could not open the file.": "تعذّر فتح الملف.",
  "Phone numbers, emails and links are hidden until you have a contract on USAM. Your message was sent with that part hidden.":
    "أرقام الهواتف والبريد الإلكتروني والروابط تظل مخفية إلى أن يكون بينكما عقد على أُسام. أُرسلت رسالتك مع إخفاء هذا الجزء.",

  // ── Trust, reviews, disputes, skill tests (Spec 09) ─────────────────────
  "Something went wrong. Please try again.": "حدث خطأ. حاول مرة أخرى.",
  "Open a dispute": "فتح نزاع",
  "Opening a dispute holds the milestone's money until it is decided. You then have 7 days to agree a split with the other side before a USAM mediator steps in.": "فتح النزاع يجمّد أموال المرحلة حتى يُبتّ فيه. أمامك بعدها 7 أيام للاتفاق على تقسيم مع الطرف الآخر قبل أن يتدخل وسيط من أُسام.",
  "You have no funded milestone to dispute.": "ليست لديك مرحلة ممولة يمكن فتح نزاع عليها.",
  "Milestone": "المرحلة",
  "Choose a milestone": "اختر مرحلة",
  "Reason": "السبب",
  "Choose a reason": "اختر سببًا",
  "What went wrong": "ما الذي حدث",
  "At least 20 characters.": "20 حرفًا على الأقل.",
  "Sending": "جارٍ الإرسال",
  "Open dispute": "فتح النزاع",
  "Dispute": "نزاع",
  "This stage ends on": "تنتهي هذه المرحلة في",
  "Timeline": "التسلسل الزمني",
  "Split offers": "عروض التقسيم",
  "To the client": "للعميل",
  "To the provider": "لمقدّم الخدمة",
  "Accept split": "قبول التقسيم",
  "Decline": "رفض",
  "Accepting a split moves the money at once, so we ask for your password again.": "قبول التقسيم يحرّك الأموال فورًا، لذلك نطلب كلمة المرور مرة أخرى.",
  "Add evidence": "إضافة دليل",
  "Offer a split: amount back to the client": "اعرض تقسيمًا: المبلغ الذي يعود للعميل",
  "The rest of the milestone goes to the provider.": "يذهب باقي مبلغ المرحلة إلى مقدّم الخدمة.",
  "Send offer": "إرسال العرض",
  "No disputes": "لا توجد نزاعات",
  "You have not opened or received a dispute.": "لم تفتح نزاعًا ولم يُفتح نزاع معك.",
  "Disputes": "النزاعات",
  "Raising a dispute pauses payments and brings a neutral reviewer into the project.": "فتح النزاع يوقف المدفوعات ويُدخل مراجعًا محايدًا في المشروع.",
  "Disputes need the live service": "النزاعات تحتاج الخدمة الفعلية",
  "This page shows real disputes only. It has no demo data.": "هذه الصفحة تعرض النزاعات الحقيقية فقط، ولا تحتوي بيانات تجريبية.",
  "Your disputes": "نزاعاتك",
  "How the Delivery Success Score works": "كيف يُحسب مؤشر نجاح التسليم",
  "The exact formula USAM uses. There is no hidden scoring.": "المعادلة نفسها التي تستخدمها أُسام. لا يوجد تقييم خفي.",
  "The Delivery Success Score (DSS) goes from 0 to 100. It is worked out every night from your completed contracts in the last 24 months.": "مؤشر نجاح التسليم (DSS) من 0 إلى 100، ويُحسب كل ليلة من عقودك المكتملة خلال آخر 24 شهرًا.",
  "A provider with few contracts is pulled toward the platform average, so one good or bad contract does not decide the score. When a part has no data yet, the platform average is used for that part.": "مقدّم الخدمة صاحب العقود القليلة يُقرَّب مؤشره من متوسط المنصة، حتى لا يحسم عقد واحد جيد أو سيئ النتيجة. وإذا لم تتوفر بيانات لجزء ما بعد، يُستخدم متوسط المنصة لذلك الجزء.",
  "Your score is shown only after 3 completed contracts. Before that your profile says New talent.": "لا يظهر مؤشرك إلا بعد 3 عقود مكتملة. وقبل ذلك يظهر في ملفك «موهبة جديدة».",
  "Private feedback is read by the USAM team. It is not part of the score.": "الملاحظات الخاصة يقرؤها فريق أُسام فقط، ولا تدخل في حساب المؤشر.",
  "The formula is loaded from the live service": "المعادلة تُحمَّل من الخدمة الفعلية",
  "This page has no demo data.": "هذه الصفحة لا تحتوي بيانات تجريبية.",
  "The formula": "المعادلة",
  "k (smoothing strength)": "k (قوة التقريب من المتوسط)",
  "Minimum contracts to show a score": "أقل عدد عقود لإظهار المؤشر",
  "Formula version": "إصدار المعادلة",
  "Levels": "المستويات",
  "Levels are checked once a month. Top and Established also need no confirmed policy violation in the last 6 months.": "تُراجَع المستويات مرة كل شهر. ويشترط مستويا «الأعلى» و«راسخ» أيضًا عدم وجود مخالفة مؤكدة للسياسات خلال آخر 6 أشهر.",
  "DSS at least": "المؤشر لا يقل عن",
  "completed contracts at least": "العقود المكتملة لا تقل عن",
  "earnings at least": "الأرباح لا تقل عن",
  "Everyone starts here": "الجميع يبدأ من هنا",
  "Submit answers": "إرسال الإجابات",
  "Your score": "نتيجتك",
  "Pass mark": "درجة النجاح",
  "Only you can see this result. You can take the same test again after 30 days.": "هذه النتيجة تظهر لك وحدك. يمكنك إعادة الاختبار نفسه بعد 30 يومًا.",
  "Back to tests": "العودة إلى الاختبارات",
  "No skill tests yet": "لا توجد اختبارات مهارات بعد",
  "Tests appear here when the USAM team publishes them.": "تظهر الاختبارات هنا عندما ينشرها فريق أُسام.",
  "questions": "أسئلة",
  "minutes": "دقائق",
  "Start test": "بدء الاختبار",
  "Your results": "نتائجك",
  "You have not taken a test yet.": "لم تخض أي اختبار بعد.",
  "Skill tests": "اختبارات المهارات",
  "Timed tests set by the USAM team. A pass adds a Skill-tested badge to your profile.": "اختبارات بوقت محدد يضعها فريق أُسام. النجاح يضيف شارة «مهارة مختبرة» إلى ملفك.",
  "Skill tests need the live service": "اختبارات المهارات تحتاج الخدمة الفعلية",
  "Decisions from the USAM team": "قرارات فريق أُسام",
  "A person on the USAM team checks every document you send and writes the reason here.": "يراجع شخص من فريق أُسام كل مستند ترسله ويكتب السبب هنا.",
  "New talent": "موهبة جديدة",
  "How the score works": "كيف يُحسب المؤشر",
  "Review saved. The USAM team checks it before it can be shown.": "حُفظ التقييم. يراجعه فريق أُسام قبل أن يظهر.",
  "Review saved. It becomes public when the other side submits theirs, or 14 days after yours.": "حُفظ التقييم. يصبح علنيًا عندما يرسل الطرف الآخر تقييمه، أو بعد 14 يومًا من تقييمك.",
  "Reviews are double-blind: neither side sees the other's review until both are in, or 14 days pass. Then it is public and cannot be edited.": "التقييمات مزدوجة السرية: لا يرى أي طرف تقييم الآخر حتى يرسل الطرفان تقييمهما أو تمر 14 يومًا. بعدها يصبح علنيًا ولا يمكن تعديله.",
  "Work not delivered": "لم يُسلَّم العمل",
  "Quality is not what was agreed": "الجودة ليست كما اتُّفق",
  "Scope disagreement": "خلاف على نطاق العمل",
  "Delivered late": "سُلّم متأخرًا",
  "The other side does not respond": "الطرف الآخر لا يرد",
  "Something else": "سبب آخر",
  "Negotiation": "تفاوض",
  "Mediation": "وساطة",
  "Decision": "القرار",
  "Waiting": "بانتظار الرد",
  "Accepted": "مقبول",
  "Rejected": "مرفوض",
  "Replaced": "استُبدل",
  "Passed": "ناجح",
  "Time ran out": "انتهى الوقت",
  "Not passed": "لم ينجح",
  "In progress": "قيد التنفيذ",
  "Basic": "أساسي",
  "Identity": "الهوية",
  "Business": "النشاط التجاري",
  "Professional": "مهني",
  "Advanced": "متقدم",
  "First-pass acceptance: milestones accepted without a request for changes": "القبول من أول مرة: المراحل المقبولة دون طلب تعديلات",
  "On-time delivery: milestones handed in on or before their due date": "التسليم في الموعد: المراحل المسلّمة في موعدها أو قبله",
  "1 minus the weighted dispute rate (a dispute the client won counts most)": "1 ناقص معدل النزاعات الموزون (النزاع الذي يكسبه العميل يُحسب أكثر)",
  "Rehire rate: share of clients who hired you more than once": "معدل إعادة التعاقد: نسبة العملاء الذين تعاقدوا معك أكثر من مرة",
  "Review criteria: average of the five review scores, from public reviews": "معايير التقييم: متوسط درجات التقييم الخمس من التقييمات العلنية",
  "Top": "الأعلى",
  "Established": "راسخ",
  "Rising": "صاعد",
  "New": "جديد",
  "Identity verified": "هوية موثقة",
  "Business verified": "نشاط تجاري موثق",
  "Skill-tested": "مهارة مختبرة",
  "USAM Verified Pro": "محترف موثق من أُسام",
  "Fast responder": "سريع الرد",
  "Quality of work": "جودة العمل",
  "Communication": "التواصل",
  "Timeliness": "الالتزام بالمواعيد",
  "Value for money": "القيمة مقابل السعر",
  "Would work together again": "سنعمل معًا مرة أخرى",
  // ── Freelancer growth OS (Spec 10) ──
  "A reworded version is ready.": "توجد نسخة معاد صياغتها جاهزة.",
  "A strong match on an instant search reaches you at once. Other matches arrive in one daily digest.": "التطابق القوي في بحث فوري يصلك في الحال. وبقية التطابقات تصلك في ملخص يومي واحد.",
  "Accepted prices for similar work": "الأسعار المقبولة لأعمال مشابهة",
  "Active": "نشط",
  "Add": "إضافة",
  "Add a client": "إضافة عميل",
  "Add a lead": "إضافة عميل محتمل",
  "Add a note": "إضافة ملاحظة",
  "Add time away": "إضافة فترة غياب",
  "Add to my portfolio": "أضِف إلى معرض أعمالي",
  "Added to your portfolio": "تمت الإضافة إلى معرض أعمالك",
  "Alerts": "التنبيهات",
  "Alerts off": "التنبيهات متوقفة",
  "Alerts on": "التنبيهات مفعّلة",
  "Ask a client who has no account to pay. The amount is fixed when you create the link.": "اطلب الدفع من عميل ليس لديه حساب. يتحدد المبلغ عند إنشاء الرابط ولا يمكن للعميل تغييره.",
  "Available": "متاح",
  "Balances": "الأرصدة",
  "Based on": "بناءً على",
  "Budget only": "الميزانية فقط",
  "CSV": "ملف CSV",
  "Client email (optional)": "البريد الإلكتروني للعميل (اختياري)",
  "Client since": "عميل منذ",
  "Copy link": "نسخ الرابط",
  "Cover letter": "خطاب التقديم",
  "Create link": "إنشاء الرابط",
  "Creating…": "جارٍ الإنشاء…",
  "Current": "حالي",
  "Daily digest": "ملخص يومي",
  "Description (optional)": "الوصف (اختياري)",
  "Done": "تم",
  "Draft a proposal": "اكتب مسودة عرض",
  "Drafting failed.": "تعذّر إعداد المسودة.",
  "Drafting…": "جارٍ إعداد المسودة…",
  "Each one is checked against your real profile.": "يُفحص كل بند منها على ملفك الفعلي.",
  "Each step below is checked against your real profile.": "تُفحص كل خطوة أدناه على ملفك الفعلي.",
  "Earned": "المكتسب",
  "Earned in total": "إجمالي ما اكتسبته",
  "Earned is after platform fees. Use the CSV for your tax records.": "المكتسب هو الصافي بعد رسوم المنصة. استخدم ملف CSV لسجلاتك الضريبية.",
  "Expected value": "القيمة المتوقعة",
  "Export": "تصدير",
  "Free proposals left this month": "العروض المجانية المتبقية هذا الشهر",
  "Freelancer Pro": "فريلانسر برو",
  "From": "من",
  "GitHub repositories, Behance projects and Dribbble shots. We read the public title and description only.": "مستودعات GitHub ومشاريع Behance ولقطات Dribbble. نقرأ العنوان والوصف العلنيين فقط.",
  "Gross": "الإجمالي",
  "Held until the warranty ends": "محجوز حتى انتهاء فترة الضمان",
  "High risk": "مخاطرة عالية",
  "How you fit": "مدى ملاءمتك",
  "Import from a link": "الاستيراد من رابط",
  "Import from a link is switched off on this server.": "الاستيراد من رابط غير مفعّل على هذا الخادم.",
  "In escrow": "في الضمان",
  "Instant for strong matches": "فوري للتطابقات القوية",
  "Label": "التسمية",
  "Low risk": "مخاطرة منخفضة",
  "Median": "الوسيط",
  "Medium risk": "مخاطرة متوسطة",
  "Mentor and peer review": "المرشد ومراجعة الأقران",
  "Middle half of accepted prices": "النصف الأوسط من الأسعار المقبولة",
  "Minimum budget": "الحد الأدنى للميزانية",
  "Name": "الاسم",
  "Next step": "الخطوة التالية",
  "Next step date": "تاريخ الخطوة التالية",
  "No earnings yet. Released milestones and paid links appear here.": "لا توجد أرباح بعد. تظهر هنا المراحل المصروفة وروابط الدفع المدفوعة.",
  "No mentor or peer reviewer is assigned to your account.": "لا يوجد مرشد أو مراجع أقران مرتبط بحسابك.",
  "No price has been set for Freelancer Pro.": "لم يُحدَّد سعر لفريلانسر برو.",
  "No time away is set.": "لم تُحدَّد أي فترة غياب.",
  "None of your listed skills match this request.": "لا تتطابق أي من مهاراتك المدرجة مع هذا الطلب.",
  "Not enough accepted proposals yet to show prices.": "لا توجد عروض مقبولة كافية لعرض الأسعار بعد.",
  "On its way to your bank": "في الطريق إلى حسابك البنكي",
  "Overdue": "متأخر",
  "Paid out": "المصروف لك",
  "Paid placement. This provider subscribes to Freelancer Pro.": "ظهور مدفوع. هذا المزوّد مشترك في فريلانسر برو.",
  "Payment links": "روابط الدفع",
  "Payment status": "حالة الدفع",
  "Pending": "قيد الانتظار",
  "Platform fees": "رسوم المنصة",
  "Portfolio evidence": "أدلة معرض الأعمال",
  "Preparing…": "جارٍ التجهيز…",
  "Preview": "معاينة",
  "Price data is not available right now.": "بيانات الأسعار غير متاحة الآن.",
  "Profile strength": "قوة الملف الشخصي",
  "Progress": "التقدم",
  "Project link": "رابط المشروع",
  "Promoted": "مُروَّج",
  "Proposal assistant": "مساعد العروض",
  "Reading…": "جارٍ القراءة…",
  "Remove": "إزالة",
  "Review and send it in Proposals": "راجعها وأرسلها من صفحة العروض",
  "Risk": "المخاطرة",
  "Rough band from your own rates": "نطاق تقريبي من أسعارك أنت",
  "Save as my draft": "احفظ كمسودة لي",
  "Save search": "حفظ البحث",
  "Saved as a draft.": "تم الحفظ كمسودة.",
  "Saved searches and alerts": "عمليات البحث المحفوظة والتنبيهات",
  "Saving…": "جارٍ الحفظ…",
  "Skills that match": "المهارات المتطابقة",
  "Skills you have not listed": "مهارات لم تُدرجها",
  "Skills, separated by commas": "المهارات، مفصولة بفواصل",
  "Stage": "المرحلة",
  "Start a service from a template and set your own price.": "ابدأ خدمة من قالب وحدّد سعرك بنفسك.",
  "Start from this": "ابدأ من هذا القالب",
  "Starter Quick Services": "قوالب الخدمات السريعة للمبتدئين",
  "Supervised work": "العمل تحت الإشراف",
  "This is a draft. Edit it, then review and send it from Proposals.": "هذه مسودة. عدّلها ثم راجعها وأرسلها من صفحة العروض.",
  "This link could not be imported.": "تعذّر استيراد هذا الرابط.",
  "Time away": "فترة غياب",
  "To": "إلى",
  "To do": "مطلوب",
  "Too many tries. Wait a minute and try again.": "محاولات كثيرة. انتظر دقيقة ثم حاول مرة أخرى.",
  "Use it": "استخدمها",
  "Vacations": "الإجازات",
  "What is it for?": "ما الغرض منه؟",
  "Where you are": "أين أنت الآن",
  "Words": "كلمات",
  "Year": "السنة",
  "Year by year": "سنة بسنة",
  "You can send as many proposals as you like.": "يمكنك إرسال أي عدد من العروض.",
  "You have no saved searches yet.": "ليس لديك عمليات بحث محفوظة بعد.",
  "You have no supervised work.": "ليس لديك عمل تحت الإشراف.",
  "You have not created any payment links.": "لم تنشئ أي روابط دفع بعد.",
  "You have used your free proposals for this month.": "استنفدت العروض المجانية لهذا الشهر.",
  "Your first steps": "خطواتك الأولى",
  "Your plan": "باقتك",
  "Your portfolio is empty.": "معرض أعمالك فارغ.",
  "Your price": "سعرك",
  "Your profile is complete.": "ملفك الشخصي مكتمل.",
  "accepted proposals": "عرضًا مقبولًا",
  "an assumption, not data": "افتراض وليس بيانات",
  "Add a profile photo": "أضِف صورة للملف الشخصي",
  "Write a headline": "اكتب عنوانًا تعريفيًا",
  "Add at least 3 skills": "أضِف 3 مهارات على الأقل",
  "Add evidence to one of your skills": "أضِف دليلًا على إحدى مهاراتك",
  "Add a portfolio item": "أضِف عملًا إلى معرض أعمالك",
  "Set your rate": "حدّد سعرك",
  "Set your weekly hours": "حدّد ساعاتك الأسبوعية",
  "Verify your identity": "وثّق هويتك",
  "Unlimited proposals each month": "عروض غير محدودة كل شهر",
  "An AI assistant allowance for proposals": "حصة من مساعد الذكاء الاصطناعي للعروض",
  "A profile boost in eligible search results, always shown as Promoted": "دفعة لملفك في نتائج البحث المؤهلة، وتظهر دائمًا بعلامة «مُروَّج»",
  "Advanced analytics": "تحليلات متقدمة",
  "A custom profile address": "عنوان مخصص لملفك الشخصي",
  "Per year": "في السنة",
  "Per month": "في الشهر",
  "Finish your profile": "أكمل ملفك الشخصي",
  "Send your first proposal": "أرسل أول عرض لك",
  "Win and deliver your first project": "اكسب أول مشروع وسلّمه",
  "You have delivered work on USAM": "سلّمت أعمالًا على أُسام",
  "Getting started": "البداية",
  "Have a proposal accepted": "احصل على قبول لأحد عروضك",
  "Deliver a project": "سلّم مشروعًا",
  "Receive a client review": "احصل على تقييم من عميل",
  "Landing page": "صفحة هبوط",
  "One page that explains an offer and asks for one action.": "صفحة واحدة تشرح العرض وتطلب إجراءً واحدًا.",
  "Logo and basic identity": "شعار وهوية بسيطة",
  "A logo, two colours and a font choice for a small brand.": "شعار ولونان واختيار خط لعلامة صغيرة.",
  "Arabic and English translation": "ترجمة بين العربية والإنجليزية",
  "Translate a short document between Arabic and English.": "ترجمة مستند قصير بين العربية والإنجليزية.",
  "Social media posts": "منشورات وسائل التواصل",
  "A set of posts for one channel, written to a brief.": "مجموعة منشورات لقناة واحدة تُكتب وفق موجز.",
  "Data entry and clean-up": "إدخال البيانات وتنظيفها",
  "Move records into a clean sheet and fix obvious errors.": "نقل السجلات إلى جدول نظيف وتصحيح الأخطاء الواضحة.",
  "Amounts are net of platform fees. Consult a tax professional for filings.": "المبالغ صافية بعد رسوم المنصة. استشر مختصًا في الضرائب عند تقديم الإقرارات.",
  "Qualified": "مؤهل",
  "Proposal": "عرض",
  "Won": "تم الكسب",
  "Lost": "خسارة",
  "Paused": "متوقف مؤقتًا",
  "Cancelled": "ملغى",
  "Expired": "منتهٍ",
  "Paid": "مدفوع",
  "Matches your skills": "يتطابق مع مهاراتك",
  "You have room for new work": "لديك مجال لعمل جديد",
  "Budget meets your minimum": "الميزانية تفي بحدك الأدنى",
  "Written in a language you speak": "مكتوب بلغة تتحدثها",
  // ── Client and business experience (Spec 11) ───────────────────────────
  "A summary of the invoices already issued this month. Each invoice keeps its own number.":
    "ملخص للفواتير الصادرة هذا الشهر. تحتفظ كل فاتورة برقمها الخاص.",
  "Add a budget to get an alert at 80% and a stop at 100%.":
    "أضف ميزانية لتصلك تنبيهات عند 80% ويتوقف الصرف عند 100%.",
  "Add budget":
    "أضف ميزانية",
  "Add rule":
    "أضف قاعدة",
  "Add to pool":
    "أضف إلى المجموعة",
  "Admin":
    "المسؤول",
  "Alert at":
    "تنبيه عند",
  "Amount from":
    "المبلغ ابتداءً من",
  "Approval rules":
    "قواعد الموافقة",
  "Approve":
    "وافق",
  "Approved by":
    "يوافق عليه",
  "Approved":
    "تمت الموافقة",
  "Budgets":
    "الميزانيات",
  "Create an organization or accept an invitation to use this page.":
    "أنشئ مؤسسة أو اقبل دعوة لاستخدام هذه الصفحة.",
  "Decided by":
    "قرّر",
  "Every payment goes ahead without approval.":
    "كل دفعة تتم دون موافقة.",
  "Export CSV":
    "تصدير CSV",
  "In your pool":
    "في مجموعتك",
  "Limit reached":
    "بلغ الحد",
  "Money spent":
    "المبالغ المصروفة",
  "Monthly amount":
    "المبلغ الشهري",
  "Monthly invoice summary":
    "ملخص الفواتير الشهري",
  "Near the limit":
    "قريب من الحد",
  "No budgets":
    "لا توجد ميزانيات",
  "No hard stop":
    "بدون إيقاف",
  "No invoices this month":
    "لا توجد فواتير هذا الشهر",
  "No organization yet":
    "لا توجد مؤسسة بعد",
  "No providers found":
    "لم يتم العثور على مقدمي خدمات",
  "No requests":
    "لا توجد طلبات",
  "No rules":
    "لا توجد قواعد",
  "Note":
    "ملاحظة",
  "Nothing is waiting for a decision.":
    "لا شيء ينتظر قرارًا.",
  "Nothing spent yet.":
    "لم يُصرف شيء بعد.",
  "Owner":
    "المالك",
  "Reject":
    "ارفض",
  "Remove from pool":
    "احذف من المجموعة",
  "Requests":
    "الطلبات",
  "Search providers":
    "ابحث عن مقدمي الخدمات",
  "Spend by team is not shown: projects are not linked to teams yet.":
    "لا يظهر الصرف حسب الفريق لأن المشاريع غير مرتبطة بالفرق بعد.",
  "Stops at":
    "يتوقف عند",
  "Subtotal":
    "المجموع الفرعي",
  "Platform fee":
    "رسوم المنصة",
  "Taxes":
    "الضرائب",
  "Referrals are not available right now.":
    "الإحالات غير متاحة حاليًا.",
  "When the programme is on, your code and link appear here.":
    "عند تشغيل البرنامج يظهر رمزك ورابطك هنا.",
  "Invite people":
    "دعوة الآخرين",
  "Share your code. A reward is paid after the person you invite has their first milestone accepted.":
    "شارك رمزك. تُصرف المكافأة بعد قبول أول مرحلة للشخص الذي تدعوه.",
  "Your referral code":
    "رمز الإحالة الخاص بك",
  "Link copied":
    "تم نسخ الرابط",
  "Could not copy the link":
    "تعذّر نسخ الرابط",
  "People who joined with your code":
    "من انضم برمزك",
  "Waiting for a first accepted milestone":
    "بانتظار قبول أول مرحلة",
  "Rewarded":
    "تم صرف المكافأة",
  "Some referrals are checked by our team before a reward is paid.":
    "يراجع فريقنا بعض الإحالات قبل صرف المكافأة.",
  "Referrals":
    "الإحالات",
  "Invite people and earn credit":
    "ادعُ الآخرين",
  "Share your code and see who joined.":
    "شارك رمزك وتابع من انضم.",
  "Total":
    "الإجمالي",
  "Turn off":
    "أوقف",
  "Waiting for a decision":
    "بانتظار القرار",
  "Within budget":
    "ضمن الميزانية",
  "Your role cannot decide this request, or it was already decided.":
    "دورك لا يسمح باتخاذ قرار في هذا الطلب، أو أن القرار اتُّخذ بالفعل.",
  "Any delivery time":
    "أي مدة تسليم",
  "Delivery time":
    "مدة التسليم",
  "Quick Services":
    "الخدمات السريعة",
  "Within 24 hours":
    "خلال 24 ساعة",
  "Within 48 hours":
    "خلال 48 ساعة",
  "Delivery in 24 hours":
    "تسليم خلال 24 ساعة",
  "Delivery in 48 hours":
    "تسليم خلال 48 ساعة",
  "Fastest delivery":
    "أسرع تسليم",
  "days":
    "أيام",
  "Middle half of prices":
    "النصف الأوسط من الأسعار",
  "Not enough priced work on USAM yet to show a range for this path. You get real prices from providers in the next steps.":
    "لا توجد بعد أعمال مسعّرة كافية على أُسام لعرض نطاق سعري لهذا المسار. ستحصل على أسعار حقيقية من مقدمي الخدمات في الخطوات التالية.",
  "Sample size":
    "حجم العينة",
  "Typical duration":
    "المدة المعتادة",
  "Typical price on USAM":
    "السعر المعتاد على أُسام",
  "Available on request":
    "متاح عند الطلب",
  "For example: your identity provider, number of users, and a date you need it by.":
    "مثلًا: مزوّد الهوية لديكم، وعدد المستخدمين، والموعد الذي تحتاجونه فيه.",
  "Request sent. You can follow it in Support.":
    "تم إرسال الطلب. يمكنك متابعته من صفحة الدعم.",
  "Request this":
    "اطلب هذه الخدمة",
  "This is not switched on in USAM yet. We set it up with your team when you ask for it, so there is nothing to configure on this page.":
    "هذه الخاصية غير مفعّلة في أُسام بعد. نجهّزها مع فريقك عند الطلب، لذلك لا يوجد ما يمكن ضبطه في هذه الصفحة.",
  "What do you need?":
    "ماذا تحتاج؟",
  "Approvals":
    "الموافقات",
  "Payments above a limit wait here until a person with the right role decides.":
    "تنتظر هنا الدفعات التي تتجاوز الحد حتى يقرر شخص يملك الدور المناسب.",
  "Spend":
    "الصرف",
  "Budgets, money spent and the monthly invoice summary, from funded milestones.":
    "الميزانيات والمبالغ المصروفة وملخص الفواتير الشهري، من المراحل المموّلة.",
  "Private talent pool":
    "مجموعة الكفاءات الخاصة",
  "Providers your organization prefers. Search shows them first.":
    "مقدمو الخدمات المفضلون لدى مؤسستك. يظهرون أولًا في البحث.",
  "By month":
    "حسب الشهر",
  "By provider":
    "حسب مقدم الخدمة",
  "By category":
    "حسب الفئة",
  "By project":
    "حسب المشروع",
  "Prices of active expert consultations on USAM":
    "أسعار استشارات الخبراء النشطين على أُسام",
  "Package prices of published services on USAM":
    "أسعار باقات الخدمات المنشورة على أُسام",
  "Price bands of published solutions on USAM":
    "النطاقات السعرية للحلول المنشورة على أُسام",
  "Sprint prices of active teams on USAM":
    "أسعار الدورات للفرق النشطة على أُسام",
  "Single sign-on":
    "الدخول الموحّد",
  "SAML and OIDC sign-in for your workforce.":
    "تسجيل دخول عبر SAML وOIDC لفريق عملك.",
  "SCIM provisioning":
    "إدارة الحسابات عبر SCIM",
  "Create and remove user accounts from your identity provider.":
    "إنشاء حسابات المستخدمين وحذفها من مزوّد الهوية لديكم.",
  "Compliance":
    "الامتثال",
  "Compliance reviews and documents for your workforce.":
    "مراجعات الامتثال ووثائقه لفريق عملك.",
  "Workforce":
    "القوى العاملة",
  "One register for internal talent, freelancers and vendors.":
    "سجل واحد للكفاءات الداخلية والمستقلين والموردين.",
  "The slot is held for you. Nothing was charged yet. Pay from My consultations to confirm it and get the call link.":
    "الموعد محجوز لك. لم يُخصم أي مبلغ بعد. ادفع من صفحة استشاراتي لتأكيده والحصول على رابط المكالمة.",
  "My consultations": "استشاراتي",
  "Upload images": "رفع الصور",
  "Start video call": "بدء مكالمة فيديو",
  "Allow this call to be recorded": "السماح بتسجيل هذه المكالمة",
  "Join call": "الانضمام إلى المكالمة",
  "Leave call": "مغادرة المكالمة",
  "Video call": "مكالمة فيديو",
  "Mute": "كتم الصوت",
  "Unmute": "إلغاء الكتم",
  "Camera on": "تشغيل الكاميرا",
  "Camera off": "إيقاف الكاميرا",
  "Could not start the call. Try again.": "تعذّر بدء المكالمة. حاول مرة أخرى.",

  // ── Payout accounts (Spec 06 task 7) ─────────────────────────────────────
  "Payout accounts": "حسابات استلام الأرباح",
  "Where we send your money. A new account is held before it can be used, so someone with your login cannot redirect your payouts.": "هنا نرسل أموالك. يُحجز الحساب الجديد قبل استخدامه، حتى لا يستطيع أحد يملك بيانات دخولك تحويل أرباحك إلى حساب آخر.",
  "Loading your payout accounts": "نحمّل حسابات استلام الأرباح",
  "Could not load your payout accounts.": "تعذّر تحميل حسابات استلام الأرباح.",
  "No payout account yet. Add one to be paid.": "لا يوجد حساب لاستلام الأرباح بعد. أضف حسابًا لتتسلّم أرباحك.",
  "Mobile wallet": "محفظة إلكترونية",
  "Bank account": "حساب بنكي",
  "Held until": "محجوز حتى",
  "hours left": "ساعة متبقية",
  "In use": "قيد الاستخدام",
  "On hold": "قيد الحجز",
  "Working…": "جارٍ التنفيذ…",
  "Switch payouts to this account": "تحويل الأرباح إلى هذا الحساب",
  "Add a payout account": "إضافة حساب لاستلام الأرباح",
  "Type": "النوع",
  "Account or wallet number": "رقم الحساب أو المحفظة",
  "Enter the full account or wallet number.": "أدخل رقم الحساب أو المحفظة كاملًا.",
  "Name for this account (optional)": "اسم لهذا الحساب (اختياري)",
  "You will be asked for your password. The new account is used only after the hold ends.": "سنطلب منك كلمة المرور. لا يُستخدم الحساب الجديد إلا بعد انتهاء مدة الحجز.",
  "Add account": "إضافة الحساب",
  "Account added. It is on hold. Come back here when the hold ends to switch to it.": "أُضيف الحساب وهو قيد الحجز. عُد إلى هنا بعد انتهاء الحجز لتحويل الأرباح إليه.",
  "Invoice a client without an account": "أصدر فاتورة لعميل ليس لديه حساب",
  "Write an invoice for someone who is not on USAM. They pay on a public page with the link you send them.": "اكتب فاتورة لشخص ليس على USAM. يدفع من صفحة عامة عبر الرابط الذي ترسله إليه.",
  "Client name": "اسم العميل",
  "Due date (optional)": "تاريخ الاستحقاق (اختياري)",
  "Create invoice": "إنشاء الفاتورة",
  "Invoice created": "تم إنشاء الفاتورة",
  "Enter the client's name.": "أدخل اسم العميل.",
  "Enter a valid email address.": "أدخل بريدًا إلكترونيًا صالحًا.",
  "Enter what the invoice is for.": "أدخل سبب الفاتورة.",
  "Keep the description under 500 characters.": "اجعل الوصف أقل من 500 حرف.",
  "Enter an amount above 0 with up to two decimals.": "أدخل مبلغًا أكبر من صفر بحد أقصى خانتين عشريتين.",
  "Enter a valid date.": "أدخل تاريخًا صالحًا.",
  "Join the interview": "انضم إلى المقابلة",
  "WhatsApp messages": "رسائل واتساب",
  "Send me offers and tips on WhatsApp. You can turn this off at any time.": "أرسلوا لي العروض والنصائح عبر واتساب. يمكنك إيقاف ذلك في أي وقت.",
  "WhatsApp number": "رقم واتساب",
  "Save number": "حفظ الرقم",
  "Use the international format, for example +201001234567.": "استخدم الصيغة الدولية، مثل ‎+201001234567.",
  "We could not save that. Try again in a moment.": "تعذّر الحفظ. حاول مرة أخرى بعد قليل.",
  "Criteria": "المعايير",
  "Price": "السعر",
  "Rating": "التقييم",
  "Relevant work": "أعمال ذات صلة",
  "Why it matches": "سبب التوافق",
  "Experience": "الخبرة",
  "Outcome": "النتيجة",
  "Comparing": "تتم المقارنة بين",
  "Remove from compare": "إزالة من المقارنة",
  "Compare": "قارن",
  "Side-by-side comparison": "مقارنة جنبًا إلى جنب",
  "Evidence, outcome and risk sit next to price so the cheapest option is never the default answer.": "تُعرض الأدلة والنتيجة والمخاطر بجانب السعر حتى لا يكون الخيار الأرخص هو الإجابة الافتراضية.",
  "Columns": "الأعمدة",
  "Visible columns": "الأعمدة الظاهرة",
  "selected": "محدد",
  "Select all rows on this page": "تحديد كل الصفوف في هذه الصفحة",
  "Select row": "تحديد الصف",
  "Select": "تحديد",
  "of": "من",
  "Previous": "السابق",
  "Page": "الصفحة",

  // ── Honest status and client history (spec 31) ──
  "Platform status": "حالة المنصة",
  "Every state here comes from a real check. When there is no recent data we say unknown.": "كل حالة هنا نتيجة فحص حقيقي. وعند غياب بيانات حديثة نكتب: غير معروف.",
  "Last check": "آخر فحص",
  "All checked services are working": "كل الخدمات المفحوصة تعمل",
  "Some services are slower than normal": "بعض الخدمات أبطأ من المعتاد",
  "A main service is not working": "خدمة أساسية متوقفة",
  "No known problems, some checks have no recent data": "لا توجد مشاكل معروفة، وبعض الفحوصات بدون بيانات حديثة",
  "Working": "تعمل",
  "Slower than normal": "أبطأ من المعتاد",
  "Not working": "متوقفة",
  "Database": "قاعدة البيانات",
  "Background jobs": "المهام الخلفية",
  "Payment provider": "مزود الدفع",
  "Incidents and maintenance": "الأعطال والصيانة",
  "Client risk": "مخاطر العميل",
  "hires": "تعاقدات",
  "verified": "موثق",
  "New client": "عميل جديد",
  "Unknown": "غير معروف",
  "Trust": "الثقة",
  "How we check people and protect money": "كيف نتحقق من الأشخاص ونحمي الأموال",
  "Sign in to see your own verification and trust score.": "سجّل الدخول لعرض توثيقك ودرجة ثقتك.",
  "How can we help?": "كيف نساعدك؟",
  "Sign in to open a ticket and follow its answer.": "سجّل الدخول لفتح تذكرة ومتابعة الرد عليها.",
  "Without an account": "بدون حساب",
  "Read the answers our team has published.": "اقرأ الإجابات التي نشرها فريقنا.",
  "Send a message without an account.": "أرسل رسالة بدون حساب.",
  "See if a service has a problem now.": "اعرف إن كانت هناك خدمة بها مشكلة الآن.",
  "This category is opening now": "هذا القسم يفتح الآن",
  "Nobody is listed here yet. Describe what you need, or join as one of the first freelancers.": "لا يوجد أحد هنا بعد. اكتب ما تحتاجه، أو انضم كأحد أوائل المستقلين.",
  "Describe your need": "اكتب ما تحتاجه",
  "Join as a freelancer": "انضم كمستقل",
};
