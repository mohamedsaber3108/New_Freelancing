# Requirements: Dalel applies for you

Step 4.2. Priority: P1. Goal: Apply on the user's terms, without spam.

## Requirement 1: The user's rules
1. The user SHALL set, per specialty: lowest price and currency, project sizes, working hours available, words or client types to avoid, daily maximum (default 3, at most 10), and mode: "ask me each time" (default) or "send within my rules".
2. "Send within my rules" SHALL be possible only after 5 applications approved by hand, and SHALL pause itself after 3 rejections in a row, on a complaint, or if the profile is unavailable.
## Requirement 2: Fixed rules in code
1. Dalel SHALL never go below the lowest price, never claim a skill, client or number that is not in the profile, never accept or sign, and never contact outside the platform. These are code checks after the model answer, not only prompt text.
2. Proposals sent by Dalel SHALL be labelled "Prepared with Dalel" to the client.
## Requirement 3: Quality over quantity
1. Dalel SHALL apply only at match score 60 or more, with a reason. It SHALL tell the user which strong projects it skipped and why.
2. A proposal SHALL have: the client's need in one line, one relevant piece of work, a plan for the first 2 days, price and milestones, and at most 2 questions. No generic opening.
3. Max SHALL get a short and a detailed version and choose one, or let the rule choose.
4. A near-duplicate of the user's last 20 proposals (similarity over 0.9) SHALL be rewritten or held.
5. The draft helper that Free users have today (built without a model) SHALL stay free.
## Requirement 4: Fair to clients and new talent
1. When a request has 15 qualified proposals, THE SYSTEM SHALL stop automatic applications to it (admin setting). Manual ones follow the existing rules.
2. Of these places, 3 SHALL be kept until 24 hours after posting for qualified people with no completed project.
3. A paid plan SHALL never raise the match score.
