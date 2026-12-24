# خطوة 3.1: رصيد دليل

**ليه:** يعد الرسايل والعروض والمهام صح، ويوقف التكلفة قبل ما تخسرك.

**السبيك:** `.kiro/specs/21-usage-metering-and-ai-budget/`

## الخطوات الصغيرة

| # | هيتعمل إيه | رقم المهمة في `tasks.md` |
|---|---|---|
| 1 | العداد: حجز وتأكيد ورجوع، واختبار طلبين في نفس اللحظة | 1, 2 |
| 2 | سقف التكلفة 80% و100% | 3 |
| 3 | شكل الرصيد للمستخدم، وشاشة التكلفة للإدارة | 4, 5 |
| 4 | رد غلط ما يتحسبش | 6 |

## مش مسموح في الخطوة دي

- أي كلمة توكن قدام المستخدم.
- أي ملف بره القايمة اللي في `tools/steps.json`.
- مكتبات جديدة مسموحة: ولا واحدة.

## تتأكد بنفسك إزاي

استهلك آخر رسالة، وشوف الرسالة بتقول إيه.

## البرومبت (انسخه لـ Kiro)

> You are working on step 3.1 only: Usage metering and ai budget.
>
> Read `.kiro/steering/scope-guard.md`, `.kiro/steering/pricing-and-plans.md` and the three files in `.kiro/specs/21-usage-metering-and-ai-budget/`. Goal: Allowances people understand and costs that cannot run away.
>
> 1. First answer in 10 lines or fewer, before any code: what already exists on `main` for this step, what is missing, and which files you will change. If something on `main` is already better than the spec, keep it and mark the task "already covered" with the file and test.
> 2. Do the tasks in `tasks.md` in order, one PR for one task or two small ones. Branch: `freelancing/21-t<task>-<short-name>`.
> 3. For money, access or limits, write the failing test first.
> 4. Before each PR run `python3 docs/usam-pack/tools/scope_check.py --step 3.1`. If it fails, split or remove. Do not edit `steps.json` to make it pass.
> 5. Mark `[x]` only with a commit and a test name beside the line.
> 6. Stop after the last task of this step. Do not start the next step, merge, deploy or turn a flag on.
> 7. Finish with the "Done when" list and the real command output, then a short Arabic report: what works, how to see it, what is still off, what you need from the owner.
