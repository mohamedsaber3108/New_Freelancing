# خطوة 2.2: الباقات كداتا

**ليه:** كل رقم وميزة يبقى في الداتابيز بنسخ، عشان الأدمن يغيرهم من غير كود.

**السبيك:** `.kiro/specs/17-plan-catalog-and-entitlements/`

## الخطوات الصغيرة

| # | هيتعمل إيه | رقم المهمة في `tasks.md` |
|---|---|---|
| 1 | جداول الباقات والأسعار والمميزات من الملف الجاهز | 1 |
| 2 | اختبار إن كل ميزة ليها كود بينفذها | 2 |
| 3 | خدمة واحدة بتجاوب: مسموح؟ كام؟ | 3 |
| 4 | نقل اللي شغال دلوقتي من غير ما يتغير | 4 |
| 5 | مسودة ونشر ورجوع | 5 |
| 6 | ترقية ونزول وتثبيت السعر للمشترك | 6 |
| 7 | إخفاء من غير مسح لما ينزل باقة | 7 |
| 8 | مكان باقة USAM الشاملة مقفول، ورسالة الحد الواحدة | 8, 9 |

## مش مسموح في الخطوة دي

- شاشة الأدمن. دي خطوة 2.4.
- أي ملف بره القايمة اللي في `tools/steps.json`.
- مكتبات جديدة مسموحة: ولا واحدة.

## تتأكد بنفسك إزاي

Kiro يوريك إن نفس الحساب بياخد الحدود من الداتابيز.

## البرومبت (انسخه لـ Kiro)

> You are working on step 2.2 only: Plan catalog and entitlements.
>
> Read `.kiro/steering/scope-guard.md`, `.kiro/steering/pricing-and-plans.md` and the three files in `.kiro/specs/17-plan-catalog-and-entitlements/`. Goal: Plans, prices and features as data, read by one service.
>
> 1. First answer in 10 lines or fewer, before any code: what already exists on `main` for this step, what is missing, and which files you will change. If something on `main` is already better than the spec, keep it and mark the task "already covered" with the file and test.
> 2. Do the tasks in `tasks.md` in order, one PR for one task or two small ones. Branch: `freelancing/17-t<task>-<short-name>`.
> 3. For money, access or limits, write the failing test first.
> 4. Before each PR run `python3 docs/usam-pack/tools/scope_check.py --step 2.2`. If it fails, split or remove. Do not edit `steps.json` to make it pass.
> 5. Mark `[x]` only with a commit and a test name beside the line.
> 6. Stop after the last task of this step. Do not start the next step, merge, deploy or turn a flag on.
> 7. Finish with the "Done when" list and the real command output, then a short Arabic report: what works, how to see it, what is still off, what you need from the owner.
