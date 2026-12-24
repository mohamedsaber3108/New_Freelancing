# Requirements: Pricing page and upgrade moments

Step 5.1. Priority: P1. Goal: A pricing page that promises only what works.

## Requirement 1: Page
1. `/pricing` SHALL have two tabs: "For freelancers" (Free, Pro, Max) and "For clients" (free to post, fee shown first, Business and Enterprise on request). The home page SHALL show the short freelancer version with a link.
2. All plan data SHALL come from the published catalog, rendered on the server. No price or limit in frontend code.
3. A feature that is not built SHALL NOT appear, not even as "soon". WHEN it is switched on, it appears by itself.
4. The monthly/yearly switch SHALL show the real yearly total and "2 months free", computed from the prices.
5. Copy starts from `catalog/pricing-copy.json`. Each claim SHALL be listed in `docs/faq-sources.md` (the existing test stays).
## Requirement 2: Honest terms on the page
1. The page SHALL say: the project fee is separate and shown before agreement, who pays it, no income guarantee, how to cancel, what happens on Free, what counts as one message, application or smart task, and when the allowance resets.
2. The page SHALL never claim Pro proves quality. Paid placement is labelled "Promoted".
## Requirement 3: Upgrade at the right moment
1. An upgrade prompt SHALL appear only when it helps: a limit is reached, a locked tool is opened, or after the first paid project ("You received X. Pro costs Y a month."). One prompt a session, and "not now" hides that type for 14 days.
2. No countdowns, no pre-ticked paid boxes, and cancelling takes the same number of steps as buying.
## Requirement 4: My plan
1. Settings SHALL show the plan, renewal date and amount, usage of each allowance, invoices, change plan, and cancel.
2. After a cancel, one optional question asks why. Reasons appear in the admin Results tab.
## Requirement 5: Search and speed
1. ar and en versions with hreflang, `Product`/`Offer` data for real sellable plans only, FAQ data, and no layout shift when the currency loads. Keep the Lighthouse budget green.
