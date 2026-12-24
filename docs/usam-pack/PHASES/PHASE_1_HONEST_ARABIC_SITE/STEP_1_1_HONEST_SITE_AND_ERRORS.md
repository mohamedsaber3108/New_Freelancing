# خطوة 1.1: نشيل أي حالة مخترعة

**ليه:** صفحة الحالة بتقول إن فيه عطل وهو مفيش، والزائر بيشوف رسالة خطأ تقنية. ده بيكسر الثقة قبل أي تسعير.

**السبيك:** `.kiro/specs/31-honest-site-and-errors/`

## الخطوات الصغيرة

| # | هيتعمل إيه | رقم المهمة في `tasks.md` |
|---|---|---|
| 1 | اختبارات تثبت العيوب قبل التصليح | 1 |
| 2 | صفحة حالة من فحص حقيقي | 2 |
| 3 | شيل المخاطرة الثابتة والأصفار ورسالة النجاح الوهمية | 3, 4 |
| 4 | الزائر يروح لصفحة الدخول ويرجع مكانه | 5 |
| 5 | رسايل خطأ مفهومة، وسوق فاضي بكلام صادق | 6, 7 |
| 6 | الكوكيز والهيدر على الموبايل | 8 |

## مش مسموح في الخطوة دي

- تصميم جديد، أو صفحة حالة من خدمة خارجية.
- أي ملف بره القايمة اللي في `tools/steps.json`.
- مكتبات جديدة مسموحة: ولا واحدة.

## تتأكد بنفسك إزاي

افتح `/status` من غير حساب، وبعدها `/client`.

## البرومبت (انسخه لـ Kiro)

> You are working on step 1.1 only: Honest site and errors.
>
> Read `.kiro/steering/scope-guard.md`, `.kiro/steering/pricing-and-plans.md` and the three files in `.kiro/specs/31-honest-site-and-errors/`. Goal: Remove every invented state and broken first impression from the live site.
>
> 1. First answer in 10 lines or fewer, before any code: what already exists on `main` for this step, what is missing, and which files you will change. If something on `main` is already better than the spec, keep it and mark the task "already covered" with the file and test.
> 2. Do the tasks in `tasks.md` in order, one PR for one task or two small ones. Branch: `freelancing/31-t<task>-<short-name>`.
> 3. For money, access or limits, write the failing test first.
> 4. Before each PR run `python3 docs/usam-pack/tools/scope_check.py --step 1.1`. If it fails, split or remove. Do not edit `steps.json` to make it pass.
> 5. Mark `[x]` only with a commit and a test name beside the line.
> 6. Stop after the last task of this step. Do not start the next step, merge, deploy or turn a flag on.
> 7. Finish with the "Done when" list and the real command output, then a short Arabic report: what works, how to see it, what is still off, what you need from the owner.
