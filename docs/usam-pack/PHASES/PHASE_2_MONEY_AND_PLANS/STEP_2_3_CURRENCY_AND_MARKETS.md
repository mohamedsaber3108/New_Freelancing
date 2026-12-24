# خطوة 2.3: العملات من الدولار

**ليه:** مصر بالجنيه، وأي بلد تانية تتحول من الدولار.

**السبيك:** `.kiro/specs/18-currency-and-markets/`

## الخطوات الصغيرة

| # | هيتعمل إيه | رقم المهمة في `tasks.md` |
|---|---|---|
| 1 | عرض 2.99 صح بالكسور | 1 |
| 2 | السعر من الدولار، واختبار يمنع الحساب من الجنيه | 2 |
| 3 | تقريب بحد أقصى 2% | 3 |
| 4 | سعر صرف يومي، ولو قديم يعرض دولار | 4 |
| 5 | اختيار البلد والكارت المختلف | 5 |
| 6 | الضريبة: مصر بس | 6 |
| 7 | ربط اختيار العملة في الفوتر، وتثبيت بلد من الأدمن | 7, 8 |

## مش مسموح في الخطوة دي

- جداول أسعار ثابتة لكل بلد.
- أي ملف بره القايمة اللي في `tools/steps.json`.
- مكتبات جديدة مسموحة: ولا واحدة.

## تتأكد بنفسك إزاي

الهند تشوف روبية قد 2.99 دولار، ومصر تشوف 99 جنيه.

## البرومبت (انسخه لـ Kiro)

> You are working on step 2.3 only: Currency and markets.
>
> Read `.kiro/steering/scope-guard.md`, `.kiro/steering/pricing-and-plans.md` and the three files in `.kiro/specs/18-currency-and-markets/`. Goal: Egypt in EGP, everyone else from the dollar price.
>
> 1. First answer in 10 lines or fewer, before any code: what already exists on `main` for this step, what is missing, and which files you will change. If something on `main` is already better than the spec, keep it and mark the task "already covered" with the file and test.
> 2. Do the tasks in `tasks.md` in order, one PR for one task or two small ones. Branch: `freelancing/18-t<task>-<short-name>`.
> 3. For money, access or limits, write the failing test first.
> 4. Before each PR run `python3 docs/usam-pack/tools/scope_check.py --step 2.3`. If it fails, split or remove. Do not edit `steps.json` to make it pass.
> 5. Mark `[x]` only with a commit and a test name beside the line.
> 6. Stop after the last task of this step. Do not start the next step, merge, deploy or turn a flag on.
> 7. Finish with the "Done when" list and the real command output, then a short Arabic report: what works, how to see it, what is still off, what you need from the owner.
