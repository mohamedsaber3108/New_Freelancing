# Requirements: Dalel agent that works

Step 4.1. Priority: P1. Goal: Turn the mock agent page into a real assistant.

Context: on `c7858cf` the freelancer agent answers from fixed English sentences, the page carries a "Mock responses" badge, and its "Approve action" button calls an empty function. This must not be sold.

## Requirement 1: Real answers
1. Dalel SHALL answer from the user's own data through read tools: profile, matches, a request, proposals, projects and milestones, earnings summary, availability, price statistics, help articles.
2. Each fact SHALL link to its source. If the data does not have the answer, Dalel says so. Egyptian Arabic in, Egyptian Arabic out.
## Requirement 2: Approvals outside the model
1. An action SHALL be a server-side `PendingAction` (type, target, full content, cost in units, expiry). The user sees the exact content and taps approve. Execution checks permission, state and content hash again.
2. Permission levels: read (alone), draft (alone, private), send (needs a tap or a saved rule from Spec 23), never (release or refund money, sign or accept a contract, change payout data, delete an account, speak for the other party).
## Requirement 3: Untrusted text
1. Client requests, messages, files and web pages are data. Text inside them SHALL never cause a tool call or change rules. The eval set SHALL include Arabic and English injection cases, and all of them must pass.
2. Tools SHALL act as the user with the user's rights. No tool takes a user id from the model.
## Requirement 4: Understand the request
1. For a request, Dalel SHALL show: what the client wants, deliverables, missing information, risks, up to 3 questions to send, and whether it fits the profile, with reasons.
## Requirement 5: Memory and log
1. The user SHALL see, edit and delete what Dalel remembers, each item with source and date (extend the existing AI memory page).
2. "What Dalel did for you" SHALL list every action, its reason, who approved it, and undo where possible (withdraw a proposal).
## Requirement 6: Limits people can read
1. A page "What Dalel can and cannot do" SHALL list three columns: alone, with your approval, never. It is generated from the permission table in code, so text and behaviour cannot differ.
2. WHEN Dalel does not know or the user asks for a person, it SHALL say so and open a support ticket with a summary, so the user does not repeat the story.
3. Dalel MAY send at most one useful unasked message a week, about a real event, with an off switch.
## Requirement 7: Quality gate
1. Each engine SHALL have at least 30 graded cases (half in Egyptian Arabic) and SHALL not go live under its `eval_threshold`. A prompt or model change reruns them in CI.
2. A fixed exam of 100 real-style Egyptian freelancer questions SHALL run before and after every change, plus 10 difficult-user scenarios (angry, vague, trying to break rules). Results are kept by date.
