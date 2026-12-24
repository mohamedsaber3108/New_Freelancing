# خطوة 1.3: مساحة العميل

**ليه:** العميل هو اللي بيدفع، ولما يدخل بيلاقي صفحة فاضية. البيانات موجودة، والصفحات بس مش بتناديها.

**السبيك:** `.kiro/specs/33-client-workspace-real/`

## الخطوات الصغيرة

| # | هيتعمل إيه | رقم المهمة في `tasks.md` |
|---|---|---|
| 1 | اختبارات إن محدش يشوف حاجة غيره | 1 |
| 2 | الصفحة الرئيسية: إيه المطلوب منك دلوقتي | 2, 3 |
| 3 | الطلبات والمشاريع والترشيحات | 4, 5 |
| 4 | الشهري والمجموعة الخاصة والإعدادات | 6 |
| 5 | الصفحات المكررة تتحول للكتالوج | 7 |
| 6 | البيزنس، وتحديث جدول الصفحات، وتجربة كاملة | 8, 9, 10 |

## مش مسموح في الخطوة دي

- كتالوج تاني جوه الحساب، أو رسوم بيانية.
- أي ملف بره القايمة اللي في `tools/steps.json`.
- مكتبات جديدة مسموحة: ولا واحدة.

## تتأكد بنفسك إزاي

ادخل بحساب عميل عنده مشروع. لازم تشوف المشروع والمطلوب منك في أول شاشة.

## البرومبت (انسخه لـ Kiro)

> You are working on step 1.3 only: Client workspace real.
>
> Read `.kiro/steering/scope-guard.md`, `.kiro/steering/pricing-and-plans.md` and the three files in `.kiro/specs/33-client-workspace-real/`. Goal: A client who signs in finds their work.
>
> 1. First answer in 10 lines or fewer, before any code: what already exists on `main` for this step, what is missing, and which files you will change. If something on `main` is already better than the spec, keep it and mark the task "already covered" with the file and test.
> 2. Do the tasks in `tasks.md` in order, one PR for one task or two small ones. Branch: `freelancing/33-t<task>-<short-name>`.
> 3. For money, access or limits, write the failing test first.
> 4. Before each PR run `python3 docs/usam-pack/tools/scope_check.py --step 1.3`. If it fails, split or remove. Do not edit `steps.json` to make it pass.
> 5. Mark `[x]` only with a commit and a test name beside the line.
> 6. Stop after the last task of this step. Do not start the next step, merge, deploy or turn a flag on.
> 7. Finish with the "Done when" list and the real command output, then a short Arabic report: what works, how to see it, what is still off, what you need from the owner.
