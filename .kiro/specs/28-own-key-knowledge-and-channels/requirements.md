# Requirements: Own key knowledge and channels

Step 4.3. Priority: P2. Goal: More power for Dalel without building a model.

## Requirement 1: Own API key
1. Pro and Max SHALL connect a key from a supported provider. It is tested once, encrypted, never shown again, never logged, and removable at once. Only the last 4 characters are visible.
2. With an own key, messages and smart tasks do not use the plan allowance. Safety rules, approvals and daily application limits stay the same. If the key fails, Dalel asks before using the plan allowance.
3. Only providers in a fixed list are allowed. No custom URL.
4. The user SHALL set a daily spending limit for the key (default 1 USD) and a stop button. Reaching the limit stops calls until the next day.
## Requirement 2: Knowledge
1. Dalel SHALL answer platform questions from approved help articles, fee rules, contract clauses and the programme, with links. Staff can see questions without an answer and turn them into articles.
2. Users MAY upload CV, past offers or a style guide for their own use. Files stay private, are scanned, and can be deleted with their index.
## Requirement 3: Channels
1. Telegram first: link by a one-time code, alerts, approve or skip an application, stop. Any action with money or contracts opens the site.
2. WhatsApp stays notifications only, through the existing opt-in.
## Requirement 4: Open source
1. Only the tools in `00_DECISIONS/04_OPEN_SOURCE_DECISIONS_AR.md` marked "use now" may be added. Each needs a pinned version, licence file check and an entry in `docs/dependencies.md`.
