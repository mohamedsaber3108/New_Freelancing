# خطوة 5.2: نحافظ على المشترك

**ليه:** نوري المشترك كسب كام، ونفكره قبل التجديد، ونسيبه يوقف شهر.

**السبيك:** `.kiro/specs/35-subscription-care/`

## الخطوات الصغيرة

| # | هيتعمل إيه | رقم المهمة في `tasks.md` |
|---|---|---|
| 1 | دفعت كام وكسبت كام | 1 |
| 2 | تذكير التجديد | 2 |
| 3 | إيقاف ورجوع | 3 |
| 4 | الإلغاء بضغطة | 4 |
| 5 | استرجاع السنوي | 5 |
| 6 | عرض بعد أول فلوس | 6 |

## مش مسموح في الخطوة دي

- إخفاء زرار الإلغاء، أو خصم دايم.
- أي ملف بره القايمة اللي في `tools/steps.json`.
- مكتبات جديدة مسموحة: ولا واحدة.

## تتأكد بنفسك إزاي

الإلغاء عدد ضغطاته زي الاشتراك.

## البرومبت (انسخه لـ Kiro)

> You are working on step 5.2 only: Subscription care.
>
> Read `.kiro/steering/scope-guard.md`, `.kiro/steering/pricing-and-plans.md` and the three files in `.kiro/specs/35-subscription-care/`. Goal: Keep subscribers because it is worth it.
>
> 1. First answer in 10 lines or fewer, before any code: what already exists on `main` for this step, what is missing, and which files you will change. If something on `main` is already better than the spec, keep it and mark the task "already covered" with the file and test.
> 2. Do the tasks in `tasks.md` in order, one PR for one task or two small ones. Branch: `freelancing/35-t<task>-<short-name>`.
> 3. For money, access or limits, write the failing test first.
> 4. Before each PR run `python3 docs/usam-pack/tools/scope_check.py --step 5.2`. If it fails, split or remove. Do not edit `steps.json` to make it pass.
> 5. Mark `[x]` only with a commit and a test name beside the line.
> 6. Stop after the last task of this step. Do not start the next step, merge, deploy or turn a flag on.
> 7. Finish with the "Done when" list and the real command output, then a short Arabic report: what works, how to see it, what is still off, what you need from the owner.
