# Outcome Engine

MASTER FRONTEND CONTEXT

We are building a production-grade AI-powered Talent, Services, Solutions & Outcomes Platform.

This is NOT:
- an Upwork clone
- a Fiverr clone
- a Mostaql clone
- a generic job board
- a generic SaaS dashboard

The product is problem-first and outcome-first.

The core user journey is:

PROBLEM / GOAL
→ AI DISCOVERY
→ SOLUTION ROUTER
→ SCOPE
→ PRICE
→ PROVIDER / TEAM
→ CONTRACT
→ FUNDING
→ EXECUTION
→ AI MONITORING
→ QA
→ CLIENT REVIEW
→ ACCEPTANCE
→ OUTCOME VERIFICATION
→ PROOF OF WORK
→ REPUTATION
→ REHIRE / RETAINER

The platform supports:

Provider types:
- Freelancer
- Specialist
- Expert
- Consultant
- Team / Squad
- Agency
- Company / Vendor

Engagement types:
- Talent Hire
- Service
- Consultation / Diagnosis
- Solution
- Custom Project
- Team
- Managed Outcome
- Retainer
- Existing Project Continuation

USER SURFACES:

1. Public Website
2. Individual Client OS
3. Freelancer / Independent Professional OS
4. Business OS
5. Enterprise Workforce OS
6. Shared Project Workspace
7. Shared Communication / Notification / Calendar / Documents
8. Finance
9. Trust / Verification
10. AI Assistant surfaces
11. Settings / Security / Privacy
12. Support / Resolution
13. Admin-ready frontend architecture

IMPORTANT:

This phase is FRONTEND ONLY.

Do not build backend logic.

Do not invent real API endpoints.

The frontend must run completely with mock data.

Create an abstraction layer so mock services can later be replaced by real Django REST API services without changing UI components.

API envelope:

{
  success: true,
  data: {},
  message: "string",
  errors: null
}

Pagination:

{
  count: 0,
  next: null,
  previous: null,
  results: []
}

Every API interaction must go through services/hooks.

Never call fetch/axios directly inside UI components.

Use:

- React
- TypeScript
- Tailwind CSS
- shadcn/ui
- Radix primitives
- Motion / Framer Motion
- lucide-react
- TanStack Query
- Zustand
- React Hook Form
- Zod
- Recharts
- React Three Fiber + Drei where appropriate

Do not introduce another UI library.

Do not introduce another icon library.

Do not create duplicate components.

Reuse the centralized design system.

Every data-driven screen must support:

1. Loading
2. Empty
3. Error
4. Success
5. Partial data
6. Permission denied
7. Not found
8. Offline / retry where relevant

Forms must support:
- client validation
- server validation
- field errors
- submit loading
- submit success
- submit failure
- recovery

Use skeleton loaders instead of generic spinners wherever content is loading.

All authenticated surfaces must support role-based permissions.

Authentication architecture must be ready for:
- JWT access token
- refresh token
- Google OAuth
- protected routes
- session expiration
- logout
- account deletion
- password reset
- email verification
- security center

All components must be:
- reusable
- responsive
- accessible
- keyboard navigable
- RTL compatible
- localization ready
- dark-mode ready

Do not hardcode business logic into presentation components.

Use:
components → features → hooks → services → mock adapters.

All screens must work in:
- English
- Arabic
- LTR
- RTL
- light mode
- dark mode

Use centralized design tokens.

No random:
- colors
- typography
- shadows
- border radius
- spacing
- animation curves
- icons

The final product must feel like ONE platform, not separate generated websites.
PHASE 0 — DESIGN SYSTEM, FRONTEND ARCHITECTURE & APP SHELL

Build the complete frontend foundation for the platform.

Do not build individual product pages yet.

Build the reusable system that all later phases will use.

==================================================

1. PROJECT ARCHITECTURE

==================================================

Create a scalable frontend architecture:

src/

  app/

  routes/

  layouts/

  pages/

  features/

  components/

  design-system/

  hooks/

  services/

  services/mocks/

  stores/

  lib/

  types/

  schemas/

  animations/

  3d/

  assets/

  i18n/

  utils/

Separate:

- presentation

- state

- data fetching

- business-facing UI logic

- mock data

- reusable primitives

==================================================

2. DESIGN TOKENS

==================================================

Create centralized tokens for:

Colors

Typography

Spacing

Radius

Borders

Shadows

Motion

Breakpoints

Z-index

Container widths

Icon sizes

Input heights

Button sizes

Primary palette:

Ink:

#0B1020

Deep:

#111827

Primary:

#635BFF

Violet:

#8B5CF6

Cyan:

#22D3EE

Background:

#F8F9FC

White:

#FFFFFF

Semantic:

Success:

#16A34A

Warning:

#F59E0B

Error:

#EF4444

Info:

#2563EB

Do not hardcode these values inside individual components.

==================================================

3. TYPOGRAPHY

==================================================

English:

Inter or Geist.

Arabic:

IBM Plex Sans Arabic or Noto Sans Arabic.

Create typography tokens:

Display

H1

H2

H3

H4

Body Large

Body

Body Small

Caption

Label

Button

Navigation

Support responsive typography.

==================================================

4. CORE COMPONENT LIBRARY

==================================================

Build:

Buttons

Icon Buttons

Links

Inputs

Textareas

Search Inputs

Select

Combobox

Multi-select

Checkbox

Radio

Switch

Slider

Date picker

Time picker

Calendar

File upload

Avatar

Avatar group

Badge

Status

Verification badge

Rating

Tooltip

Popover

Dropdown

Command menu

Tabs

Accordion

Breadcrumb

Pagination

Modal

Drawer

Sheet

Toast

Alert

Banner

Card

Glass card

Feature card

Profile card

Service card

Solution card

Team card

Expert card

Pricing card

Stat card

Metric card

Timeline

Stepper

Progress

Data table

Kanban

Calendar board

Activity feed

Chat bubble

Chat composer

AI message

AI recommendation card

AI action card

Empty state

Error state

Skeleton

Confirmation dialog

Destructive action dialog

==================================================

5. MARKETPLACE COMPONENTS

==================================================

Create reusable:

TalentCard

TalentGrid

TalentList

ServiceCard

ServiceGrid

SolutionCard

SolutionGrid

TeamCard

ExpertCard

ProviderBadge

MatchScore

MatchExplanation

ProofOfWorkCard

CaseStudyCard

ReviewCard

AvailabilityIndicator

CapacityIndicator

PriceDisplay

EngagementBadge

OutcomeBadge

==================================================

6. WORK COMPONENTS

==================================================

Create:

ProjectHeader

ProjectStatus

ProjectHealth

Milestone

MilestoneTimeline

Task

TaskBoard

Deliverable

Approval

ChangeRequest

RiskCard

Dependency

ActivityLog

FileItem

DataRoom

MeetingCard

ContractSummary

PaymentMilestone

OutcomeTracker

==================================================

7. AI COMPONENT SYSTEM

==================================================

Create:

AIAssistant

AIChat

AIComposer

AIThinkingState

AIRecommendation

AIInsight

AIAction

AIMatch

AIScope

AIPricing

AISummary

AIProjectHealth

AIProposalGenerator

AIQuoteGenerator

AI actions must always visually distinguish:

- recommendation

- action

- automation

- human approval required

==================================================

8. APP SHELLS

==================================================

Create:

PublicShell

ClientShell

FreelancerShell

BusinessShell

EnterpriseShell

ProjectShell

SettingsShell

Each shell must support:

Desktop

Tablet

Mobile

==================================================

9. NAVIGATION SYSTEM

==================================================

Create:

Desktop navbar

Mobile navbar

Sidebar

Mobile drawer

Breadcrumbs

Context navigation

User menu

Workspace switcher

Organization switcher

Role switcher

Notification center

Command palette

==================================================

10. MOTION FOUNDATION

==================================================

Create centralized motion presets:

fadeIn

fadeUp

fadeDown

slideIn

scaleIn

stagger

modal

drawer

popover

pageTransition

success

error

loading

Respect:

prefers-reduced-motion.

==================================================

11. THEME

==================================================

Support:

Light

Dark

System

All components must work in both themes.

==================================================

12. INTERNATIONALIZATION

==================================================

Create i18n architecture.

Support:

English

Arabic

RTL/LTR switching must affect:

layout

text alignment

navigation

icons

directional arrows

tables

charts

animations

==================================================

13. ACCESSIBILITY

==================================================

WCAG-oriented implementation.

Keyboard navigation.

Focus states.

ARIA labels.

Screen reader support.

Reduced motion.

Contrast.

==================================================

14. MOCK DATA ARCHITECTURE

==================================================

Create realistic mock datasets for:

users

freelancers

experts

teams

services

solutions

projects

clients

businesses

organizations

messages

notifications

contracts

milestones

payments

reviews

skills

portfolio

opportunities

Do not use empty placeholder screens.

Every page later must be able to use realistic mock data.

==================================================

15. ROUTER

==================================================

Create route groups:

Public

Auth

Onboarding

Client

Freelancer

Business

Enterprise

Project

Settings

Support

Create protected route architecture.

==================================================

Deliver a polished production-grade frontend foundation.

Do not proceed as if each page is independent.

Every later phase must reuse this system.

This project was built with [Lovable](https://lovable.dev).

## Build with Lovable

Continue developing this project in the [Lovable editor](https://lovable.dev/projects/9ef26017-f8a8-4298-9b39-afab913b6396).

- **Ship faster**: describe what you want to build and Lovable handles the code.
- **Stay in sync**: every change made in Lovable is committed straight to this repository.
- **Full ownership**: this code is yours. Push to `main` on GitHub and your changes sync back into Lovable, ready for your next prompt.

## Development

Prefer working locally? You need Node.js and npm — [install with nvm](https://github.com/nvm-sh/nvm#installing-and-updating).

```sh
git clone <this-repository-url>
cd <repository-name>
npm i
npm run dev
```
