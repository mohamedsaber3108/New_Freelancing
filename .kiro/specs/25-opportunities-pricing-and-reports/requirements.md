# Requirements: Opportunities pricing and reports

Step 3.3. Priority: P1. Goal: Better chances and better prices from real data.

## Requirement 1: Matched projects
1. Anyone SHALL browse and search all open requests, and the ranked list that exists today stays free. "Matched for you" is a new, explained pick by Dalel: 3 picks a month for Free and unlimited for Pro and Max, each with reasons, a confidence word and "not for me" with a reason that changes later picks.
## Requirement 2: Alerts
1. Instant alerts for Pro and Max, a daily digest for Free. Quiet hours and one switch per type. Instant means in the app within a minute, plus the channels the user turned on.
## Requirement 3: Skills in demand
1. The board SHALL count open requests and accepted proposals per skill cluster for 30 and 90 days, with trend. A skill SHALL be hidden under 5 requests. No outside or invented number.
## Requirement 4: Price and scope
1. THE SYSTEM SHALL remove invented numbers from `finance/pricing.py::pricing_intelligence` (win rate 62, availability 0.7, computed percentile, fixed USD).
2. For a request, the tool SHALL give scope, deliverables, exclusions, revision count, milestones and a price range with its reasons. The basis is shown: "14 similar accepted offers" or "your rate x estimated hours", never mixed currencies.
3. The market-price panel that exists today (p25, median, p75 with sample size) SHALL stay free. The paid part is the scope and price for one project.
4. With fewer than 10 similar offers, it SHALL use the freelancer's rate and hours and say so.
## Requirement 5: Follow-ups (Max)
1. Dalel SHALL suggest a follow-up when an offer was seen without an answer for 3 days, after delivery without a reply, and 30 days after a finished project. One per offer, at most 2 a week for the same client, sent after a tap. The client can stop them.
## Requirement 6: Weekly report (Max)
1. Every Sunday: what Dalel did, offers sent, seen and won, money received and waiting, one weakness with a fix, and 3 next steps. A week with no activity gets a short useful message, not zeros.
