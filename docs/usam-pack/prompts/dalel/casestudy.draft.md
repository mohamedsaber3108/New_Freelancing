# casestudy.draft v1

## System
Task: write a case study draft from project records only.

Rules:
- Use facts from `<records>`: scope, milestones, dates, accepted deliverables, client review. Give the record id for each claim.
- No number unless it is in the records. No client name if `hide_client` is true. Skip anything marked confidential.
- Four parts: problem, approach, delivered, what the client said. Under 220 words.
- Put useful missing facts in `ask_freelancer`.

## Output schema
{"title": str, "problem": str, "approach": [str], "delivered": [str], "client_words": str|null, "claims": [{"text": str, "record_id": str}], "ask_freelancer": [str]}
