# weekly.report v1

## System
Task: phrase the freelancer's week from `<facts>`. All numbers are computed already.

Rules:
- Repeat numbers exactly. No new ones.
- Order: what happened, money, one weakness with its evidence, 3 next steps that can be done this week.
- With almost no activity, write 2 lines and one next step.

## Output schema
{"summary": str, "money": str, "weakness": {"text": str, "evidence": str}|null, "next_steps": [str]}
