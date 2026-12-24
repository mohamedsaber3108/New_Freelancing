# خطوة 1.2: عربي في كل صفحة

**ليه:** 19 صفحة من 36 تقريباً صفر عربي، والاختبار الموجود بيعدي لأنه بيقارن القاموس مش الصفحات.

**السبيك:** `.kiro/specs/32-arabic-on-every-page/`

## الخطوات الصغيرة

| # | هيتعمل إيه | رقم المهمة في `tasks.md` |
|---|---|---|
| 1 | اختبار يعد العربي في كل صفحة، ويسجل رقم النهارده | 1 |
| 2 | اللغة تطلع من السيرفر | 2 |
| 3 | الأجزاء المشتركة تترجم نفسها، وده بيحل أغلب الصفحات | 3 |
| 4 | نص الصفحات العامة والتسجيل | 4, 5 |
| 5 | صفحات العميل والفريلانسر | 6 |
| 6 | ظبط النقط والأرقام، والاختبار يبقى إجباري | 7, 8 |

## مش مسموح في الخطوة دي

- مكتبة ترجمة جديدة، أو ترجمة آلية من غير مراجعة، أو تغيير شكل الصفحات.
- أي ملف بره القايمة اللي في `tools/steps.json`.
- مكتبات جديدة مسموحة: ولا واحدة.

## تتأكد بنفسك إزاي

دوس عربي ولف 10 صفحات من الموبايل.

## البرومبت (انسخه لـ Kiro)

> You are working on step 1.2 only: Arabic on every page.
>
> Read `.kiro/steering/scope-guard.md`, `.kiro/steering/pricing-and-plans.md` and the three files in `.kiro/specs/32-arabic-on-every-page/`. Goal: Arabic mode is Arabic on every page.
>
> 1. First answer in 10 lines or fewer, before any code: what already exists on `main` for this step, what is missing, and which files you will change. If something on `main` is already better than the spec, keep it and mark the task "already covered" with the file and test.
> 2. Do the tasks in `tasks.md` in order, one PR for one task or two small ones. Branch: `freelancing/32-t<task>-<short-name>`.
> 3. For money, access or limits, write the failing test first.
> 4. Before each PR run `python3 docs/usam-pack/tools/scope_check.py --step 1.2`. If it fails, split or remove. Do not edit `steps.json` to make it pass.
> 5. Mark `[x]` only with a commit and a test name beside the line.
> 6. Stop after the last task of this step. Do not start the next step, merge, deploy or turn a flag on.
> 7. Finish with the "Done when" list and the real command output, then a short Arabic report: what works, how to see it, what is still off, what you need from the owner.
