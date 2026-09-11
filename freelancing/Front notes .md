Absolutely. Here is the **direct master prompt** you can paste into Lovable/Cursor/Claude to execute the complete USAM frontend redesign and product completion:

# USAM — FULL PRODUCT FRONTEND, UX/UI, ONBOARDING & PRODUCT COMPLETION MASTER COMMAND

You are not being asked to make a simple visual redesign.

You are responsible for transforming the existing frontend into the **complete, production-quality USAM product experience**.

USAM is an **AI-powered Talent, Services, Solutions & Outcomes Platform**.

It is NOT:

* Upwork clone
* Fiverr clone
* Mostaql clone
* Ureed clone
* generic freelancer marketplace
* generic SaaS dashboard
* ChatGPT wrapper

The product experience must communicate:

**Problem → AI Discovery → Solution → Talent/Service/Team → Engagement → Execution → QA → Verified Outcome → Proof → Reputation → Repeat Work**

Your job is to **audit the existing application first, understand what already exists, preserve working functionality, identify missing/incomplete UX, restructure where necessary, and then implement the complete experience.**

Do not blindly preserve bad layouts just because they already exist.

---

# 1. NON-NEGOTIABLE BRAND

The final product name is:

# USAM

Remove/replace any old product name throughout the frontend.

This includes:

* navbar
* footer
* metadata
* page titles
* onboarding
* auth
* dashboards
* AI interfaces
* empty states
* notifications
* emails/templates if represented in frontend
* browser titles
* dialogs
* settings
* help
* loading screens
* error pages
* documentation UI
* all visible copy

Do not leave old branding anywhere.

---

# 2. OFFICIAL USAM LOGO

I will provide/upload the official USAM logo.

When it exists in the project:

**USE THE PROVIDED LOGO AS THE SINGLE SOURCE OF TRUTH.**

Do NOT:

* recreate it
* redraw it
* modify its proportions
* stretch it
* distort it
* replace it with text
* create a fake logo
* create a different symbol
* crop it incorrectly

Maintain the original aspect ratio.

Create appropriate responsive usage:

* desktop
* tablet
* mobile
* light backgrounds
* dark backgrounds

If a logo variant is required, derive usage from the provided official asset rather than inventing a new identity.

---

# 3. OFFICIAL COLOR SYSTEM

Replace the current visual identity with the following USAM palette:

```text
Deep Teal      #0A3836
Soft Sage      #BECFCF
Neutral Gray   #C6C6C5
Light Gray     #ECECEC
Off White      #F8F9F9
White          #FFFFFF
Black          #000000
```

These are the official brand colors.

Do NOT introduce:

* purple
* violet
* electric cyan
* neon gradients
* generic AI blue/purple gradients
* random SaaS colors

Use the palette intelligently.

Deep Teal should become the major brand anchor.

Soft Sage can support:

* surfaces
* illustrations
* secondary UI
* visual accents
* subtle gradients

White/off-white should create premium whitespace.

Black should provide strong typography and contrast.

The result should feel:

**premium + intelligent + editorial + modern + human + technical**

---

# 4. FIRST: AUDIT THE ENTIRE EXISTING FRONTEND

Before changing anything, inspect the entire codebase.

Audit:

* routes
* pages
* components
* layouts
* navigation
* mega menus
* dashboards
* authentication
* onboarding
* marketplace
* profiles
* talent pages
* services
* solutions
* teams
* search
* AI interfaces
* project pages
* workspace
* messages
* notifications
* settings
* finance
* contracts
* checkout
* business pages
* enterprise pages
* admin interfaces
* responsive layouts
* mobile navigation
* RTL
* loading states
* empty states
* error states
* forms
* modals
* drawers
* tooltips
* animations
* API/service abstractions
* mock data
* existing state management

Identify:

1. What already works
2. What is visually weak
3. What is incomplete
4. What is duplicated
5. What is confusing
6. What is missing
7. What should be reorganized
8. What should be removed
9. What should be combined
10. What should become contextual/progressive
11. What is currently preventing a coherent user journey

Do not simply redesign the homepage.

The **entire product** must feel like one coherent system.

---

# 5. PRODUCT DESIGN PHILOSOPHY

USAM should feel like:

**A global AI-powered work infrastructure platform.**

Not:

**A marketplace with AI added to it.**

The core UX principle is:

# Intent > Features

Users should not need to understand USAM's internal architecture before using it.

Instead of asking:

> What category are you looking for?

Prefer:

> What are you trying to achieve?

Instead of forcing users to decide:

> Freelancer / Agency / Service / Team / Solution

Let the system help determine the appropriate path.

---

# 6. VISUAL REFERENCES — LEARN, DON'T COPY

Study and synthesize the strongest patterns from:

* Ramp
* Ghaim
* Upwork
* Fiverr
* Contra
* Malt
* Toptal
* Freelancer
* Dribbble
* Behance
* Linear
* Notion
* Stripe
* Vercel
* Framer
* Webflow
* Intercom

Use them as design references only.

Do NOT copy:

* exact layouts
* branding
* text
* illustrations
* components
* colors
* proprietary visual identity

Instead extract principles:

### Ramp

Use for:

* highly organized navigation
* mega menus
* information architecture
* category grouping
* featured content
* enterprise polish

### Ghaim

Use for:

* premium B2B feel
* editorial storytelling
* whitespace
* typography
* service architecture
* visual confidence
* strong CTA sections

### Upwork/Fiverr

Use for:

* marketplace discovery
* search
* service discovery
* talent discovery
* category organization

### Contra

Use for:

* portfolio-first presentation
* professional identity
* creator/freelancer experience

### Linear/Notion

Use for:

* product UI
* workspace UX
* information hierarchy
* clean interaction patterns

### Intercom

Use for:

* contextual onboarding
* product tours
* checklists
* progressive feature discovery
* contextual assistance

---

# 7. DO NOT OVERUSE CARDS

This is extremely important.

Do NOT make every section:

```text
Card
Card
Card
```

Avoid generic SaaS card grids everywhere.

Use a mix of:

* editorial layouts
* asymmetric layouts
* split screens
* large typography
* diagrams
* timelines
* metrics
* visual maps
* screenshots
* interactive workflows
* sticky storytelling
* horizontal sections
* full-width visual moments
* large feature panels
* modular compositions
* 2D diagrams
* meaningful 3D

Cards should exist when they actually improve information architecture.

---

# 8. REMOVE THE CURRENT BAD 3D VISUAL LANGUAGE

The current generic circular 3D shapes are not acceptable.

Remove the existing visual concept entirely.

Do NOT simply recolor the existing circles.

Replace them with meaningful visual systems.

Potential concepts:

### Connected Expertise

Nodes representing:

* people
* skills
* services
* solutions
* outcomes

### Work Graph

A network showing:

```text
Problem
   ↓
AI
   ↓
Solution
   ↓
Talent
   ↓
Execution
   ↓
Outcome
```

### Solution Architecture

Modular blocks connecting:

* specialists
* services
* tools
* workflows
* outcomes

### Talent Network

Connected professional nodes with meaningful relationships.

### Workflow System

Visual representation of work moving through stages.

### Outcome Network

Problem → intervention → delivery → measurable result.

3D is optional.

If 2D is more elegant, use 2D.

The rule is:

**Meaningful visual communication > decorative 3D.**

---

# 9. GLOBAL VISUAL SYSTEM

Create a unified visual language.

Use:

* subtle grid systems
* architectural lines
* connected nodes
* subtle depth
* soft gradients derived only from the brand palette
* subtle noise
* layered backgrounds
* oversized typography
* restrained shadows
* thin borders
* elegant spacing
* visual hierarchy

Do not make the interface noisy.

The product should feel expensive without looking flashy.

---

# 10. NAVIGATION — RAMP-STYLE INFORMATION ARCHITECTURE

Create a sophisticated mega navigation inspired by the organizational quality of Ramp.

The implementation must be original to USAM.

Use hover on desktop and click/tap behavior on mobile.

Mega menus should use:

* columns
* clear headings
* short descriptions
* small meaningful icons
* featured destinations
* visual hierarchy
* optional featured panel

Avoid giant walls of links.

---

# 11. PUBLIC NAVIGATION

When logged out:

```text
USAM

Explore
Solutions
Talent
Services
Teams
How It Works
Dalel
For Business

Search

Sign In
Get Started

Language
```

DO NOT show:

* Saved
* Favorites
* Projects
* Messages
* Notifications
* Dashboard
* Billing
* Profile

Those belong to authenticated experiences.

---

# 12. MEGA MENU STRUCTURE

## Explore

### By Need

* Build something
* Fix something
* Hire expertise
* Launch a project
* Scale a team
* Find specialized skills
* Get ongoing support

### By Type

* Talent
* Services
* Solutions
* Teams
* Experts
* Agencies

### Featured

* Popular solutions
* Trending expertise
* New talent
* Featured outcomes

---

# 13. FOR FREELANCERS

### Get Work

* Find opportunities
* Talent matching
* AI opportunity discovery
* Direct invitations

### Build Your Business

* Profile
* Portfolio
* Services
* Pricing
* Packages
* Client management

### Manage Work

* Projects
* Contracts
* Deliverables
* Payments
* Calendar
* Communication

### Grow

* Skill development
* Reputation
* Performance
* Analytics
* Retainers
* Growth opportunities

---

# 14. FOR BUSINESS

### Hire

* Talent
* Experts
* Services
* Teams
* Solutions

### Manage

* Projects
* Workforce
* Vendors
* Contracts
* Procurement

### Optimize

* Analytics
* AI recommendations
* Workforce intelligence
* Cost intelligence
* Reuse existing talent

---

# 15. SOLUTIONS

### By Problem

* Build
* Launch
* Automate
* Fix
* Scale
* Transform
* Research
* Market
* Operate

### By Business Stage

* Startup
* Growing business
* SME
* Enterprise

---

# 16. RESOURCES

* How USAM works
* Guides
* Case studies
* Outcomes
* Blog
* Help Center
* Trust & Safety

---

# 17. DALEL

Dalel is a first-class USAM product.

Use a recognizable Dalel icon.

Mega menu:

* Ask Dalel
* Find Talent
* Find a Service
* Build a Solution
* Understand USAM
* Get Help

---

# 18. AUTHENTICATED NAVIGATION

Navigation must dynamically adapt according to account type.

## Freelancer

```text
Dashboard
Opportunities
Projects
Services
Clients
Portfolio
Earnings
Growth
Dalel
Messages
Notifications
Profile
```

## Client

```text
Dashboard
Discover
Talent
Services
Solutions
Projects
Dalel
Messages
Notifications
Profile
```

## Business

```text
Dashboard
Workforce
Talent
Solutions
Projects
Vendors
Procurement
Analytics
Dalel
Messages
Notifications
Organization
```

## Enterprise

```text
Dashboard
Talent Cloud
Workforce
Assignments
Vendors
Procurement
Compliance
Analytics
Integrations
Dalel
Messages
Notifications
Organization
```

Add:

* account switcher
* workspace switcher
* organization switcher where relevant
* profile menu
* settings

---

# 19. USER ≠ COMPANY

The UX architecture must understand the difference between:

```text
User
Account
Organization
Workspace
Provider
Team
```

Do not treat every user as a company.

Support:

* individual users
* freelancers
* specialists
* experts
* consultants
* teams
* agencies
* companies
* organizations
* enterprise accounts

---

# 20. SIGNUP EXPERIENCE

Do not start with a giant form.

Start with:

# How will you use USAM?

Options:

### I want to hire

→ Individual / Company

### I want to work

→ Freelancer / Specialist / Expert / Consultant / Team / Agency

### I represent a business

→ Create or join organization

### I represent an enterprise

→ Create or join enterprise workspace

Then collect only the minimum information required.

Use progressive onboarding.

---

# 21. FIRST LOGIN EXPERIENCE

The first login must feel intentional and premium.

Flow:

```text
Welcome
↓
Intent
↓
Account / Role
↓
Minimal Profile
↓
Meet Dalel
↓
Interactive Product Tour
↓
Role-Specific Tour
↓
Getting Started Checklist
↓
Normal Product Usage
```

Do not dump the entire application on a new user.

---

# 22. ONBOARDING MUST BE INTERACTIVE

Do NOT create a passive slideshow.

The onboarding should point to the real interface.

Use:

* spotlight
* tooltip
* animated cursor
* guided interaction
* contextual explanation
* progress indicator
* skip
* continue
* back
* completion state

The tour must use the actual application.

---

# 23. ROLE-SPECIFIC PRODUCT TOUR

## Freelancer

Introduce:

1. Dashboard
2. Opportunities
3. Profile
4. Portfolio
5. Services
6. Projects
7. Clients
8. Earnings
9. Growth
10. Dalel

## Client

Introduce:

1. Dashboard
2. Discover
3. Talent
4. Services
5. Solutions
6. Saved
7. Projects
8. Messages
9. Dalel

## Business

Introduce:

1. Dashboard
2. Workforce
3. Talent
4. Solutions
5. Projects
6. Vendors
7. Procurement
8. Analytics
9. Dalel

## Enterprise

Introduce:

1. Dashboard
2. Talent Cloud
3. Workforce
4. Assignments
5. Vendors
6. Procurement
7. Compliance
8. Analytics
9. Integrations
10. Dalel

---

# 24. GETTING STARTED CHECKLIST

Create a persistent role-based checklist.

Example freelancer:

```text
✓ Create your profile
○ Add portfolio
○ Add your skills
○ Create your first service
○ Ask Dalel
○ Explore opportunities
○ Complete verification
○ Start your first project
```

Client:

```text
○ Tell us what you need
○ Ask Dalel
○ Explore talent
○ Save a provider
○ Create your first project
○ Complete payment setup
```

Business:

```text
○ Create organization
○ Add team members
○ Define hiring needs
○ Explore talent
○ Explore solutions
○ Create project
○ Configure procurement
```

Checklist must:

* show progress
* celebrate completion
* be dismissible
* remain accessible later
* be context-aware
* update based on actual product events

---

# 25. CONTEXTUAL ONBOARDING

Do NOT explain everything on Day 1.

Use progressive discovery.

Example:

User opens Services for the first time:

→ explain Services.

User opens Retainers:

→ explain Retainers.

User opens Talent Pool:

→ explain Talent Pool.

User starts a project:

→ explain project workspace.

This should feel like a smart product teaching itself.

---

# 26. LANDING PAGE

The landing page currently contains too much text.

Reduce copy significantly.

The landing page must have:

**more personality + stronger visuals + fewer words.**

Do not write paragraphs explaining everything.

---

# 27. HERO

Hero should immediately communicate the USAM thesis.

Concept:

# Tell USAM what you're trying to achieve.

Then:

> Describe the problem, goal, or outcome.

Interactive AI discovery input.

Examples:

```text
"Build an AI-powered customer support system"

"Find a senior embedded systems engineer"

"Launch my startup MVP"

"Fix our existing React application"

"Build a marketing team for our next launch"
```

CTA:

**Find the right way to get it done**

Secondary:

**Explore USAM**

Use a meaningful visual around the input.

Possible visual:

Problem → AI → Solution → Work → Outcome

---

# 28. LANDING STRUCTURE

Recommended sequence:

### 1. Hero

Outcome-first AI discovery.

### 2. Trust

Clients / partners / metrics / credibility.

### 3. The New Way to Work

Show the difference between:

Traditional:

```text
Search → Compare → Hire → Hope
```

USAM:

```text
Problem → AI → Solution → Execution → Outcome
```

### 4. Ways to Get There

* Talent
* Services
* Solutions
* Teams
* Managed Outcomes

### 5. Dalel

Introduce Dalel visually.

### 6. Talent

Show quality and proof, not generic profile cards.

### 7. Services

Show packaged outcomes.

### 8. Solutions

Show multi-role solutions.

### 9. Teams

Show assembled expertise.

### 10. Proof of Work

Show actual evidence/outcomes.

### 11. How USAM Works

Use an animated workflow.

### 12. For Freelancers

Show the Freelancer OS.

### 13. For Business

Show Business OS.

### 14. Enterprise

Show Enterprise Workforce OS.

### 15. Trust

Verification, quality, payment protection, dispute handling, privacy.

### 16. Final CTA

Strong visual ending.

---

# 29. DO NOT ADD AUTHENTICATED FEATURES TO PUBLIC LANDING NAV

Public users should not see:

* Saved
* Projects
* Messages
* Notifications
* Billing
* private workspaces
* personal dashboard

Public pages may explain these features visually, but do not expose private navigation.

---

# 30. DALEL — DEDICATED AI GUIDE

Create a complete:

```text
/dalel
```

page.

Hero:

# Meet Dalel.

Subtitle:

> Your guide to finding the right way to get work done.

Primary input:

# What are you trying to achieve?

Examples:

* Find talent
* Build something
* Fix something
* Launch a project
* Understand USAM
* Find a service
* Build a team

---

# 31. DALEL MUST NOT LOOK LIKE GENERIC CHATGPT

Dalel should feel like a **USAM work intelligence interface**.

Use:

```text
Conversation
+
Context
+
Recommendations
+
Actions
```

When appropriate, Dalel should produce structured results:

```text
I understand your goal.

Recommended approach:
...

Why:
...

You may need:
• Specialist
• Service
• Team

Estimated complexity:
...

Next step:
[Explore options]
```

Do not make it simply:

```text
Chat bubbles
Chat bubbles
Chat bubbles
```

---

# 32. FLOATING DALEL ASSISTANT

Create a floating Dalel button.

LTR:

bottom-right.

RTL:

bottom-left.

It should:

* animate subtly
* have Dalel icon
* open contextual assistant
* remember current page context
* provide contextual help

Examples:

On Talent page:

> Need help deciding between these profiles?

On Services:

> Want me to find the best service for your goal?

On Project:

> Need help deciding the next project step?

On Checkout:

> Want me to explain this pricing?

---

# 33. DALEL AUTH STATES

Logged out:

Dalel can answer:

* What is USAM?
* How does USAM work?
* What can I find?
* How do freelancers use it?
* How do businesses use it?

For personalized actions:

→ ask user to sign in.

Logged in:

Dalel can use available product context.

Examples:

* current role
* current page
* current project
* current search
* saved items
* previous interactions
* onboarding progress
* relevant workspace context

Respect permissions.

Never expose data the user does not have access to.

---

# 34. GLOBAL SEARCH / COMMAND CENTER

Create a powerful global search experience.

Support:

* talent
* services
* solutions
* teams
* projects
* users
* organizations
* help
* Dalel

Keyboard shortcut:

```text
⌘/Ctrl + K
```

Create a modern command interface.

---

# 35. EXPLORE

Build a real discovery system.

Include:

* search
* filters
* sorting
* categories
* skills
* industries
* experience
* availability
* location
* language
* budget
* rating
* verification
* outcome
* project type

But keep advanced filters progressive.

Do not overwhelm new users.

---

# 36. TALENT EXPERIENCE

Talent profiles should communicate:

* identity
* expertise
* experience
* verified skills
* proof of work
* outcomes
* reviews
* reliability
* availability
* pricing
* services
* past projects
* related skills
* AI match explanation

Avoid generic LinkedIn-like profile pages.

Focus on:

# Can this person solve my problem?

---

# 37. SERVICES

Service page must communicate:

* problem solved
* deliverable
* scope
* timeline
* pricing
* assumptions
* exclusions
* acceptance criteria
* provider
* proof
* reviews
* add-ons

Support:

Basic / Standard / Premium

Where relevant.

---

# 38. SOLUTIONS

Solutions are combinations of:

* talent
* services
* workflows
* roles
* tools

Example:

```text
Goal:
Launch an e-commerce store

Solution:
• UX Designer
• Frontend Developer
• Backend Developer
• QA
• Project Manager
```

Show the architecture visually.

---

# 39. TEAMS

Users must be able to understand:

* who is in the team
* why each role exists
* what the team can deliver
* cost
* timeline
* proof
* availability

Teams should feel assembled around an outcome.

---

# 40. AI DISCOVERY

The central USAM interaction should be:

```text
User describes goal
        ↓
AI understands intent
        ↓
AI clarifies missing information
        ↓
Solution Router
        ↓
Recommended engagement type
        ↓
Recommended talent/services/solution/team
        ↓
Scope
        ↓
Price
        ↓
Execution
```

Never force users to understand the marketplace taxonomy first.

---

# 41. AI EXPLAINABILITY

Whenever AI recommends:

* provider
* service
* team
* solution
* price
* engagement type

show a concise explanation.

Example:

> Recommended because:
>
> * Strong match for embedded systems
> * 8 similar projects completed
> * High reliability
> * Available within your timeline

Avoid exposing internal chain-of-thought.

Show only useful decision factors.

---

# 42. CHECKOUT / HIRING

Build a professional hiring flow.

Include:

* scope
* deliverables
* timeline
* milestones
* price
* payment protection
* provider
* assumptions
* exclusions
* acceptance criteria
* cancellation
* change requests

CTA:

**Start Engagement**

Not merely:

**Buy Now**

---

# 43. CONTRACT UX

Contract experience should clearly show:

* parties
* scope
* deliverables
* timeline
* milestones
* payment
* IP
* responsibilities
* acceptance
* cancellation
* change requests

Use progressive disclosure.

Do not dump a legal wall of text into the main screen.

---

# 44. CHANGE REQUESTS

Projects must support:

```text
Original Scope
↓
Change Request
↓
Impact
↓
Price Adjustment
↓
Timeline Adjustment
↓
Approval
↓
Updated Scope
```

Make this extremely clear.

---

# 45. ACCEPTANCE

Deliverables need:

* preview
* files
* comments
* approve
* request changes
* acceptance status

Support clear state:

```text
Submitted
Under Review
Changes Requested
Approved
Completed
```

---

# 46. DISPUTES

Create a professional dispute experience.

Show:

* issue
* evidence
* timeline
* communication
* milestones
* proposed resolution
* escalation
* status

Do not make disputes feel like a scary legal page.

---

# 47. PROJECT WORKSPACE

Build a serious work environment.

Include:

* overview
* milestones
* tasks
* deliverables
* files
* messages
* decisions
* timeline
* calendar
* contract
* payments
* change requests
* acceptance
* risks
* activity

Project status:

```text
Planning
Active
At Risk
Blocked
Review
Completed
Disputed
Cancelled
```

---

# 48. FREELANCER OS

The freelancer experience should feel like an operating system for independent professionals.

Include:

### Profile

* positioning
* bio
* skills
* verification
* availability

### Portfolio

* projects
* proof
* outcomes
* case studies

### Services

* create
* package
* price
* add-ons

### Opportunities

* AI-matched opportunities
* invitations
* recommended work

### Proposal Assistant

Help with:

* proposals
* scope
* pricing
* questions

### Client CRM

* leads
* clients
* active
* past
* follow-up

### Projects

Full execution workspace.

### Earnings

* revenue
* pending
* paid
* trends

### Growth

* skill gaps
* market demand
* recommendations
* reputation

### Retainers

Recurring engagements.

---

# 49. FREELANCER AI

Dalel for freelancers should be able to help with:

* positioning
* pricing
* proposals
* service creation
* opportunity discovery
* profile optimization
* portfolio improvement
* skill development
* client communication
* project planning

---

# 50. CLIENT OS

Client experience should include:

* problem intake
* AI discovery
* talent discovery
* service discovery
* solution discovery
* saved items
* shortlist
* interviews
* hiring
* projects
* payments
* messages
* rehire
* retainers
* private talent pool

---

# 51. BUSINESS OS

Business accounts need:

* organization profile
* departments
* roles
* RBAC
* workforce
* talent
* vendors
* solutions
* procurement
* projects
* contracts
* invoices
* spend
* analytics
* recurring work
* private talent pools

---

# 52. ENTERPRISE OS

Enterprise needs:

* Talent Cloud
* workforce requests
* AI sourcing
* assignments
* vendors
* procurement
* rate cards
* compliance
* approvals
* workforce analytics
* integrations
* organization management
* audit visibility

Support enterprise-grade information architecture.

---

# 53. PRIVATE TALENT POOLS

Authenticated business/enterprise users should be able to manage:

* trusted providers
* previous providers
* preferred teams
* approved vendors
* internal talent
* external talent

This must NOT appear publicly.

---

# 54. MANAGED OUTCOMES

Create UX for engagements where the customer is buying a result rather than hiring a person.

Example:

> Launch my MVP in 8 weeks.

USAM may determine:

* team
* services
* project manager
* milestones
* workflow
* QA
* acceptance

The UI should make this feel like:

**Buying a managed outcome**

rather than:

**hiring five random freelancers.**

---

# 55. TEAM RECOMPOSITION

Where appropriate, teams should dynamically adapt.

Example:

```text
Initial Team
↓
Project Progress
↓
New Requirement
↓
AI detects missing expertise
↓
Recommend additional specialist
↓
Approve
↓
Team updated
```

Expose this elegantly.

---

# 56. EXISTING PROJECT CONTINUATION

Users should be able to bring an existing project to USAM.

UX:

```text
Import Project
↓
Understand Existing State
↓
Identify Missing Work
↓
Recommend Talent / Service / Team
↓
Continue Execution
```

---

# 57. REPUTATION

Reputation should not be a single star rating.

Show dimensions such as:

* quality
* reliability
* communication
* timeliness
* repeat clients
* outcome success
* verified expertise
* project complexity

Keep the UI understandable.

---

# 58. PROOF OF WORK

Proof should be central.

Allow:

* case studies
* deliverables
* screenshots
* GitHub/project links where appropriate
* outcomes
* metrics
* verified project history

Do not make claims that cannot be verified.

---

# 59. TRUST & SAFETY

Create polished UX around:

* identity verification
* professional verification
* skill verification
* company verification
* payment protection
* dispute resolution
* fraud protection
* privacy
* security
* IP
* audit history

Do not overcomplicate the UI.

---

# 60. FINANCE

Authenticated finance experience:

* earnings
* payments
* invoices
* transactions
* pending payments
* refunds
* milestones
* retainers
* spending
* organization billing

Use clear financial states.

---

# 61. SETTINGS

Complete settings architecture.

Include:

### Account

* personal information
* password
* authentication
* sessions

### Profile

* public profile
* visibility
* preferences

### Organization

* members
* roles
* permissions
* workspaces

### Notifications

* email
* in-app
* project
* opportunity

### Privacy

* visibility
* data preferences

### Security

* MFA
* sessions
* security activity

### Billing

* payment methods
* invoices
* plans

### Integrations

* connected services

---

# 62. RESPONSIVE DESIGN

Do not treat mobile as a smaller desktop.

Design intentionally for:

* desktop
* laptop
* tablet
* mobile

Mobile navigation must be redesigned appropriately.

Mega menus become:

* drawers
* accordions
* sheets

Tables become:

* cards
* expandable rows
* horizontal scroll where necessary

Complex workspaces should remain usable.

---

# 63. RTL

USAM supports Arabic.

Build proper RTL support.

Do not simply reverse everything mechanically.

Check:

* typography
* spacing
* icons
* arrows
* navigation
* dropdowns
* tables
* forms
* AI chat
* dashboards
* animations
* directional illustrations

Language switching must feel native.

---

# 64. ANIMATION SYSTEM

Use animation intentionally.

Use:

* Framer Motion
* route transitions
* fade/slide
* stagger
* hover
* press
* scale
* reveal
* progress animations
* skeleton transitions
* success feedback
* contextual tooltips
* menu transitions
* modal transitions
* AI response transitions

Do NOT animate everything.

Motion should communicate:

* hierarchy
* causality
* progress
* state
* discovery

---

# 65. MICROINTERACTIONS

Add polished interaction details:

* button press
* hover states
* input focus
* search activation
* menu opening
* card interaction
* save action
* project status change
* success state
* upload
* drag/drop
* filter changes
* onboarding progress

The interface should feel alive.

---

# 66. 2D / 3D

Use:

* React Three Fiber
* Drei

only where useful.

Potential areas:

* landing hero
* work graph
* solution architecture
* network visualization
* outcome visualization

Do NOT turn every page into a 3D experience.

Performance always wins.

---

# 67. LOADING STATES

Every meaningful page needs:

* loading
* success
* empty
* error

Use skeletons.

Never leave a blank white screen.

---

# 68. EMPTY STATES

Empty states must explain:

1. What is missing
2. Why it matters
3. What to do next

Example:

> Your portfolio is empty.
>
> Show clients what you can actually deliver.
>
> [Add your first project]

---

# 69. NO-MATCH EXPERIENCE

If AI/search cannot find a suitable result:

Do NOT show:

> No results.

Instead:

> We couldn't find an exact match yet.

Then suggest:

* expand budget
* expand timeline
* related skills
* alternative engagement
* solution approach
* post custom request
* ask Dalel

---

# 70. ERROR UX

Errors must be human and actionable.

Instead of:

> Error 500

Use:

> Something went wrong while loading your projects.

Then:

**Try again**

and optionally:

**Ask Dalel**

---

# 71. ACCESSIBILITY

Implement:

* keyboard navigation
* focus states
* semantic HTML
* ARIA where necessary
* accessible dialogs
* accessible menus
* contrast
* reduced motion
* screen reader support
* form labels
* error association

---

# 72. PERFORMANCE

Do not sacrifice performance for visuals.

Optimize:

* images
* fonts
* lazy loading
* 3D
* animations
* bundles
* route loading
* data fetching

Avoid unnecessary dependencies.

---

# 73. TECHNOLOGY

Use the existing project stack where possible.

Preferred system:

* React
* TypeScript
* Tailwind
* shadcn/ui
* Radix UI
* Framer Motion
* lucide-react
* TanStack Query
* Zustand
* react-hook-form
* Zod
* Recharts
* React Three Fiber
* Drei

Do NOT introduce random libraries when the existing stack can solve the problem.

---

# 74. FRONTEND ARCHITECTURE

Keep the application modular.

Suggested organization:

```text
components/
features/
pages/
layouts/
services/
hooks/
stores/
lib/
types/
utils/
```

Create reusable:

* buttons
* inputs
* dialogs
* drawers
* tables
* filters
* profile components
* provider cards
* service components
* project components
* AI components
* onboarding components
* navigation
* status components

Do not duplicate UI logic.

---

# 75. SERVICE/API ABSTRACTION

Preserve the existing API architecture.

Use service functions rather than putting API logic directly inside page components.

Expected API envelope:

```ts
{
  success: boolean,
  data: any,
  message?: string,
  errors?: any
}
```

Pagination:

```ts
{
  count,
  next,
  previous,
  results
}
```

Filtering and ordering should remain query-param based.

Do not break existing API contracts.

---

# 76. AUTH

Preserve:

* JWT access token
* refresh token
* Google OAuth
* email verification
* forgot password
* reset password
* change password
* soft account deletion

Handle:

* loading
* success
* error
* expired session
* unauthorized
* redirect
* logout

properly.

---

# 77. DATA STATES

Every page should have:

```text
Loading
Empty
Error
Success
```

Where relevant also:

```text
Unauthorized
Forbidden
Offline
Partial
Processing
Pending
```

---

# 78. UX HIERARCHY

For every screen classify information:

### Primary

What the user must understand/do.

### Secondary

Useful context.

### Optional

Advanced details.

Use:

* tabs
* accordions
* drawers
* tooltips
* expandable sections
* progressive disclosure

Do not show everything simultaneously.

---

# 79. PRODUCT MEMORY

Where supported, the product should remember useful context.

Examples:

* onboarding progress
* recent searches
* current project
* preferences
* role
* organization
* previous decisions

Do not make the user repeatedly explain the same context.

---

# 80. GLOBAL AI CONTROL

AI should be visible but not intrusive.

The UI should communicate:

```text
AI recommends
Human decides
```

AI actions should be:

* explainable
* permission-aware
* reversible where possible
* clearly indicated
* auditable where needed

---

# 81. ADMIN / OPERATIONS UX

Do not ignore internal operations.

Create/complete frontend for:

* users
* providers
* companies
* verification
* projects
* disputes
* payments
* reports
* moderation
* AI recommendations
* marketplace health
* fraud signals
* support
* platform analytics

Create an internal marketplace control tower where appropriate.

---

# 82. MARKETPLACE HEALTH

Admin should eventually be able to see:

* supply
* demand
* no-match rate
* conversion
* provider quality
* project success
* disputes
* cancellation
* liquidity
* category health

---

# 83. SEO / PUBLIC PAGES

Public pages must have proper:

* page titles
* metadata
* semantic headings
* social preview support
* canonical architecture
* clean URLs

Public pages should be indexable where appropriate.

---

# 84. PAGE TRANSITIONS

Create a unified route transition system.

Transitions should be:

* fast
* subtle
* coherent

No excessive page animations.

---

# 85. NAVIGATION TRANSITIONS

Mega menus should have polished:

* opacity
* transform
* height
* content transitions
* hover state
* active state

Do not create jarring menus.

---

# 86. SEARCH INTERACTION

Search should feel intelligent.

As the user types:

```text
Need a React developer...
```

the interface can suggest:

```text
Talent
Services
Teams
Solutions
Related searches
Ask Dalel
```

---

# 87. PROFILE CREATION

Profile setup should be progressive.

Do not ask for 30 fields immediately.

Use:

```text
Identity
↓
Role
↓
Skills
↓
Experience
↓
Proof
↓
Availability
↓
Pricing
```

Allow users to complete more later.

---

# 88. BUSINESS ONBOARDING

Business onboarding:

```text
Organization
↓
Industry
↓
Company size
↓
Goals
↓
Team members
↓
Hiring/work requirements
↓
Preferences
```

---

# 89. ENTERPRISE ONBOARDING

Enterprise onboarding:

```text
Organization
↓
Workspace
↓
Teams
↓
Roles
↓
Procurement
↓
Compliance
↓
Workforce needs
↓
Integrations
```

---

# 90. HELP CENTER

Create a proper Help experience.

Categories:

* Getting started
* Hiring
* Working
* Projects
* Payments
* Safety
* Business
* Enterprise
* Account
* Dalel

Allow:

**Ask Dalel**

inside Help.

---

# 91. NOTIFICATIONS

Create a proper notification center.

Group by:

* projects
* opportunities
* messages
* payments
* system
* AI
* organization

Use unread states and smart grouping.

---

# 92. MESSAGES

Messaging should support context.

A message should know whether it relates to:

* project
* proposal
* contract
* service
* talent
* team
* organization

Do not build a generic isolated chat system.

---

# 93. CALENDAR

Where relevant support:

* meetings
* project milestones
* deadlines
* availability
* interviews
* delivery dates

---

# 94. DOCUMENTS / FILES

Workspace files should have:

* upload
* preview
* download
* version
* status
* permissions
* context

---

# 95. PROJECT ANALYTICS

Project analytics should include:

* progress
* budget
* timeline
* milestones
* risk
* performance

Use charts sparingly.

---

# 96. CLIENT REHIRING

After successful completion:

Show:

> Want to work with this team again?

Options:

* Rehire
* Create retainer
* Start similar project
* Save to private pool

---

# 97. RETAINERS

Support recurring work.

UX:

```text
Scope
Frequency
Capacity
Monthly Price
Deliverables
Communication
Review Cycle
```

---

# 98. AI DYNAMIC QUOTE

When appropriate, AI can propose:

* engagement type
* scope
* roles
* timeline
* price
* milestones

But clearly show:

* assumptions
* exclusions
* confidence/uncertainty
* what can change

User must remain in control.

---

# 99. EVENT-READY FRONTEND

Create frontend architecture capable of tracking product events such as:

```text
signup_completed
onboarding_started
onboarding_completed
profile_completed
search_started
dalel_opened
recommendation_viewed
provider_saved
proposal_started
engagement_created
project_started
milestone_completed
deliverable_submitted
deliverable_accepted
project_completed
retainer_created
```

Do not hardcode analytics into every component.

Create an abstraction.

---

# 100. DO NOT BREAK EXISTING FUNCTIONALITY

This is critical.

Before modifying code:

Understand:

* routes
* API calls
* auth
* state
* existing backend expectations
* service functions
* existing components

Preserve working business logic.

If something must change structurally, refactor safely.

Do not destroy working functionality for visual reasons.

---

# 101. REQUIRED USER JOURNEY TESTS

After implementation, test complete flows.

### New User

```text
Landing
→ Signup
→ Role
→ Profile
→ Dalel
→ Tour
→ Checklist
→ Dashboard
```

### Client

```text
Landing
→ AI discovery
→ Clarification
→ Talent/Service/Solution
→ Shortlist
→ Hire
→ Contract
→ Payment
→ Project
→ Deliverable
→ Acceptance
→ Rehire
```

### Freelancer

```text
Signup
→ Profile
→ Portfolio
→ Services
→ Opportunities
→ Proposal
→ Client
→ Project
→ Deliverable
→ Payment
→ Review
→ Growth
```

### Business

```text
Signup
→ Organization
→ Workforce
→ Discover
→ Solution
→ Project
→ Procurement
→ Analytics
```

### Enterprise

```text
Signup
→ Organization
→ Talent Cloud
→ Workforce Request
→ Matching
→ Assignment
→ Compliance
→ Vendor
→ Analytics
```

### Dalel

```text
Open Dalel
→ Describe goal
→ Clarify
→ Recommend path
→ Recommend resources
→ Take action
```

Every journey must actually work.

---

# 102. FINAL VISUAL AUDIT

After implementation inspect every major page.

Check:

* spacing
* typography
* hierarchy
* alignment
* responsiveness
* colors
* buttons
* icons
* forms
* cards
* tables
* modals
* navigation
* mega menus
* animations
* empty states
* loading
* error states
* mobile
* RTL

Remove anything that looks:

* generic
* outdated
* repetitive
* cluttered
* unfinished
* visually inconsistent
* AI-template-like
* overly decorative

---

# 103. FINAL PRODUCT STANDARD

When finished, USAM should feel like a combination of:

**Premium B2B infrastructure**
+
**modern talent marketplace**
+
**professional services platform**
+
**AI work intelligence**
+
**project execution infrastructure**

But it must have its own identity.

The experience should communicate:

> Tell us what you're trying to achieve.
> USAM helps you find the right way to get it done.

---

# 104. EXECUTION ORDER

Do NOT implement randomly.

Follow this exact sequence:

```text
1. AUDIT
2. MAP EXISTING ROUTES
3. IDENTIFY MISSING PRODUCT AREAS
4. DEFINE INFORMATION ARCHITECTURE
5. DEFINE DESIGN SYSTEM
6. REDESIGN NAVIGATION
7. REDESIGN PUBLIC WEBSITE
8. BUILD AUTH + ONBOARDING
9. BUILD EXPLORE + SEARCH
10. BUILD TALENT / SERVICES / SOLUTIONS / TEAMS
11. BUILD DALEL
12. BUILD AI DISCOVERY + HIRING
13. BUILD FREELANCER OS
14. BUILD CLIENT OS
15. BUILD BUSINESS OS
16. BUILD ENTERPRISE OS
17. BUILD PROJECT WORKSPACE
18. BUILD TRUST / FINANCE / SETTINGS / SUPPORT
19. ADD MOTION
20. ADD MEANINGFUL 2D/3D
21. RESPONSIVE QA
22. RTL QA
23. ACCESSIBILITY QA
24. PERFORMANCE QA
25. END-TO-END JOURNEY TESTING
26. FINAL VISUAL POLISH
```

---

# 105. MOST IMPORTANT RULE

Do not stop after creating a beautiful landing page.

Do not stop after creating a dashboard.

Do not stop after creating the marketplace.

Do not stop after creating Dalel.

Do not stop after creating onboarding.

The goal is:

# THE COMPLETE USAM PRODUCT EXPERIENCE.

Everything should connect.

The user should be able to move naturally from:

```text
Problem
↓
AI Discovery
↓
Solution
↓
Talent / Service / Team
↓
Scope
↓
Price
↓
Contract
↓
Project
↓
Execution
↓
QA
↓
Outcome
↓
Proof
↓
Reputation
↓
Repeat Work
```

And the UI must make this journey feel obvious.

---

# FINAL COMMAND

**Audit the existing USAM frontend first.**

Then:

**Restructure → Redesign → Implement → Connect → Test → Refine.**

Make structural UX changes when necessary.

Do not ask me to manually describe every missing page.

Use the product architecture and requirements above to determine what should exist.

Do not create fake functionality merely for visual appearance.

Do not create disconnected mock pages.

Do not leave placeholder sections.

Do not leave unfinished routes.

Do not preserve poor UX simply because it already exists.

Do not overuse cards.

Do not use purple/cyan generic AI aesthetics.

Do not recreate the logo.

Do not use the old brand name.

Do not expose authenticated features publicly.

Do not make Dalel a generic chatbot.

Do not make 3D decorative for the sake of 3D.

Do not make onboarding a passive slideshow.

Do not make the product feel like Upwork with an AI button.

Build USAM as a **complete AI-native work platform**.

**Audit the entire application and execute the redesign comprehensively.**
