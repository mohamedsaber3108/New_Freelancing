# خطوة 4.2: دليل بيقدم عنك

**ليه:** يقدم بشروطك، ومن غير إزعاج للعملاء.

**السبيك:** `.kiro/specs/23-dalel-applies-for-you/`

## الخطوات الصغيرة

| # | هيتعمل إيه | رقم المهمة في `tasks.md` |
|---|---|---|
| 1 | طريق إرسال واحد للعروض | 1 |
| 2 | شاشة شروطك | 2 |
| 3 | التقديم من حدث الطلب مرة واحدة | 3 |
| 4 | أقل سعر والكلام المكرر | 4 |
| 5 | نسختين للعرض | 5 |
| 6 | سقف العروض وأماكن الجداد | 6 |
| 7 | الإرسال الآلي بعد 5 موافقات، والشكوى والإيقاف | 7, 8, 9 |

## مش مسموح في الخطوة دي

- تقديم على مواقع تانية.
- أي ملف بره القايمة اللي في `tools/steps.json`.
- مكتبات جديدة مسموحة: ولا واحدة.

## تتأكد بنفسك إزاي

حط أقل سعر 2,000، وطلب بـ 1,000. دليل ما يقدمش.

## البرومبت (انسخه لـ Kiro)

> You are working on step 4.2 only: Dalel applies for you.
>
> Read `.kiro/steering/scope-guard.md`, `.kiro/steering/pricing-and-plans.md` and the three files in `.kiro/specs/23-dalel-applies-for-you/`. Goal: Apply on the user's terms, without spam.
>
> 1. First answer in 10 lines or fewer, before any code: what already exists on `main` for this step, what is missing, and which files you will change. If something on `main` is already better than the spec, keep it and mark the task "already covered" with the file and test.
> 2. Do the tasks in `tasks.md` in order, one PR for one task or two small ones. Branch: `freelancing/23-t<task>-<short-name>`.
> 3. For money, access or limits, write the failing test first.
> 4. Before each PR run `python3 docs/usam-pack/tools/scope_check.py --step 4.2`. If it fails, split or remove. Do not edit `steps.json` to make it pass.
> 5. Mark `[x]` only with a commit and a test name beside the line.
> 6. Stop after the last task of this step. Do not start the next step, merge, deploy or turn a flag on.
> 7. Finish with the "Done when" list and the real command output, then a short Arabic report: what works, how to see it, what is still off, what you need from the owner.
