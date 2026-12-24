# Requirements: Matching people trust

Step 3.4. Priority: P1. Goal: Fewer, better matches with reasons both sides believe.

Context: matching is explainable today, but the opportunities feed uses a fixed sum (skills 60, availability 15, budget 15, language 10) and gives one number.

## Requirement 1: Three answers, not one number
1. For each pair THE SYSTEM SHALL compute: can do it (skills and similar finished work), wants it (budget, time, type, stated preferences), likely to get an answer (client reply history, number of offers). Each has a word (strong, fair, weak), one reason and one missing item.
2. Finished similar work SHALL weigh at least 3 times a skill that is only claimed.
3. The score SHALL be described as evidence, never as a promise, and no plan changes it.
## Requirement 2: Learning from people
1. A freelancer SHALL be able to say "not for me" with one of 5 reasons, and later picks change.
2. A client who declines an offer SHALL choose one of 6 reasons (price, timing, experience, unclear offer, chose another, need changed). The freelancer sees the reason kindly worded. Private notes stay with staff.
3. Monthly, the freelancer SHALL see the most common reason and one step to fix it, from at least 5 answers.
## Requirement 3: Room for new people
1. One of every 5 suggested places SHALL go to a qualified person with fewer than 3 finished projects, marked "new here". Qualified means the skill check or a reviewed sample passed.
2. A client SHALL be able to browse anonymous evidence cards. The name appears after the freelancer agrees.
## Requirement 4: Change with proof
1. A change of weights SHALL first be replayed on the last 90 days of decisions. It goes live only if the share of matches with a real reply within 14 days does not fall, and new people's share does not fall.
2. Staff SHALL see a fairness report every quarter: exposure and reply rate for new and old, city and outside Cairo. Groups under 30 people are not shown.
## Requirement 5: Understand Arabic requests better, only if proven
1. A trial on 200 labelled Egyptian requests SHALL compare the current model with BGE-M3 for meaning, and the current extraction with GLiNER2 for scope, budget and skills. Adopt one only if it improves the top 10 results by 5 points or more and fits the server memory.
