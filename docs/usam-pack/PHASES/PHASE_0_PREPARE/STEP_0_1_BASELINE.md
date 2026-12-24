# خطوة 0.1: التجهيز

**ليه:** Kiro لازم يعرف نقطة البداية، ويحط الحزمة في مكانها، من غير ما يكتب أي ميزة.

## الخطوات الصغيرة

| # | هيتعمل إيه |
|---|---|
| 1 | يحط `.kiro/` في جذر الريبو، وباقي الحزمة في `docs/usam-pack/` |
| 2 | يشغل كل الاختبارات مرة، ويكتب الأرقام |
| 3 | يكتب إيه اتغير في `main` بعد `c7858cf` |
| 4 | يضيف فحص الحدود في CI |

## مش مسموح في الخطوة دي

- أي تعديل في كود المنصة، حتى لو لقى عيب. يكتبه بس.

## تتأكد بنفسك إزاي

فيه PR واحد، كله ملفات توثيق وسطر CI، وملف `BASELINE.md` فيه أرقام.

## البرومبت (انسخه لـ Kiro)

> You are preparing the repository for the USAM pack. Write no product code in this step.
>
> 1. Pull `main`. This pack was checked against `c7858cf`. List later commits that touch billing, plans, AI, proposals, matching, client pages or translations.
> 2. Specs 01 to 15 are finished work. If one of their items is still open on PR #75 or in `docs/closeout/REMAINING.md`, list it under "Open from before" and do not start it.
> 3. Merge `.kiro/` into the repository root. Copy every other folder of the pack into `docs/usam-pack/`.
> 4. Run `python3 docs/usam-pack/catalog/validate.py`, `python3 docs/usam-pack/catalog/economics.py`, and the full backend and frontend suites once. Write the real counts in `docs/usam-pack/BASELINE.md`.
> 5. Add a CI job that reads the step number from the PR title (`[step 2.1]`) and runs `python3 docs/usam-pack/tools/scope_check.py --step <number> --base origin/main` with full git history. A PR title without a step number or with `[step 0.1]` skips the job with a notice. Check that the title matches `^\[step [0-9]\.[0-9]\]` and pass the number through an environment variable, never inside the shell text.
> 6. Open one PR. Do not merge or deploy. Send a short Arabic report and stop.
