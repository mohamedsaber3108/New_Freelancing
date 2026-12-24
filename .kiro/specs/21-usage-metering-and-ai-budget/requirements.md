# Requirements: Usage metering and ai budget

Step 3.1. Priority: P1. Goal: Allowances people understand and costs that cannot run away.

## Requirement 1: Units
1. THE SYSTEM SHALL sell three clear units: message, prepared application, smart task. Tokens are internal only.
2. One application = understanding the request, the draft (and the second version for Max) and sending. A failed or refused AI answer SHALL cost the user nothing.
## Requirement 2: Correct counting
1. Usage SHALL be reserved before the call and committed or released after it, in one row-locked operation, idempotent by request id. Two parallel calls SHALL never go past the limit.
2. A period follows the billing period. Free follows the calendar month in Cairo.
3. Max SHALL carry unused units to the next period only, up to one month's allowance. Carried units are used first.
## Requirement 3: Cost ceiling
1. Each plan SHALL have a monthly model-cost ceiling in USD (`ai_cost_cap_usd`: free 0.05, pro 0.70, max 1.60, and 2.10 for Max with carried units). It works together with the existing user, engine and global budgets.
2. At 80% THE SYSTEM SHALL use the cheaper configured path. At 100% it uses the deterministic answer, tells the user, and never fails the page.
3. Staff SHALL see cost per plan, engine and user, and an alert when the average passes 50% of the ceiling.
## Requirement 4: Clear to the user
1. Each Dalel screen SHALL show what the action will use and what is left. At 80% and 100% it says when the allowance resets.
