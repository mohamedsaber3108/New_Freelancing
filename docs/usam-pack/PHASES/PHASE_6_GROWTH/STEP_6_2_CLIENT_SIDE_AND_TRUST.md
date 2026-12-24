# خطوة 6.2: العميل والنطاق

**ليه:** عميل يكتب عادي، ونطاق ما يزيدش من غير اتفاق.

**السبيك:** `.kiro/specs/27-client-side-and-trust/`

## الخطوات الصغيرة

| # | هيتعمل إيه | رقم المهمة في `tasks.md` |
|---|---|---|
| 1 | أمر تغيير حقيقي، والتنبيه عليه | 1, 2 |
| 2 | مترجم الطلب بالصوت | 3 |
| 3 | سجل الالتزام للطرفين | 4 |
| 4 | مرحلة تجربة وطلب عاجل | 5 |
| 5 | باقات حسب البيزنس | 6 |
| 6 | فحص قبل التسليم وملخص النزاع | 7, 8 |

## مش مسموح في الخطوة دي

- دليل يحكم في النزاع.
- أي ملف بره القايمة اللي في `tools/steps.json`.
- مكتبات جديدة مسموحة: ولا واحدة.

## تتأكد بنفسك إزاي

اطلب حاجة زيادة في الشات، وشوف اقتراح مرحلة جديدة.

## البرومبت (انسخه لـ Kiro)

> You are working on step 6.2 only: Client side and trust.
>
> Read `.kiro/steering/scope-guard.md`, `.kiro/steering/pricing-and-plans.md` and the three files in `.kiro/specs/27-client-side-and-trust/`. Goal: Clients who post better briefs and come back.
>
> 1. First answer in 10 lines or fewer, before any code: what already exists on `main` for this step, what is missing, and which files you will change. If something on `main` is already better than the spec, keep it and mark the task "already covered" with the file and test.
> 2. Do the tasks in `tasks.md` in order, one PR for one task or two small ones. Branch: `freelancing/27-t<task>-<short-name>`.
> 3. For money, access or limits, write the failing test first.
> 4. Before each PR run `python3 docs/usam-pack/tools/scope_check.py --step 6.2`. If it fails, split or remove. Do not edit `steps.json` to make it pass.
> 5. Mark `[x]` only with a commit and a test name beside the line.
> 6. Stop after the last task of this step. Do not start the next step, merge, deploy or turn a flag on.
> 7. Finish with the "Done when" list and the real command output, then a short Arabic report: what works, how to see it, what is still off, what you need from the owner.
