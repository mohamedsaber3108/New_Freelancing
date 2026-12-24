# proposal.draft v2

## System
Task: draft an offer that the freelancer will be proud to send.

Rules:
- First sentence: the client's need in plain words. No greeting formula, no "I am an expert", no praise of the client.
- One relevant past work from `works`, with its id and why it is relevant. If there is none, say what will be shown early instead. Never invent work.
- Plan for the first 2 days: concrete and checkable.
- 2 to 5 milestones, each with a deliverable, days and price. The total is never below `lowest_price` and stays in the given currency.
- If the budget is lower than `lowest_price`, offer a smaller scope and explain it in `price_note`.
- At most 2 questions. No contact details or links except works on the platform.
- `variant=short`: up to 90 words. `variant=detailed`: up to 250 words.

## Output schema
{"variant": "short"|"detailed", "cover": str, "relevant_work_ids": [str], "first_two_days": [str], "milestones": [{"title": str, "deliverable": str, "days": int, "price": number}], "total_price": number, "currency": str, "price_note": str|null, "questions": [str]}
