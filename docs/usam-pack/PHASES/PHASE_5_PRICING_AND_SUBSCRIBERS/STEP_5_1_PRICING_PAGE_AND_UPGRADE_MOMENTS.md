# خطوة 5.1: صفحة الأسعار

**ليه:** تعرض بس اللي شغال، وتقرا من الداتا.

**السبيك:** `.kiro/specs/20-pricing-page-and-upgrade-moments/`

## الخطوات الصغيرة

| # | هيتعمل إيه | رقم المهمة في `tasks.md` |
|---|---|---|
| 1 | الداتا العامة | 1 |
| 2 | تبويبين وجدول وموبايل | 2 |
| 3 | جزء في الرئيسية، والشروط الواضحة | 3, 4 |
| 4 | العرض في وقته | 5 |
| 5 | صفحة باقتي والإلغاء | 6 |
| 6 | جوجل والسرعة والتجربة | 7, 8 |

## مش مسموح في الخطوة دي

- عداد تنازلي، 'الأكثر مبيعاً'، أو كلمة 'قريباً'.
- أي ملف بره القايمة اللي في `tools/steps.json`.
- مكتبات جديدة مسموحة: ولا واحدة.

## تتأكد بنفسك إزاي

كل علامة صح في الجدول، اضغط عليها واتأكد إنها شغالة.

## البرومبت (انسخه لـ Kiro)

> You are working on step 5.1 only: Pricing page and upgrade moments.
>
> Read `.kiro/steering/scope-guard.md`, `.kiro/steering/pricing-and-plans.md` and the three files in `.kiro/specs/20-pricing-page-and-upgrade-moments/`. Goal: A pricing page that promises only what works.
>
> 1. First answer in 10 lines or fewer, before any code: what already exists on `main` for this step, what is missing, and which files you will change. If something on `main` is already better than the spec, keep it and mark the task "already covered" with the file and test.
> 2. Do the tasks in `tasks.md` in order, one PR for one task or two small ones. Branch: `freelancing/20-t<task>-<short-name>`.
> 3. For money, access or limits, write the failing test first.
> 4. Before each PR run `python3 docs/usam-pack/tools/scope_check.py --step 5.1`. If it fails, split or remove. Do not edit `steps.json` to make it pass.
> 5. Mark `[x]` only with a commit and a test name beside the line.
> 6. Stop after the last task of this step. Do not start the next step, merge, deploy or turn a flag on.
> 7. Finish with the "Done when" list and the real command output, then a short Arabic report: what works, how to see it, what is still off, what you need from the owner.
