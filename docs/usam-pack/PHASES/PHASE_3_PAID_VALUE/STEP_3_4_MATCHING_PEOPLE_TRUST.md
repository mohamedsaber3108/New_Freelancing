# خطوة 3.4: ترشيح أقل وأحسن

**ليه:** 3 إجابات بدل نسبة واحدة: يقدر؟ يناسبه؟ هيترد عليه؟

**السبيك:** `.kiro/specs/34-matching-people-trust/`

## الخطوات الصغيرة

| # | هيتعمل إيه | رقم المهمة في `tasks.md` |
|---|---|---|
| 1 | خدمة ترتيب واحدة، ونتيجة النهارده محفوظة كاختبار | 1 |
| 2 | الإجابات التلاتة | 2 |
| 3 | مش ليا، وسبب الرفض | 3 |
| 4 | مكان للجديد، وتصفح من غير أسماء | 4, 5 |
| 5 | تجربة على القديم قبل أي تغيير، وتقرير العدالة | 6, 7 |
| 6 | تجربة الفهم العربي على جنب | 8 |

## مش مسموح في الخطوة دي

- موديل جديد على الموقع، أو باقة بتزود الترتيب.
- أي ملف بره القايمة اللي في `tools/steps.json`.
- مكتبات جديدة مسموحة: ولا واحدة.

## تتأكد بنفسك إزاي

كل فرصة عليها سبب وحاجة ناقصة. مفيش نسبة مئوية لوحدها.

## البرومبت (انسخه لـ Kiro)

> You are working on step 3.4 only: Matching people trust.
>
> Read `.kiro/steering/scope-guard.md`, `.kiro/steering/pricing-and-plans.md` and the three files in `.kiro/specs/34-matching-people-trust/`. Goal: Fewer, better matches with reasons both sides believe.
>
> 1. First answer in 10 lines or fewer, before any code: what already exists on `main` for this step, what is missing, and which files you will change. If something on `main` is already better than the spec, keep it and mark the task "already covered" with the file and test.
> 2. Do the tasks in `tasks.md` in order, one PR for one task or two small ones. Branch: `freelancing/34-t<task>-<short-name>`.
> 3. For money, access or limits, write the failing test first.
> 4. Before each PR run `python3 docs/usam-pack/tools/scope_check.py --step 3.4`. If it fails, split or remove. Do not edit `steps.json` to make it pass.
> 5. Mark `[x]` only with a commit and a test name beside the line.
> 6. Stop after the last task of this step. Do not start the next step, merge, deploy or turn a flag on.
> 7. Finish with the "Done when" list and the real command output, then a short Arabic report: what works, how to see it, what is still off, what you need from the owner.
