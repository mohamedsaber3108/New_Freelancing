---
inclusion: always
---
# Scope guard

- One step at a time. The owner names the step. Its file is in `docs/usam-pack/PHASES/`, its limits are in `docs/usam-pack/tools/steps.json`.
- Change only what the step needs. No refactor, rename, redesign, new page, new library or "while I am here" fix.
- A good idea or a defect outside the step goes in `docs/usam-pack/IDEAS_LATER.md` in two lines: what and where. A security or money defect also goes at the top of the PR text. Do not build it.
- Start from what exists. Search before you create. If the current code is better than the spec, keep it and say so.
- One PR: one or two tasks, at most 800 changed lines and 30 files. The title starts with `[step X.Y]`.
- Run `python3 docs/usam-pack/tools/scope_check.py --step X.Y` before every PR. Never edit its limits to pass. If the step really needs another file, stop and ask the owner in one sentence.
- Speed is a limit too: LCP 2.5 s, CLS 0.1 and script 200 KB on the public pages in `lighthouserc.json`. New list endpoints have a query-count test and paging. No loop that queries the database.
- After a failed test, run only the failing tests until they pass. Run the full suite once at the end of the step.
- After two failed attempts at the same problem, stop and paste the exact error.
- Never merge, deploy, turn on a flag, delete data, skip a test or write an invented number.
- Finish the step, report in Arabic, and stop.
