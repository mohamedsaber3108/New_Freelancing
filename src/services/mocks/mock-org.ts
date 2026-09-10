/**
 * Deterministic mock brain for Client OS, Business OS, Enterprise Workforce OS,
 * the shared project workspace, disputes and organisation administration.
 */
import type {
  Block,
  ClientRequest,
  Dispute,
  Integration,
  OrgMember,
  OrgPersona,
  OrgSection,
  ProjectWorkspace,
} from "@/types/org";

const day = (offset: number) => {
  const base = new Date("2026-09-06T09:00:00.000Z");
  base.setUTCDate(base.getUTCDate() + offset);
  return base.toISOString();
};
const dateOnly = (offset: number) => day(offset).slice(0, 10);

const money = (value: number) => `$${value.toLocaleString("en-US")}`;

/* ------------------------------- block helpers ----------------------------- */

const metrics = (items: { label: string; value: string; hint?: string; trend?: string }[], title?: string): Block =>
  title ? { kind: "metrics", title, items } : { kind: "metrics", items };

function rawList(
  title: string,
  description: string,
  items: {
    id: string;
    title: string;
    subtitle?: string;
    meta?: string[];
    status?: string;
    risk?: "low" | "medium" | "high";
    progress?: number;
    to?: string;
  }[],
): Block {
  return { kind: "list", title, description, items };
}

const table = (title: string, columns: string[], rows: { id: string; cells: string[]; status?: string }[], description?: string): Block => ({
  kind: "table",
  title,
  description,
  columns,
  rows,
});

const bars = (title: string, items: { label: string; value: number; max: number; hint?: string }[], description?: string): Block => ({
  kind: "bars",
  title,
  description,
  items,
});

const ai = (title: string, summary: string, points: string[]): Block => ({ kind: "ai", title, summary, points });

const keyvalues = (title: string, items: { label: string; value: string }[], description?: string): Block => ({
  kind: "keyvalues",
  title,
  description,
  items,
});

const timeline = (title: string, items: { id: string; title: string; at: string; detail: string }[]): Block => ({
  kind: "timeline",
  title,
  items,
});

const notes = (title: string, items: string[]): Block => ({ kind: "notes", title, items });

const actions = (title: string, description: string, items: Extract<Block, { kind: "actions" }>["items"]): Block => ({
  kind: "actions",
  title,
  description,
  items,
});

/* -------------------------------- integrations ----------------------------- */

const INTEGRATIONS: Integration[] = [
  { id: "workday", name: "Workday", category: "HRIS", description: "Sync internal headcount, departments and cost centres.", status: "connected", connectedAt: dateOnly(-92), owner: "People Ops" },
  { id: "bamboo", name: "BambooHR", category: "HRIS", description: "Import employee records and time-off calendars.", status: "available" },
  { id: "greenhouse", name: "Greenhouse", category: "ATS", description: "Push external talent requests into open requisitions.", status: "connected", connectedAt: dateOnly(-40), owner: "Talent Acquisition" },
  { id: "lever", name: "Lever", category: "ATS", description: "Two-way sync of candidate pipelines.", status: "available" },
  { id: "sap", name: "SAP S/4HANA", category: "ERP", description: "Post purchase orders and receipts to finance.", status: "attention", connectedAt: dateOnly(-210), owner: "Finance Systems" },
  { id: "netsuite", name: "NetSuite", category: "ERP", description: "Vendor master and PO synchronisation.", status: "available" },
  { id: "salesforce", name: "Salesforce", category: "CRM", description: "Link engagements to accounts and opportunities.", status: "connected", connectedAt: dateOnly(-15), owner: "RevOps" },
  { id: "hubspot", name: "HubSpot", category: "CRM", description: "Sync company records and contacts.", status: "available" },
  { id: "quickbooks", name: "QuickBooks", category: "Accounting", description: "Export invoices, fees and payouts.", status: "available" },
  { id: "xero", name: "Xero", category: "Accounting", description: "Automated reconciliation of provider payouts.", status: "available" },
  { id: "jira", name: "Jira", category: "Project management", description: "Mirror milestones and tasks into delivery boards.", status: "connected", connectedAt: dateOnly(-63), owner: "Delivery Ops" },
  { id: "asana", name: "Asana", category: "Project management", description: "Two-way task sync for shared workspaces.", status: "available" },
  { id: "gcal", name: "Google Calendar", category: "Calendar", description: "Publish meetings, reviews and acceptance windows.", status: "connected", connectedAt: dateOnly(-120), owner: "Workspace Admin" },
  { id: "o365", name: "Microsoft 365", category: "Calendar", description: "Calendar and mail integration for approvals.", status: "available" },
  { id: "slack", name: "Slack", category: "Communication", description: "Route project health alerts to delivery channels.", status: "connected", connectedAt: dateOnly(-77), owner: "Delivery Ops" },
  { id: "teams", name: "Microsoft Teams", category: "Communication", description: "Approvals and change requests inside Teams.", status: "available" },
  { id: "okta", name: "Okta", category: "Identity", description: "SAML SSO and lifecycle provisioning.", status: "connected", connectedAt: dateOnly(-180), owner: "IT Security" },
  { id: "entra", name: "Microsoft Entra ID", category: "Identity", description: "SSO, SCIM and conditional access.", status: "available" },
  { id: "stripe", name: "Stripe", category: "Payments", description: "Funding, escrow release and provider payouts.", status: "connected", connectedAt: dateOnly(-260), owner: "Finance" },
  { id: "wise", name: "Wise", category: "Payments", description: "Multi-currency payouts to global providers.", status: "available" },
];

/* --------------------------------- sections -------------------------------- */

function clientSections(): Record<string, OrgSection> {
  const defs: Record<string, { title: string; description: string; blocks: Block[] }> = {
    index: {
      title: "Client dashboard",
      description: "Everything in motion, and the next decision waiting on you.",
      blocks: [
        metrics([
          { label: "Active work", value: "4 engagements", hint: "2 solutions · 1 retainer · 1 service", trend: "+1 this month" },
          { label: "Open requests", value: "3", hint: "1 waiting on your answers" },
          { label: "New matches", value: "9", hint: "Ranked by fit and availability" },
          { label: "Payments due", value: money(18400), hint: "Next release in 4 days" },
        ]),
        rawList("Active work", "Live engagements and their health.", [
          { id: "prj_activation", title: "Trial-to-paid activation redesign", subtitle: "Solution · Northwind Labs squad", meta: ["68% complete", "Due " + dateOnly(21)], status: "at_risk", progress: 68, to: "/client/projects/prj_activation" },
          { id: "prj_dataroom", title: "Finance data room automation", subtitle: "Managed outcome · Vega Systems", meta: ["41% complete", "Due " + dateOnly(48)], status: "healthy", progress: 41, to: "/client/projects/prj_dataroom" },
          { id: "prj_retainer", title: "Growth analytics retainer", subtitle: "Retainer · Amina K.", meta: ["Month 4 of 12", "62% of monthly capacity used"], status: "healthy", progress: 62, to: "/client/projects/prj_retainer" },
          { id: "prj_brand", title: "Brand system refresh", subtitle: "Service · Studio Merge", meta: ["Awaiting your review", "2 deliverables"], status: "in_review", progress: 85, to: "/client/projects/prj_brand" },
        ]),
        rawList("Upcoming actions", "Nothing here happens automatically — each needs you.", [
          { id: "act_1", title: "Review 2 deliverables on Brand system refresh", subtitle: "Acceptance window closes in 3 days", status: "pending" },
          { id: "act_2", title: "Approve change request CR-114", subtitle: "+6 days timeline, +" + money(4200) + " budget", status: "pending" },
          { id: "act_3", title: "Fund milestone 3 on Activation redesign", subtitle: money(12000) + " escrow release", status: "pending" },
          { id: "act_4", title: "Answer 3 AI clarification questions on REQ-2041", status: "pending" },
        ]),
        ai("AI insights", "Two things need attention this week; the rest is on track.", [
          "Activation redesign slipped 4 days because analytics access was granted late — approving the data room request today recovers 3 of them.",
          "Your brand refresh provider has a 96% first-pass acceptance record; a same-day review usually closes it without revisions.",
          "You are paying for 3 separate analytics engagements — consolidating into the existing retainer would save roughly " + money(3100) + " per month.",
        ]),
      ],
    },
    discover: {
      title: "Start from a problem",
      description: "Describe the outcome you need. The router picks the shape of the work.",
      blocks: [
        rawList("Recent problem statements", "Pick up where you left off.", [
          { id: "d1", title: "Our trial users never reach the aha moment", subtitle: "Routed to: solution + squad", meta: ["Confidence 0.86"], status: "routed" },
          { id: "d2", title: "Month-end close takes 9 days", subtitle: "Routed to: managed outcome", meta: ["Confidence 0.74"], status: "routed" },
          { id: "d3", title: "We need a fractional data lead", subtitle: "Routed to: talent hire", meta: ["Confidence 0.91"], status: "routed" },
        ]),
        keyvalues("How routing works", [
          { label: "Step 1", value: "You describe the problem in plain language" },
          { label: "Step 2", value: "AI asks clarifying questions until scope is unambiguous" },
          { label: "Step 3", value: "The router proposes talent, service, solution, team or managed outcome" },
          { label: "Step 4", value: "Scope, price and provider come back as a reviewable package" },
        ]),
      ],
    },
    requests: {
      title: "Requests",
      description: "Every problem you have submitted, and where it is in the pipeline.",
      blocks: [
        metrics([
          { label: "Open", value: "3" },
          { label: "In matching", value: "1" },
          { label: "Quoted", value: "1" },
          { label: "Avg time to first match", value: "31h", trend: "-6h vs last quarter" },
        ]),
        rawList("Your requests", "Select a request to see clarifications, routes, quotes and matches.", [
          { id: "REQ-2041", title: "Reduce trial-to-paid drop-off", subtitle: "REQ-2041 · Solution", meta: [money(45000) + " budget", "10 weeks"], status: "in_discovery", to: "/client/requests/REQ-2041" },
          { id: "REQ-2038", title: "Automate the finance data room", subtitle: "REQ-2038 · Managed outcome", meta: [money(60000) + " budget", "12 weeks"], status: "quoted", to: "/client/requests/REQ-2038" },
          { id: "REQ-2035", title: "Fractional data lead, 2 days a week", subtitle: "REQ-2035 · Talent hire", meta: [money(9000) + "/mo", "6 months"], status: "matching", to: "/client/requests/REQ-2035" },
        ]),
      ],
    },
    matches: {
      title: "Matches",
      description: "Ranked providers with the reasoning behind every score.",
      blocks: [
        rawList("Top matches", "Availability-checked in the last 24 hours.", [
          { id: "m1", title: "Northwind Labs (squad of 4)", subtitle: "Activation solution · 94% fit", meta: ["Available now", money(45000), "3 similar outcomes verified"], status: "recommended", progress: 94 },
          { id: "m2", title: "Amina K. — activation specialist", subtitle: "Talent hire · 89% fit", meta: ["2 days/week", money(9500) + "/mo", "Rating 4.9"], status: "shortlisted", progress: 89 },
          { id: "m3", title: "Vega Systems", subtitle: "Managed outcome · 82% fit", meta: ["Starts in 2 weeks", money(60000)], status: "new", progress: 82 },
        ]),
        notes("Why these matched", [
          "Verified outcomes in B2B SaaS activation, not just self-reported skills.",
          "Capacity confirmed against your start date and timezone overlap.",
          "Past work complexity is equal to or above your project's complexity score.",
        ]),
      ],
    },
    talent: { title: "Talent", description: "Individuals you have hired, saved or are considering.", blocks: [
      rawList("Your talent", "", [
        { id: "t1", title: "Amina K.", subtitle: "Activation specialist · Retainer", meta: ["4.9 rating", "3 engagements", money(28500) + " lifetime"], status: "active" },
        { id: "t2", title: "Marc D.", subtitle: "Data engineer · Past hire", meta: ["4.8 rating", "1 engagement"], status: "past" },
        { id: "t3", title: "Sofia R.", subtitle: "Product designer · Saved", meta: ["Available in 3 weeks"], status: "saved" },
      ]),
      metrics([{ label: "Repeat hire rate", value: "62%" }, { label: "Avg rating given", value: "4.8" }, { label: "Talent spend YTD", value: money(184000) }]),
    ] },
    services: { title: "Services", description: "Productised services you have purchased or bookmarked.", blocks: [
      table("Purchased services", ["Service", "Provider", "Package", "Spend", "Delivered"], [
        { id: "s1", cells: ["Brand system refresh", "Studio Merge", "Scale", money(14000), "In review"], status: "in_review" },
        { id: "s2", cells: ["Lifecycle email audit", "Amina K.", "Standard", money(3800), "Accepted"], status: "accepted" },
        { id: "s3", cells: ["Analytics instrumentation", "Vega Systems", "Scale", money(9600), "Accepted"], status: "accepted" },
      ]),
    ] },
    solutions: { title: "Solutions", description: "Multi-step engagements designed around one outcome.", blocks: [
      rawList("Your solutions", "", [
        { id: "sol1", title: "Trial-to-paid activation redesign", subtitle: "Northwind Labs · 4 people", meta: ["68% complete", "Outcome: +8pt activation"], status: "at_risk", progress: 68, to: "/client/projects/prj_activation" },
        { id: "sol2", title: "Finance data room automation", subtitle: "Vega Systems · managed", meta: ["41% complete", "Outcome: close in 4 days"], status: "healthy", progress: 41, to: "/client/projects/prj_dataroom" },
      ]),
    ] },
    teams: { title: "Teams", description: "Squads and agencies engaged by your organisation.", blocks: [
      rawList("Engaged teams", "", [
        { id: "tm1", title: "Northwind Labs", subtitle: "Squad of 4 · activation", meta: ["Rating 4.9", "2 engagements", money(96000) + " spend"], status: "active" },
        { id: "tm2", title: "Studio Merge", subtitle: "Agency · brand & design", meta: ["Rating 4.7", "1 engagement"], status: "active" },
      ]),
    ] },
    consultations: { title: "Consultations", description: "Diagnosis sessions and what they turned into.", blocks: [
      table("Sessions", ["Reference", "Expert", "Date", "Outcome", "Next step"], [
        { id: "c1", cells: ["CNS-10241", "Amina K.", dateOnly(-12), "Diagnosis delivered", "Converted to solution"], status: "converted" },
        { id: "c2", cells: ["CNS-10238", "Vega Systems", dateOnly(-30), "Scoping session", "Quote requested"], status: "quoted" },
        { id: "c3", cells: ["CNS-10230", "Marc D.", dateOnly(-58), "Second opinion", "No further action"], status: "closed" },
      ]),
    ] },
    projects: { title: "Projects", description: "Shared workspaces with your providers.", blocks: [
      rawList("All projects", "Open a workspace for tasks, milestones, QA and outcome.", [
        { id: "prj_activation", title: "Trial-to-paid activation redesign", subtitle: "Northwind Labs", meta: ["68% complete"], status: "at_risk", progress: 68, to: "/client/projects/prj_activation" },
        { id: "prj_dataroom", title: "Finance data room automation", subtitle: "Vega Systems", meta: ["41% complete"], status: "healthy", progress: 41, to: "/client/projects/prj_dataroom" },
        { id: "prj_retainer", title: "Growth analytics retainer", subtitle: "Amina K.", meta: ["Month 4 of 12"], status: "healthy", progress: 62, to: "/client/projects/prj_retainer" },
        { id: "prj_brand", title: "Brand system refresh", subtitle: "Studio Merge", meta: ["Awaiting review"], status: "in_review", progress: 85, to: "/client/projects/prj_brand" },
      ]),
    ] },
    "private-pool": { title: "Private pool", description: "Providers reserved for your organisation.", blocks: [
      metrics([{ label: "Members", value: "11" }, { label: "Available now", value: "4" }, { label: "Avg rating", value: "4.8" }, { label: "Pool spend YTD", value: money(212000) }]),
      table("Pool members", ["Provider", "Type", "Skills", "Availability", "Past performance"], [
        { id: "p1", cells: ["Amina K.", "Specialist", "Activation, lifecycle", "2 days/week", "4.9 · 3 outcomes verified"], status: "available" },
        { id: "p2", cells: ["Northwind Labs", "Squad", "Product, data, design", "From " + dateOnly(14), "4.9 · 2 outcomes verified"], status: "soon" },
        { id: "p3", cells: ["Marc D.", "Freelancer", "Data engineering", "Full-time", "4.8 · 1 outcome verified"], status: "available" },
        { id: "p4", cells: ["Studio Merge", "Agency", "Brand, design systems", "Booked", "4.7"], status: "booked" },
      ]),
      actions("Pool management", "Adding or removing a provider changes who can be invited privately.", [
        { id: "invite", label: "Invite provider to pool", title: "Invite a provider to your private pool", description: "They will be able to see and respond to your private requests.", acknowledgement: "I understand pool members can see private requests from my organisation.", confirmLabel: "Send invitation", details: [{ label: "Pool", value: "Core delivery pool" }, { label: "Visibility", value: "Private requests only" }] },
      ]),
    ] },
    retainers: { title: "Retainers", description: "Ongoing capacity, usage and renewals.", blocks: [
      table("Active retainers", ["Provider", "Monthly value", "Capacity", "Used", "Renews"], [
        { id: "r1", cells: ["Amina K.", money(9500), "40h/mo", "62%", dateOnly(24)], status: "active" },
        { id: "r2", cells: ["Vega Systems", money(14000), "Managed", "78%", dateOnly(52)], status: "active" },
      ]),
      actions("Retainer changes", "Pausing or ending a retainer affects billing and committed capacity.", [
        { id: "pause", label: "Pause a retainer", title: "Pause retainer", description: "Billing stops at the end of the current cycle and reserved capacity is released.", acknowledgement: "I understand capacity is released and may not be available on resume.", confirmLabel: "Pause retainer", details: [{ label: "Effective", value: dateOnly(24) }, { label: "Refund", value: "None — current cycle already delivered" }] },
        { id: "end", label: "End a retainer", title: "End retainer", description: "The engagement closes after the notice period and final invoice.", acknowledgement: "I understand this ends the contract after the 30-day notice period.", confirmLabel: "End retainer", details: [{ label: "Notice period", value: "30 days" }, { label: "Final invoice", value: money(9500) }] },
      ]),
    ] },
    messages: { title: "Messages", description: "Conversations across every engagement.", blocks: [
      rawList("Threads", "", [
        { id: "th1", title: "Northwind Labs — Activation redesign", subtitle: "Sam: \"Analytics access unblocked, we recovered 2 days.\"", meta: [day(-1).slice(11, 16) + " today"], status: "unread" },
        { id: "th2", title: "Studio Merge — Brand refresh", subtitle: "Lena: \"Both deliverables are ready for your review.\"", meta: ["Yesterday"], status: "unread" },
        { id: "th3", title: "Amina K. — Retainer", subtitle: "Amina: \"Sending September usage summary.\"", meta: ["3 days ago"], status: "read" },
      ]),
    ] },
    calendar: { title: "Calendar", description: "Reviews, meetings and acceptance windows.", blocks: [
      timeline("Next 14 days", [
        { id: "e1", title: "Deliverable review — Brand refresh", at: dateOnly(2), detail: "Acceptance window closes at 18:00" },
        { id: "e2", title: "Sprint review — Activation redesign", at: dateOnly(4), detail: "Northwind Labs · 45 min" },
        { id: "e3", title: "Milestone 3 funding decision", at: dateOnly(6), detail: money(12000) + " escrow release" },
        { id: "e4", title: "Retainer usage review — Amina K.", at: dateOnly(11), detail: "Monthly capacity check" },
      ]),
    ] },
    documents: { title: "Documents", description: "Contracts, briefs, reports and data room files.", blocks: [
      table("Documents", ["Name", "Type", "Owner", "Updated", "Access"], [
        { id: "doc1", cells: ["MSA — Northwind Labs", "Contract", "Legal", dateOnly(-60), "Restricted"], status: "signed" },
        { id: "doc2", cells: ["Activation discovery report", "Report", "Northwind Labs", dateOnly(-14), "Project team"], status: "final" },
        { id: "doc3", cells: ["Brand guidelines v3", "Deliverable", "Studio Merge", dateOnly(-3), "Project team"], status: "in_review" },
        { id: "doc4", cells: ["Finance data room index", "Data room", "Vega Systems", dateOnly(-8), "Restricted"], status: "final" },
      ]),
    ] },
    finance: { title: "Finance", description: "Funding, releases, fees and credits.", blocks: [
      metrics([
        { label: "Funded in escrow", value: money(46000) },
        { label: "Released this quarter", value: money(128400), trend: "+18%" },
        { label: "Outstanding invoices", value: money(18400) },
        { label: "Platform fees YTD", value: money(9120) },
      ]),
      bars("Spend by engagement type", [
        { label: "Solutions", value: 132000, max: 320000, hint: money(132000) },
        { label: "Managed outcomes", value: 86000, max: 320000, hint: money(86000) },
        { label: "Retainers", value: 64000, max: 320000, hint: money(64000) },
        { label: "Services", value: 38000, max: 320000, hint: money(38000) },
      ]),
      actions("Money movement", "Funding and releases are contractual actions and always confirmed.", [
        { id: "fund", label: "Fund next milestone", title: "Fund milestone 3", description: "Funds move into escrow now and are only released when you accept the milestone.", acknowledgement: "I authorise moving " + money(12000) + " into escrow for milestone 3.", confirmLabel: "Fund " + money(12000), details: [{ label: "Project", value: "Activation redesign" }, { label: "Amount", value: money(12000) }, { label: "Release condition", value: "Your acceptance" }] },
      ]),
    ] },
    invoices: { title: "Invoices", description: "Issued, paid and upcoming invoices.", blocks: [
      table("Invoices", ["Invoice", "Provider", "Amount", "Issued", "Due"], [
        { id: "INV-4411", cells: ["INV-4411", "Northwind Labs", money(12000), dateOnly(-6), dateOnly(9)], status: "pending" },
        { id: "INV-4402", cells: ["INV-4402", "Studio Merge", money(6400), dateOnly(-20), dateOnly(-5)], status: "overdue" },
        { id: "INV-4388", cells: ["INV-4388", "Amina K.", money(9500), dateOnly(-34), dateOnly(-19)], status: "paid" },
      ]),
    ] },
    disputes: { title: "Disputes", description: "Raise, evidence and track resolution.", blocks: [] },
    settings: { title: "Client settings", description: "Profile, notifications, billing and privacy.", blocks: [
      keyvalues("Account", [
        { label: "Organisation", value: "Harbor Analytics" },
        { label: "Primary contact", value: "you@harbor.example" },
        { label: "Billing currency", value: "USD" },
        { label: "Timezone", value: "Africa/Cairo (UTC+3)" },
      ]),
      keyvalues("Notifications", [
        { label: "Deliverable ready", value: "Email + in-app" },
        { label: "Change requests", value: "Email + in-app" },
        { label: "Payment reminders", value: "Email" },
        { label: "AI insights", value: "Weekly digest" },
      ]),
      actions("Account actions", "These affect billing and access for everyone in your workspace.", [
        { id: "close", label: "Close workspace", title: "Close this workspace", description: "Active engagements must be completed or cancelled first. Data is retained for 30 days.", acknowledgement: "I understand this closes access for everyone in the workspace.", confirmLabel: "Close workspace" },
      ]),
    ] },
  };
  return sectionsFrom("client", defs);
}

function businessSections(): Record<string, OrgSection> {
  const defs: Record<string, { title: string; description: string; blocks: Block[] }> = {
    index: {
      title: "Business overview",
      description: "External workforce, spend and delivery in one control surface.",
      blocks: [
        metrics([
          { label: "Active engagements", value: "23", hint: "8 vendors · 11 providers" },
          { label: "Committed spend (Q3)", value: money(1240000), trend: "-4% vs plan" },
          { label: "Pending approvals", value: "7", hint: "3 over 48h" },
          { label: "On-time delivery", value: "91%", trend: "+3pts" },
        ]),
        bars("Spend by department", [
          { label: "Product", value: 420000, max: 500000, hint: money(420000) + " of " + money(500000) },
          { label: "Marketing", value: 310000, max: 350000, hint: money(310000) + " of " + money(350000) },
          { label: "Data", value: 268000, max: 240000, hint: money(268000) + " of " + money(240000) + " — over budget" },
          { label: "Operations", value: 142000, max: 260000, hint: money(142000) + " of " + money(260000) },
        ]),
        rawList("Needs a decision", "", [
          { id: "a1", title: "PR-8814 — Vendor selection for data platform", subtitle: "3 quotes ready to compare", status: "pending", to: "/business/procurement" },
          { id: "a2", title: "Contract renewal — Vega Systems", subtitle: "Expires in 18 days", status: "pending", to: "/business/contracts" },
          { id: "a3", title: "Budget variance — Data department", subtitle: money(28000) + " over quarterly budget", status: "warning", to: "/business/spend" },
        ]),
        ai("AI insights", "Consolidation and timing are your two biggest levers this quarter.", [
          "Four separate marketing requests overlap in scope; bundling them into one solution would cut roughly " + money(46000) + ".",
          "Vega Systems delivers 12% faster than the vendor average but is priced 8% higher — net positive on time-critical work only.",
          "Approvals older than 48h correlate with a 9-day median delay in project start.",
        ]),
      ],
    },
    overview: {
      title: "Portfolio overview",
      description: "Health, delivery and outcomes across every engagement.",
      blocks: [
        metrics([
          { label: "Healthy", value: "16" },
          { label: "At risk", value: "5" },
          { label: "Blocked", value: "2" },
          { label: "Outcomes verified", value: "14 of 19" },
        ]),
        rawList("Portfolio", "", [
          { id: "p1", title: "Data platform modernisation", subtitle: "Vega Systems · Product", meta: [money(320000), "Due " + dateOnly(64)], status: "at_risk", progress: 52 },
          { id: "p2", title: "Lifecycle marketing overhaul", subtitle: "Northwind Labs · Marketing", meta: [money(180000), "Due " + dateOnly(30)], status: "healthy", progress: 71 },
          { id: "p3", title: "Warehouse migration", subtitle: "Atlas Partners · Data", meta: [money(240000), "Due " + dateOnly(12)], status: "blocked", progress: 44 },
        ]),
      ],
    },
    requests: {
      title: "Business requests",
      description: "Problem in, approved solution out — with budget and approval attached.",
      blocks: [
        metrics([{ label: "Draft", value: "2" }, { label: "In clarification", value: "3" }, { label: "Awaiting approval", value: "4" }, { label: "Quoted", value: "2" }]),
        rawList("Requests", "Each request carries clarifications, budget, approval, routes, quotes and matches.", [
          { id: "REQ-9021", title: "Modernise the customer data platform", subtitle: "Product · " + money(320000), meta: ["Approval: pending (CFO)", "Q4 start"], status: "awaiting_approval", to: "/client/requests/REQ-9021" },
          { id: "REQ-9014", title: "Reduce support handling time by 30%", subtitle: "Operations · " + money(120000), meta: ["Approval: approved", "3 quotes"], status: "quoted", to: "/client/requests/REQ-9014" },
          { id: "REQ-9008", title: "Stand up a growth analytics function", subtitle: "Marketing · " + money(90000), meta: ["In clarification"], status: "in_discovery", to: "/client/requests/REQ-9008" },
        ]),
        keyvalues("Request policy", [
          { label: "Under " + money(25000), value: "Department manager approval" },
          { label: money(25000) + "–" + money(150000), value: "Department head + finance" },
          { label: "Over " + money(150000), value: "CFO approval and procurement review" },
          { label: "Any vendor engagement", value: "Compliance check before contract" },
        ]),
      ],
    },
    solutions: { title: "Solutions", description: "Recommended and running solution engagements.", blocks: [
      rawList("Solution engagements", "", [
        { id: "bs1", title: "Customer data platform", subtitle: "Recommended route: managed outcome + squad", meta: ["Fit 0.88", money(320000)], status: "recommended" },
        { id: "bs2", title: "Support automation", subtitle: "Running · Northwind Labs", meta: ["71% complete"], status: "healthy", progress: 71 },
      ]),
    ] },
    talent: { title: "External talent", description: "Individual providers engaged across departments.", blocks: [
      table("Talent", ["Name", "Role", "Department", "Rate", "Availability", "Performance"], [
        { id: "bt1", cells: ["Amina K.", "Activation specialist", "Marketing", money(140) + "/h", "2 days/week", "4.9"], status: "active" },
        { id: "bt2", cells: ["Marc D.", "Data engineer", "Data", money(120) + "/h", "Full-time", "4.8"], status: "active" },
        { id: "bt3", cells: ["Sofia R.", "Product designer", "Product", money(110) + "/h", "From " + dateOnly(21), "4.7"], status: "pipeline" },
      ]),
    ] },
    teams: { title: "Teams", description: "Squads engaged for cross-functional delivery.", blocks: [
      rawList("Engaged squads", "", [
        { id: "bteam1", title: "Northwind Labs", subtitle: "4 people · product, data, design", meta: ["2 engagements", money(96000)], status: "active" },
        { id: "bteam2", title: "Atlas Partners", subtitle: "6 people · data engineering", meta: ["1 engagement", money(240000)], status: "at_risk" },
      ]),
    ] },
    vendors: { title: "Vendors", description: "Vendor profiles, contracts, performance, risk and spend.", blocks: [
      table("Vendor register", ["Vendor", "Contracts", "Active projects", "Performance", "Risk", "Spend YTD"], [
        { id: "v1", cells: ["Vega Systems", "2 (MSA + SOW)", "3", "4.8 · 96% on time", "Low", money(482000)], status: "approved" },
        { id: "v2", cells: ["Atlas Partners", "1 (SOW)", "1", "4.2 · 78% on time", "Medium", money(240000)], status: "watch" },
        { id: "v3", cells: ["Studio Merge", "1 (MSA)", "2", "4.7 · 94% on time", "Low", money(118000)], status: "approved" },
        { id: "v4", cells: ["Halcyon Data", "Expired", "0", "3.9 · 71% on time", "High", money(64000)], status: "blocked" },
      ]),
      notes("Vendor risk signals", [
        "Atlas Partners: two consecutive milestones delivered late on the warehouse migration.",
        "Halcyon Data: insurance certificate expired " + dateOnly(-22) + " — no new engagements can be started.",
        "Vega Systems: single-vendor concentration is 39% of external spend.",
      ]),
    ] },
    projects: { title: "Projects", description: "Delivery across departments and vendors.", blocks: [
      rawList("Projects", "", [
        { id: "prj_activation", title: "Trial-to-paid activation redesign", subtitle: "Northwind Labs · Product", meta: ["68% complete"], status: "at_risk", progress: 68, to: "/client/projects/prj_activation" },
        { id: "prj_dataroom", title: "Finance data room automation", subtitle: "Vega Systems · Finance", meta: ["41% complete"], status: "healthy", progress: 41, to: "/client/projects/prj_dataroom" },
      ]),
    ] },
    procurement: { title: "Procurement", description: "Purchase requests, approvals, vendor and quote comparison.", blocks: [] },
    approvals: { title: "Approvals", description: "Everything waiting on a decision, and who owns it.", blocks: [
      table("Approval queue", ["Item", "Type", "Amount", "Requested by", "Waiting", "Approver"], [
        { id: "ap1", cells: ["PR-8814 data platform", "Purchase request", money(320000), "R. Haddad", "3 days", "CFO"], status: "pending" },
        { id: "ap2", cells: ["CR-114 activation scope", "Change request", money(4200), "Northwind Labs", "1 day", "Product head"], status: "pending" },
        { id: "ap3", cells: ["INV-4411", "Invoice", money(12000), "Finance", "6 hours", "Finance manager"], status: "pending" },
        { id: "ap4", cells: ["Vendor onboarding — Studio Merge", "Vendor", "—", "Procurement", "Approved " + dateOnly(-2), "Compliance"], status: "approved" },
      ]),
      actions("Decisions", "Approvals commit budget and contractual obligations.", [
        { id: "approve", label: "Approve PR-8814", title: "Approve purchase request PR-8814", description: "Approving commits budget and allows procurement to issue a purchase order.", acknowledgement: "I approve committing " + money(320000) + " from the Product budget.", confirmLabel: "Approve request", details: [{ label: "Amount", value: money(320000) }, { label: "Vendor", value: "Vega Systems (recommended)" }, { label: "Budget line", value: "Product / FY26 Q4" }] },
        { id: "reject", label: "Reject PR-8814", title: "Reject purchase request PR-8814", description: "The requester is notified and must resubmit with changes.", acknowledgement: "I understand the requester will be notified with my reason.", confirmLabel: "Reject request" },
      ]),
    ] },
    contracts: { title: "Contracts", description: "Agreements, terms, renewals and expiry.", blocks: [
      table("Contracts", ["Contract", "Counterparty", "Type", "Value", "Signed", "Expires"], [
        { id: "ct1", cells: ["MSA-2201", "Vega Systems", "Master agreement", money(482000), dateOnly(-320), dateOnly(45)], status: "active" },
        { id: "ct2", cells: ["SOW-3312", "Atlas Partners", "Statement of work", money(240000), dateOnly(-90), dateOnly(12)], status: "expiring" },
        { id: "ct3", cells: ["MSA-2188", "Halcyon Data", "Master agreement", money(64000), dateOnly(-700), dateOnly(-22)], status: "expired" },
      ]),
      actions("Contract actions", "Contract changes are legally binding.", [
        { id: "renew", label: "Renew MSA-2201", title: "Renew master agreement MSA-2201", description: "Renews for 12 months on current commercial terms.", acknowledgement: "I have reviewed the terms and authorise renewal.", confirmLabel: "Renew contract", details: [{ label: "Term", value: "12 months" }, { label: "Value", value: money(482000) }, { label: "Effective", value: dateOnly(45) }] },
      ]),
    ] },
    finance: { title: "Finance", description: "Invoices, payments, fees and payouts across the portfolio.", blocks: [
      metrics([
        { label: "Invoiced (quarter)", value: money(864000) },
        { label: "Paid", value: money(712000) },
        { label: "Outstanding", value: money(152000), hint: "2 overdue" },
        { label: "Fees", value: money(31400) },
      ]),
      table("Recent invoices", ["Invoice", "Vendor", "Amount", "Due", "Department"], [
        { id: "bi1", cells: ["INV-7702", "Vega Systems", money(96000), dateOnly(11), "Product"], status: "pending" },
        { id: "bi2", cells: ["INV-7688", "Atlas Partners", money(56000), dateOnly(-4), "Data"], status: "overdue" },
        { id: "bi3", cells: ["INV-7671", "Studio Merge", money(18000), dateOnly(-18), "Marketing"], status: "paid" },
      ]),
    ] },
    spend: { title: "Spend", description: "Total, department, project, provider, category, trend and variance.", blocks: [
      metrics([
        { label: "Total spend YTD", value: money(3120000) },
        { label: "Budget", value: money(3400000) },
        { label: "Variance", value: "-" + money(280000), hint: "8% under plan" },
        { label: "Savings identified", value: money(146000), trend: "AI consolidation" },
      ]),
      bars("By provider", [
        { label: "Vega Systems", value: 482000, max: 600000, hint: money(482000) },
        { label: "Atlas Partners", value: 240000, max: 600000, hint: money(240000) },
        { label: "Northwind Labs", value: 196000, max: 600000, hint: money(196000) },
        { label: "Studio Merge", value: 118000, max: 600000, hint: money(118000) },
      ]),
      bars("By category", [
        { label: "Data & platform", value: 940000, max: 1200000, hint: money(940000) },
        { label: "Product & design", value: 720000, max: 1200000, hint: money(720000) },
        { label: "Marketing", value: 610000, max: 1200000, hint: money(610000) },
        { label: "Operations", value: 340000, max: 1200000, hint: money(340000) },
      ]),
      table("Variance by department", ["Department", "Budget", "Actual", "Variance", "Trend"], [
        { id: "d1", cells: ["Product", money(500000), money(420000), "-" + money(80000), "Stable"], status: "healthy" },
        { id: "d2", cells: ["Data", money(240000), money(268000), "+" + money(28000), "Rising"], status: "over" },
        { id: "d3", cells: ["Marketing", money(350000), money(310000), "-" + money(40000), "Falling"], status: "healthy" },
      ]),
    ] },
    analytics: { title: "Analytics", description: "Time to hire, project success, spend, provider performance, outcomes and savings.", blocks: [
      metrics([
        { label: "Time to first match", value: "31h", trend: "-6h" },
        { label: "Time to start", value: "9 days", trend: "-2 days" },
        { label: "Project success", value: "86%", trend: "+4pts" },
        { label: "Outcome verification", value: "74%", trend: "+11pts" },
      ]),
      bars("Provider performance", [
        { label: "Vega Systems", value: 96, max: 100, hint: "96% on time" },
        { label: "Northwind Labs", value: 94, max: 100, hint: "94% on time" },
        { label: "Studio Merge", value: 94, max: 100, hint: "94% on time" },
        { label: "Atlas Partners", value: 78, max: 100, hint: "78% on time" },
      ]),
      bars("Utilisation of contracted capacity", [
        { label: "Q1", value: 71, max: 100, hint: "71%" },
        { label: "Q2", value: 79, max: 100, hint: "79%" },
        { label: "Q3", value: 84, max: 100, hint: "84%" },
      ]),
    ] },
    "private-talent": { title: "Private talent network", description: "Your reserved bench across departments.", blocks: [
      metrics([{ label: "Bench size", value: "34" }, { label: "Available now", value: "9" }, { label: "Avg time to engage", value: "3 days" }, { label: "Bench spend YTD", value: money(640000) }]),
      table("Bench", ["Provider", "Type", "Department fit", "Availability", "Rate", "Performance"], [
        { id: "pt1", cells: ["Amina K.", "Specialist", "Marketing", "2 days/week", money(140) + "/h", "4.9"], status: "available" },
        { id: "pt2", cells: ["Marc D.", "Freelancer", "Data", "Full-time", money(120) + "/h", "4.8"], status: "engaged" },
        { id: "pt3", cells: ["Northwind Labs", "Squad", "Product", dateOnly(14), money(45000) + "/mo", "4.9"], status: "soon" },
      ]),
    ] },
    members: { title: "Members & roles", description: "People, roles, departments, teams and permissions.", blocks: [] },
    settings: { title: "Business settings", description: "Workspace, policy, billing and security.", blocks: [
      keyvalues("Workspace", [
        { label: "Organisation", value: "Harbor Group" },
        { label: "Plan", value: "Business" },
        { label: "Seats", value: "24 of 30" },
        { label: "Default currency", value: "USD" },
      ]),
      keyvalues("Policy", [
        { label: "Approval threshold", value: money(25000) },
        { label: "Vendor compliance", value: "Required before contract" },
        { label: "Escrow", value: "Mandatory for all milestones" },
        { label: "Data retention", value: "7 years" },
      ]),
    ] },
  };
  return sectionsFrom("business", defs);
}

function enterpriseSections(): Record<string, OrgSection> {
  const defs: Record<string, { title: string; description: string; blocks: Block[] }> = {
    workforce: {
      title: "Workforce",
      description: "Internal talent, freelancers, agencies, vendors and teams in one register.",
      blocks: [
        metrics([
          { label: "Total workforce", value: "1,284", hint: "912 internal · 372 external" },
          { label: "External cost run-rate", value: money(1840000) + "/mo" },
          { label: "Utilisation", value: "83%", trend: "+2pts" },
          { label: "Open assignments", value: "46" },
        ]),
        bars("Workforce composition", [
          { label: "Internal talent", value: 912, max: 1284, hint: "912" },
          { label: "Freelancers", value: 188, max: 1284, hint: "188" },
          { label: "Agencies", value: 96, max: 1284, hint: "96" },
          { label: "Vendor staff", value: 88, max: 1284, hint: "88" },
        ]),
        table("Workforce register", ["Worker", "Type", "Skills", "Availability", "Assignment", "Performance", "Cost"], [
          { id: "w1", cells: ["Amina K.", "Freelancer", "Activation, lifecycle", "2 days/week", "Growth analytics", "4.9", money(140) + "/h"], status: "assigned" },
          { id: "w2", cells: ["Northwind Labs", "Team", "Product, data, design", "From " + dateOnly(14), "—", "4.9", money(45000) + "/mo"], status: "available" },
          { id: "w3", cells: ["Vega Systems", "Vendor", "Data platform", "Contracted", "CDP modernisation", "4.8", money(96000) + "/mo"], status: "assigned" },
          { id: "w4", cells: ["J. Okafor", "Internal", "Data engineering", "Full-time", "Warehouse migration", "Exceeds", "—"], status: "assigned" },
          { id: "w5", cells: ["Studio Merge", "Agency", "Brand, design systems", "Booked", "Brand refresh", "4.7", money(18000) + "/mo"], status: "assigned" },
        ]),
      ],
    },
    "talent-pools": {
      title: "Talent pools",
      description: "Private pools with filters, members, availability, skills, performance and spend.",
      blocks: [
        rawList("Pools", "", [
          { id: "pool1", title: "Core delivery pool", subtitle: "24 members · product, data, design", meta: ["9 available", money(640000) + " spend YTD", "Avg 4.8"], status: "active" },
          { id: "pool2", title: "Regulated markets pool", subtitle: "12 members · compliance-cleared", meta: ["4 available", money(310000) + " spend YTD", "Avg 4.7"], status: "active" },
          { id: "pool3", title: "Emerging talent pool", subtitle: "31 members · supervised work", meta: ["18 available", money(96000) + " spend YTD"], status: "active" },
        ]),
        table("Core delivery pool members", ["Member", "Skills", "Availability", "Past performance", "Spend"], [
          { id: "pm1", cells: ["Amina K.", "Activation, lifecycle", "2 days/week", "4.9 · 3 verified outcomes", money(84000)], status: "available" },
          { id: "pm2", cells: ["Marc D.", "Data engineering", "Full-time", "4.8 · 1 verified outcome", money(126000)], status: "engaged" },
          { id: "pm3", cells: ["Northwind Labs", "Product squad", dateOnly(14), "4.9 · 2 verified outcomes", money(196000)], status: "soon" },
        ]),
        actions("Pool administration", "Pool changes affect who can be invited to private requests.", [
          { id: "create", label: "Create a pool", title: "Create a private talent pool", description: "Members you add can receive private requests from this organisation only.", acknowledgement: "I understand pool membership grants visibility of private requests.", confirmLabel: "Create pool" },
        ]),
      ],
    },
    vendors: {
      title: "Vendor management",
      description: "Profiles, contracts, projects, performance, risk, spend and compliance.",
      blocks: [
        metrics([{ label: "Active vendors", value: "38" }, { label: "Under review", value: "5" }, { label: "Blocked", value: "2" }, { label: "Vendor spend YTD", value: money(11400000) }]),
        table("Vendors", ["Vendor", "Contracts", "Projects", "Performance", "Risk", "Compliance", "Spend"], [
          { id: "ev1", cells: ["Vega Systems", "MSA + 3 SOW", "6", "4.8", "Low", "Complete", money(2840000)], status: "approved" },
          { id: "ev2", cells: ["Atlas Partners", "1 SOW", "2", "4.2", "Medium", "Expiring", money(940000)], status: "watch" },
          { id: "ev3", cells: ["Halcyon Data", "Expired", "0", "3.9", "High", "Lapsed", money(310000)], status: "blocked" },
          { id: "ev4", cells: ["Studio Merge", "MSA", "3", "4.7", "Low", "Complete", money(418000)], status: "approved" },
        ]),
        notes("Concentration and risk", [
          "Vega Systems represents 24% of total vendor spend — above the 20% concentration threshold.",
          "Atlas Partners performance has declined for two consecutive quarters.",
          "Halcyon Data is blocked from new engagements until compliance documents are renewed.",
        ]),
      ],
    },
    requests: {
      title: "Requests",
      description: "Demand across business units, with approval and sourcing route.",
      blocks: [
        metrics([{ label: "Open demand", value: "62 requests" }, { label: "Awaiting approval", value: "14" }, { label: "In sourcing", value: "21" }, { label: "Median time to start", value: "9 days" }]),
        table("Requests", ["Reference", "Business unit", "Need", "Budget", "Route", "Approval"], [
          { id: "er1", cells: ["REQ-9021", "Product", "Customer data platform", money(320000), "Managed outcome", "CFO pending"], status: "awaiting_approval" },
          { id: "er2", cells: ["REQ-9014", "Operations", "Support automation", money(120000), "Solution", "Approved"], status: "approved" },
          { id: "er3", cells: ["REQ-8998", "Data", "Two senior data engineers", money(84000), "Talent hire", "Approved"], status: "sourcing" },
        ]),
      ],
    },
    assignments: {
      title: "Assignments",
      description: "Who is assigned where, for how long, at what cost.",
      blocks: [
        metrics([{ label: "Active assignments", value: "212" }, { label: "Ending in 30 days", value: "27" }, { label: "Over capacity", value: "6" }, { label: "Unstaffed roles", value: "9" }]),
        table("Assignments", ["Worker", "Role", "Project", "Start", "End", "Capacity", "Budget"], [
          { id: "as1", cells: ["Amina K.", "Activation lead", "Growth analytics", dateOnly(-40), dateOnly(140), "2 days/week", money(9500) + "/mo"], status: "active" },
          { id: "as2", cells: ["Marc D.", "Data engineer", "Warehouse migration", dateOnly(-90), dateOnly(12), "Full-time", money(19200) + "/mo"], status: "ending" },
          { id: "as3", cells: ["Northwind Labs", "Delivery squad", "Activation redesign", dateOnly(-30), dateOnly(21), "4 people", money(45000) + "/mo"], status: "active" },
          { id: "as4", cells: ["J. Okafor", "Tech lead", "CDP modernisation", dateOnly(-12), dateOnly(180), "60%", "Internal"], status: "over_capacity" },
        ]),
        actions("Assignment changes", "Assignments commit cost and capacity.", [
          { id: "assign", label: "Assign talent", title: "Create an assignment", description: "Reserves the worker's capacity and commits the assignment budget.", acknowledgement: "I confirm the budget line and capacity for this assignment.", confirmLabel: "Create assignment", details: [{ label: "Capacity", value: "Reserved immediately" }, { label: "Budget", value: "Charged monthly to the project" }] },
          { id: "end", label: "End an assignment", title: "End an assignment early", description: "Notice terms apply and remaining committed budget may still be charged.", acknowledgement: "I understand notice terms and remaining commitments may apply.", confirmLabel: "End assignment" },
        ]),
      ],
    },
    compliance: {
      title: "Compliance",
      description: "Verification, documents, expiry, country, classification and audit.",
      blocks: [
        metrics([{ label: "Compliant", value: "341 of 372" }, { label: "Expiring in 30 days", value: "18" }, { label: "Lapsed", value: "13" }, { label: "Open audit items", value: "4" }]),
        table("Compliance register", ["Provider", "Country", "Verification", "Documents", "Expires", "Classification", "Risk"], [
          { id: "cm1", cells: ["Amina K.", "Egypt", "Identity + tax", "3 of 3", dateOnly(210), "Independent contractor", "Low"], status: "compliant" },
          { id: "cm2", cells: ["Atlas Partners", "United Kingdom", "Entity + insurance", "4 of 5", dateOnly(21), "Vendor entity", "Medium"], status: "expiring" },
          { id: "cm3", cells: ["Halcyon Data", "United States", "Entity", "2 of 5", dateOnly(-22), "Vendor entity", "High"], status: "lapsed" },
          { id: "cm4", cells: ["Marc D.", "Germany", "Identity + tax", "3 of 3", dateOnly(96), "Independent contractor", "Low"], status: "compliant" },
        ]),
        notes("Worker classification (placeholder)", [
          "Classification guidance shown here is a placeholder and not legal advice.",
          "Country-specific rules will be evaluated by the compliance engine once connected.",
          "Assignments flagged medium or high risk require a review before extension.",
        ]),
        timeline("Audit trail", [
          { id: "au1", title: "Insurance certificate uploaded", at: dateOnly(-3), detail: "Atlas Partners · reviewed by Compliance" },
          { id: "au2", title: "Vendor blocked from new engagements", at: dateOnly(-22), detail: "Halcyon Data · automatic policy action" },
          { id: "au3", title: "Classification review completed", at: dateOnly(-40), detail: "12 contractors reviewed, no changes" },
        ]),
      ],
    },
    procurement: { title: "Procurement", description: "Purchase requests, approvals, vendor and quote comparison.", blocks: [] },
    spend: {
      title: "Spend",
      description: "Total, departments, projects, providers, categories, trend, budget and variance.",
      blocks: [
        metrics([
          { label: "Total spend YTD", value: money(11400000) },
          { label: "Budget", value: money(12600000) },
          { label: "Variance", value: "-" + money(1200000), hint: "9.5% under plan" },
          { label: "Run-rate", value: money(1840000) + "/mo" },
        ]),
        bars("Trend by quarter", [
          { label: "Q1", value: 2480000, max: 3400000, hint: money(2480000) },
          { label: "Q2", value: 2960000, max: 3400000, hint: money(2960000) },
          { label: "Q3", value: 3240000, max: 3400000, hint: money(3240000) },
          { label: "Q4 (forecast)", value: 2720000, max: 3400000, hint: money(2720000) },
        ]),
        bars("By business unit", [
          { label: "Technology", value: 4200000, max: 5000000, hint: money(4200000) },
          { label: "Commercial", value: 2900000, max: 3200000, hint: money(2900000) },
          { label: "Operations", value: 2400000, max: 2800000, hint: money(2400000) },
          { label: "Corporate", value: 1900000, max: 1600000, hint: money(1900000) + " — over budget" },
        ]),
        table("Variance", ["Dimension", "Budget", "Actual", "Variance", "Owner"], [
          { id: "ev_1", cells: ["Technology", money(5000000), money(4200000), "-" + money(800000), "CTO"], status: "healthy" },
          { id: "ev_2", cells: ["Corporate", money(1600000), money(1900000), "+" + money(300000), "COO"], status: "over" },
          { id: "ev_3", cells: ["Commercial", money(3200000), money(2900000), "-" + money(300000), "CRO"], status: "healthy" },
        ]),
      ],
    },
    analytics: {
      title: "Workforce analytics",
      description: "Time to hire, project success, spend, provider performance, outcome, savings and utilisation.",
      blocks: [
        metrics([
          { label: "Time to hire", value: "11 days", trend: "-3 days" },
          { label: "Project success", value: "88%", trend: "+5pts" },
          { label: "Outcome verified", value: "79%", trend: "+9pts" },
          { label: "Savings realised", value: money(1460000), trend: "vs. agency baseline" },
        ]),
        bars("Utilisation by workforce type", [
          { label: "Internal", value: 87, max: 100, hint: "87%" },
          { label: "Freelancers", value: 81, max: 100, hint: "81%" },
          { label: "Agencies", value: 74, max: 100, hint: "74%" },
          { label: "Vendor staff", value: 92, max: 100, hint: "92%" },
        ]),
        bars("Provider performance index", [
          { label: "Vega Systems", value: 96, max: 100, hint: "96" },
          { label: "Northwind Labs", value: 94, max: 100, hint: "94" },
          { label: "Studio Merge", value: 91, max: 100, hint: "91" },
          { label: "Atlas Partners", value: 78, max: 100, hint: "78" },
        ]),
        ai("What the numbers say", "Outcome verification is the strongest predictor of repeat success.", [
          "Engagements with a verified baseline are 2.3× more likely to be renewed.",
          "Time to hire dropped after private pools were introduced for regulated markets.",
          "Agency utilisation below 75% suggests over-contracted capacity in two business units.",
        ]),
      ],
    },
    integrations: { title: "Integrations", description: "Connect the systems your workforce already runs on.", blocks: [] },
    sso: {
      title: "Single sign-on",
      description: "SAML and OIDC configuration for workforce access.",
      blocks: [
        keyvalues("Status", [
          { label: "Provider", value: "Okta (SAML 2.0)" },
          { label: "Status", value: "Enabled" },
          { label: "Enforced", value: "All members except break-glass admin" },
          { label: "Last metadata sync", value: dateOnly(-6) },
        ]),
        keyvalues("Endpoints", [
          { label: "ACS URL", value: "https://app.example.com/sso/saml/acs" },
          { label: "Entity ID", value: "urn:ovria:enterprise:harbor" },
          { label: "Name ID format", value: "EmailAddress" },
          { label: "Signing certificate", value: "Expires " + dateOnly(240) },
        ]),
        actions("SSO changes", "Changing SSO affects how everyone signs in.", [
          { id: "enforce", label: "Enforce SSO for all members", title: "Enforce SSO", description: "Password sign-in is disabled for every member except the break-glass admin.", acknowledgement: "I understand members without an identity provider account will lose access.", confirmLabel: "Enforce SSO" },
        ]),
      ],
    },
    scim: {
      title: "SCIM provisioning",
      description: "Automatic user and group lifecycle from your identity provider.",
      blocks: [
        metrics([{ label: "Provisioned users", value: "1,102" }, { label: "Groups synced", value: "38" }, { label: "Last sync", value: "12 min ago" }, { label: "Sync errors", value: "2" }]),
        table("Recent sync events", ["Event", "Object", "Result", "At"], [
          { id: "sc1", cells: ["User created", "n.reyes@harbor.example", "Success", dateOnly(0)], status: "success" },
          { id: "sc2", cells: ["Group updated", "eng-data-platform", "Success", dateOnly(0)], status: "success" },
          { id: "sc3", cells: ["User deprovisioned", "k.mensah@harbor.example", "Success", dateOnly(-1)], status: "success" },
          { id: "sc4", cells: ["User updated", "t.novak@harbor.example", "Failed — missing department", dateOnly(-1)], status: "error" },
        ]),
        notes("Attribute mapping", [
          "userName → email", "displayName → full name", "department → department", "manager → approval routing",
        ]),
      ],
    },
    members: { title: "Members & organisation", description: "Members, roles, departments, teams, permissions and invitations.", blocks: [] },
    settings: {
      title: "Enterprise settings",
      description: "Workspace, security, data residency and policy.",
      blocks: [
        keyvalues("Workspace", [
          { label: "Organisation", value: "Harbor Group Enterprise" },
          { label: "Workspaces", value: "Client OS · Business OS · Enterprise" },
          { label: "Members", value: "1,102" },
          { label: "Data residency", value: "EU (Frankfurt)" },
        ]),
        keyvalues("Security policy", [
          { label: "SSO", value: "Enforced" },
          { label: "SCIM", value: "Enabled" },
          { label: "Session lifetime", value: "8 hours" },
          { label: "Audit log retention", value: "7 years" },
        ]),
        actions("Policy changes", "These apply to every workspace under the enterprise account.", [
          { id: "residency", label: "Change data residency", title: "Change data residency region", description: "Migration is scheduled with your account team and can take up to 14 days.", acknowledgement: "I understand this schedules a data migration across all workspaces.", confirmLabel: "Request change" },
        ]),
      ],
    },
  };
  return sectionsFrom("enterprise", defs);
}

function sectionsFrom(
  persona: OrgPersona,
  defs: Record<string, { title: string; description: string; blocks: Block[] }>,
): Record<string, OrgSection> {
  const out: Record<string, OrgSection> = {};
  for (const [key, def] of Object.entries(defs)) {
    out[key] = { key, persona, ...def };
  }
  return out;
}

const SECTIONS: Record<OrgPersona, Record<string, OrgSection>> = {
  client: clientSections(),
  business: businessSections(),
  enterprise: enterpriseSections(),
};

/* --------------------------------- requests -------------------------------- */

const REQUESTS: ClientRequest[] = [
  {
    id: "REQ-2041",
    reference: "REQ-2041",
    title: "Reduce trial-to-paid drop-off",
    problem:
      "Roughly 71% of trial accounts never complete their first meaningful workflow. Revenue is flat while signups grow, and we cannot tell whether the problem is onboarding, product value or pricing.",
    status: "in_discovery",
    budget: money(45000),
    timeline: "10 weeks",
    createdAt: dateOnly(-6),
    owner: "You",
    approval: { required: true, approver: "Finance manager", status: "pending", note: "Approval required above " + money(25000) + "." },
    clarifications: [
      { id: "q1", question: "Which trial segment matters most commercially?", answer: "Mid-market teams of 20–200 people." },
      { id: "q2", question: "What is the first meaningful workflow?", answer: "Connecting a data source and publishing one dashboard." },
      { id: "q3", question: "Do you have event-level analytics today?", answer: "Partial — product events exist, billing events do not." },
      { id: "q4", question: "What outcome would make this a success?", answer: "" },
    ],
    recommendedRoutes: [
      { id: "rt1", label: "Solution with a delivery squad", rationale: "The problem spans research, product and lifecycle — a single specialist would stall on dependencies.", fit: 0.88, price: money(45000) },
      { id: "rt2", label: "Managed outcome", rationale: "Best if you want the provider accountable for the activation number, not the deliverables.", fit: 0.79, price: money(62000) },
      { id: "rt3", label: "Talent hire (activation specialist)", rationale: "Cheapest path, but requires your team to own analytics and engineering work.", fit: 0.64, price: money(9500) + "/mo" },
    ],
    quotes: [
      { id: "qt1", provider: "Northwind Labs", price: money(45000), timeline: "10 weeks", includes: ["Activation research", "Onboarding redesign", "Lifecycle messaging", "Instrumentation"], risk: "low" },
      { id: "qt2", provider: "Vega Systems", price: money(62000), timeline: "12 weeks", includes: ["Managed outcome", "Dedicated PM", "Guaranteed measurement"], risk: "low" },
      { id: "qt3", provider: "Amina K.", price: money(28000), timeline: "14 weeks", includes: ["Strategy", "Lifecycle messaging"], risk: "medium" },
    ],
    matches: [
      { id: "mt1", name: "Northwind Labs", type: "Squad of 4", score: 94, why: ["3 verified activation outcomes in B2B SaaS", "Available from " + dateOnly(7), "Timezone overlap 6h"], rate: money(45000) },
      { id: "mt2", name: "Amina K.", type: "Activation specialist", score: 89, why: ["Ran the same play at two analytics companies", "2 days/week available now"], rate: money(140) + "/h" },
      { id: "mt3", name: "Vega Systems", type: "Managed outcome vendor", score: 82, why: ["Accountable for the metric, not the hours", "Starts in 2 weeks"], rate: money(62000) },
    ],
    activity: [
      { id: "ac1", title: "Request created", at: dateOnly(-6), detail: "Problem statement submitted from the discovery composer" },
      { id: "ac2", title: "AI clarification round 1", at: dateOnly(-6), detail: "4 questions generated, 3 answered" },
      { id: "ac3", title: "Routes proposed", at: dateOnly(-5), detail: "3 delivery shapes ranked by fit" },
      { id: "ac4", title: "Quotes received", at: dateOnly(-2), detail: "3 providers responded" },
    ],
  },
  {
    id: "REQ-2038",
    reference: "REQ-2038",
    title: "Automate the finance data room",
    problem: "Month-end close takes nine days because evidence is collected by hand across four systems.",
    status: "quoted",
    budget: money(60000),
    timeline: "12 weeks",
    createdAt: dateOnly(-19),
    owner: "You",
    approval: { required: true, approver: "CFO", status: "approved", note: "Approved " + dateOnly(-12) + "." },
    clarifications: [
      { id: "q1", question: "Which systems hold the evidence?", answer: "ERP, billing, bank feeds and the data warehouse." },
      { id: "q2", question: "What is an acceptable close duration?", answer: "Four days." },
    ],
    recommendedRoutes: [
      { id: "rt1", label: "Managed outcome", rationale: "Close duration is measurable and the provider can own it end to end.", fit: 0.91, price: money(60000) },
      { id: "rt2", label: "Solution with a squad", rationale: "Viable, but you would own the measurement and hand-offs.", fit: 0.72, price: money(48000) },
    ],
    quotes: [
      { id: "qt1", provider: "Vega Systems", price: money(60000), timeline: "12 weeks", includes: ["Pipeline build", "Evidence automation", "Close runbook", "Outcome verification"], risk: "low" },
      { id: "qt2", provider: "Atlas Partners", price: money(52000), timeline: "14 weeks", includes: ["Pipeline build", "Runbook"], risk: "medium" },
    ],
    matches: [
      { id: "mt1", name: "Vega Systems", type: "Managed outcome vendor", score: 93, why: ["Two verified close-time outcomes", "Compliance documents complete"], rate: money(60000) },
      { id: "mt2", name: "Atlas Partners", type: "Data squad", score: 71, why: ["Strong pipeline engineering", "78% on-time record"], rate: money(52000) },
    ],
    activity: [
      { id: "ac1", title: "Request created", at: dateOnly(-19), detail: "Submitted by finance" },
      { id: "ac2", title: "Approved by CFO", at: dateOnly(-12), detail: money(60000) + " committed" },
      { id: "ac3", title: "Quotes received", at: dateOnly(-7), detail: "2 providers responded" },
    ],
  },
  {
    id: "REQ-2035",
    reference: "REQ-2035",
    title: "Fractional data lead, 2 days a week",
    problem: "We need senior data leadership without a full-time hire while the platform stabilises.",
    status: "matching",
    budget: money(9000) + "/mo",
    timeline: "6 months",
    createdAt: dateOnly(-31),
    owner: "Data department",
    approval: { required: false, approver: "—", status: "approved", note: "Below approval threshold." },
    clarifications: [{ id: "q1", question: "Which days are non-negotiable?", answer: "Tuesday and Thursday." }],
    recommendedRoutes: [{ id: "rt1", label: "Talent hire", rationale: "A single senior individual fits the shape of the need.", fit: 0.94, price: money(9000) + "/mo" }],
    quotes: [{ id: "qt1", provider: "Marc D.", price: money(9000) + "/mo", timeline: "6 months", includes: ["2 days per week", "Roadmap ownership", "Hiring support"], risk: "low" }],
    matches: [
      { id: "mt1", name: "Marc D.", type: "Fractional data lead", score: 91, why: ["Two fractional leadership engagements verified", "Tuesday/Thursday available"], rate: money(9000) + "/mo" },
      { id: "mt2", name: "J. Okafor", type: "Data architect", score: 76, why: ["Deep platform experience", "Availability from " + dateOnly(28)], rate: money(11000) + "/mo" },
    ],
    activity: [
      { id: "ac1", title: "Request created", at: dateOnly(-31), detail: "Submitted by the data department" },
      { id: "ac2", title: "Matching started", at: dateOnly(-30), detail: "8 candidates screened" },
    ],
  },
];

// Business/enterprise references reuse the same detail shape.
const REQUEST_ALIASES: Record<string, string> = {
  "REQ-9021": "REQ-2038",
  "REQ-9014": "REQ-2041",
  "REQ-9008": "REQ-2035",
};

/* ---------------------------- project workspaces --------------------------- */

function workspace(id: string): ProjectWorkspace | undefined {
  const base = WORKSPACES[id];
  if (base) return base;
  // A project funded through checkout opens its own day-zero workspace.
  if (/^(PRJ|prj)[-_]/.test(id)) return kickoffWorkspace(id);
  return undefined;
}

const activationWorkspace: ProjectWorkspace = {
  id: "prj_activation",
  name: "Trial-to-paid activation redesign",
  client: "Harbor Analytics",
  provider: "Northwind Labs (squad of 4)",
  engagementType: "Solution",
  health: "at_risk",
  healthExplanation:
    "Two milestones are on track, but instrumentation slipped 4 days waiting on analytics access. The acceptance window for milestone 2 now overlaps the client review holiday, which is the real risk to the end date.",
  progress: 68,
  startedAt: dateOnly(-30),
  dueAt: dateOnly(21),
  summary:
    "Redesign the first-run experience and lifecycle messaging so mid-market trials reach their first published dashboard within 48 hours.",
  metrics: [
    { label: "Progress", value: "68%", hint: "11 of 16 tasks done" },
    { label: "Budget used", value: money(30600) + " of " + money(45000) },
    { label: "Days remaining", value: "21", hint: "Due " + dateOnly(21) },
    { label: "Open risks", value: "3", hint: "1 high severity" },
  ],
  timeline: [
    { id: "tl1", title: "Kick-off and discovery", at: dateOnly(-30), detail: "Completed" },
    { id: "tl2", title: "Milestone 1 — Activation research", at: dateOnly(-16), detail: "Accepted and paid" },
    { id: "tl3", title: "Milestone 2 — Onboarding redesign", at: dateOnly(3), detail: "In review" },
    { id: "tl4", title: "Milestone 3 — Instrumentation & lifecycle", at: dateOnly(17), detail: "Not started" },
    { id: "tl5", title: "Outcome verification window", at: dateOnly(21), detail: "Measurement over 14 days" },
  ],
  tasks: [
    {
      name: "Backlog",
      cards: [
        { id: "t1", title: "Billing event instrumentation", assignee: "Marc D.", priority: "high", due: dateOnly(9), dependsOn: "Analytics access" },
        { id: "t2", title: "Lifecycle email sequence v2", assignee: "Amina K.", priority: "medium", due: dateOnly(12) },
      ],
    },
    {
      name: "In progress",
      cards: [
        { id: "t3", title: "First-run checklist UI", assignee: "Sofia R.", priority: "high", due: dateOnly(4) },
        { id: "t4", title: "Empty-state copy pass", assignee: "Amina K.", priority: "low", due: dateOnly(6) },
      ],
    },
    {
      name: "In review",
      cards: [{ id: "t5", title: "Onboarding flow prototype", assignee: "Sofia R.", priority: "urgent", due: dateOnly(2) }],
    },
    {
      name: "Done",
      cards: [
        { id: "t6", title: "Activation funnel analysis", assignee: "Marc D.", priority: "high", due: dateOnly(-18) },
        { id: "t7", title: "12 customer interviews", assignee: "Amina K.", priority: "medium", due: dateOnly(-22) },
      ],
    },
  ],
  milestones: [
    { id: "ms1", name: "Activation research", due: dateOnly(-16), progress: 100, amount: money(15000), payment: "released", acceptance: "accepted", deliverables: ["Funnel analysis", "Interview synthesis"] },
    { id: "ms2", name: "Onboarding redesign", due: dateOnly(3), progress: 82, amount: money(18000), payment: "funded", acceptance: "in_review", deliverables: ["Prototype", "Checklist UI", "Copy pass"] },
    { id: "ms3", name: "Instrumentation & lifecycle", due: dateOnly(17), progress: 12, amount: money(12000), payment: "unfunded", acceptance: "pending", deliverables: ["Event tracking", "Lifecycle sequence"] },
  ],
  deliverables: [
    { id: "dl1", name: "Onboarding flow prototype", milestone: "Onboarding redesign", submittedAt: dateOnly(-2), status: "in_review", reviewer: "You", note: "Review window closes " + dateOnly(3) },
    { id: "dl2", name: "First-run checklist UI", milestone: "Onboarding redesign", submittedAt: dateOnly(-1), status: "submitted", reviewer: "You", note: "Awaiting first review" },
    { id: "dl3", name: "Interview synthesis", milestone: "Activation research", submittedAt: dateOnly(-18), status: "accepted", reviewer: "You", note: "Accepted " + dateOnly(-16) },
    { id: "dl4", name: "Funnel analysis v1", milestone: "Activation research", submittedAt: dateOnly(-24), status: "revision_requested", reviewer: "You", note: "Segment split was missing; resubmitted as v2" },
  ],
  files: [
    { id: "f1", name: "activation-funnel-analysis.pdf", size: "2.4 MB", owner: "Marc D.", at: dateOnly(-18), room: "shared" },
    { id: "f2", name: "onboarding-prototype-v3.fig", size: "18.1 MB", owner: "Sofia R.", at: dateOnly(-2), room: "shared" },
    { id: "f3", name: "interview-transcripts.zip", size: "44.7 MB", owner: "Amina K.", at: dateOnly(-22), room: "data_room" },
    { id: "f4", name: "revenue-cohorts-2026.csv", size: "1.1 MB", owner: "Harbor Analytics", at: dateOnly(-26), room: "data_room" },
  ],
  messages: [
    { id: "m1", author: "Sam (Northwind Labs)", at: dateOnly(0), body: "Analytics access came through — we recovered two of the four lost days." },
    { id: "m2", author: "You", at: dateOnly(-1), body: "Reviewing the prototype tomorrow morning. Anything you want me to look at first?" },
    { id: "m3", author: "Sofia R.", at: dateOnly(-2), body: "Prototype submitted. The checklist is the part we most want feedback on." },
  ],
  meetings: [
    { id: "mt1", title: "Sprint review", at: dateOnly(4), attendees: ["You", "Sam", "Sofia R."] },
    { id: "mt2", title: "Milestone 2 acceptance walkthrough", at: dateOnly(2), attendees: ["You", "Sam"] },
  ],
  approvals: [
    { id: "ap1", title: "Change request CR-114", requestedBy: "Northwind Labs", due: dateOnly(2), status: "pending" },
    { id: "ap2", title: "Milestone 3 funding", requestedBy: "Platform", due: dateOnly(6), status: "pending" },
    { id: "ap3", title: "Data room access for Marc D.", requestedBy: "Northwind Labs", due: dateOnly(-4), status: "approved" },
  ],
  changeRequests: [
    {
      id: "CR-114",
      title: "Add billing event instrumentation",
      originalScope: "Product event tracking only, using the existing analytics pipeline.",
      requestedChange: "Add billing and subscription events so activation can be tied to revenue outcomes.",
      timelineImpact: "+6 days",
      budgetImpact: "+" + money(4200),
      dependencies: ["Access to the billing system", "Data engineering review"],
      status: "pending",
      raisedBy: "Northwind Labs",
    },
    {
      id: "CR-109",
      title: "Extend interview sample to 12 customers",
      originalScope: "8 customer interviews.",
      requestedChange: "12 interviews to cover the mid-market segment properly.",
      timelineImpact: "+3 days",
      budgetImpact: "+" + money(1800),
      dependencies: ["Customer recruiting"],
      status: "approved",
      raisedBy: "Northwind Labs",
    },
  ],
  qa: [
    { id: "qa1", check: "Accessibility audit on the first-run flow", status: "passed", detail: "WCAG AA, keyboard path verified" },
    { id: "qa2", check: "Analytics events fire on every checklist step", status: "pending", detail: "Blocked by instrumentation work" },
    { id: "qa3", check: "Copy review against the brand voice guide", status: "passed", detail: "Reviewed by Studio Merge" },
    { id: "qa4", check: "Load test of the onboarding endpoints", status: "failed", detail: "p95 at 1.9s — target is 800ms" },
  ],
  risks: [
    {
      id: "rk1",
      title: "Acceptance window overlaps the client review holiday",
      severity: "high",
      probability: 0.6,
      impact: "Milestone 2 acceptance could slip a week, pushing the outcome window past the quarter.",
      owner: "You",
      mitigation: "Nominate a backup reviewer or move the acceptance window forward by three days.",
      aiRecommendation: "Nominate a backup reviewer today — this is the cheapest fix and removes the whole risk.",
    },
    {
      id: "rk2",
      title: "Onboarding endpoints fail the load test",
      severity: "medium",
      probability: 0.45,
      impact: "The redesigned flow may be slow for large workspaces at launch.",
      owner: "Marc D.",
      mitigation: "Cache the workspace summary query and re-run the load test before milestone 3.",
      aiRecommendation: "Schedule the cache work inside milestone 3 rather than raising a change request.",
    },
    {
      id: "rk3",
      title: "Billing event access is not yet granted",
      severity: "medium",
      probability: 0.35,
      impact: "Revenue attribution for activation would be incomplete.",
      owner: "Harbor Analytics",
      mitigation: "Approve CR-114 and grant read access to the billing system.",
      aiRecommendation: "Approve CR-114 this week; every day of delay moves the outcome window by a day.",
    },
  ],
  dependencies: [
    { id: "dp1", title: "Analytics warehouse access", owner: "Harbor Analytics", status: "resolved", blocks: "Instrumentation" },
    { id: "dp2", title: "Billing system read access", owner: "Harbor Analytics", status: "pending", blocks: "CR-114, revenue attribution" },
    { id: "dp3", title: "Brand voice sign-off", owner: "Studio Merge", status: "resolved", blocks: "Lifecycle messaging" },
  ],
  activity: [
    { id: "av1", title: "Deliverable submitted", at: dateOnly(-1), detail: "First-run checklist UI by Sofia R." },
    { id: "av2", title: "Change request raised", at: dateOnly(-2), detail: "CR-114 · +6 days, +" + money(4200) },
    { id: "av3", title: "Milestone 1 payment released", at: dateOnly(-16), detail: money(15000) + " released from escrow" },
    { id: "av4", title: "QA check failed", at: dateOnly(-3), detail: "Load test p95 1.9s" },
  ],
  aiPm: {
    summary:
      "Milestone 2 is 82% done and in review. The end date still holds if acceptance happens this week and CR-114 is decided.",
    changed: [
      "Analytics access was granted, recovering 2 of the 4 lost days.",
      "CR-114 was raised: +6 days and +" + money(4200) + ".",
      "Load test failed at p95 1.9s against an 800ms target.",
    ],
    late: ["Billing event instrumentation (4 days behind)", "Lifecycle email sequence v2 (2 days behind)"],
    blocked: ["Analytics events QA check — waiting on instrumentation", "Revenue attribution — waiting on billing access"],
    riskPrediction:
      "62% chance of a one-week slip if milestone 2 acceptance is not completed before " + dateOnly(3) + ".",
    recommendedActions: [
      "Review the onboarding prototype today and either accept or request one consolidated revision.",
      "Decide CR-114 before " + dateOnly(2) + " so instrumentation can start in the same sprint.",
      "Nominate a backup reviewer for the holiday week.",
    ],
    resourceIssue: "Sofia R. is at 110% capacity next week across two projects; the checklist UI is the likely casualty.",
    deadlinePrediction: "Forecast completion " + dateOnly(24) + " (3 days after the contract date) at current pace.",
  },
  contract: {
    id: "SOW-4471",
    type: "Statement of work — fixed scope, milestone based",
    signedAt: dateOnly(-32),
    value: money(45000),
    terms: [
      "Three milestones, each funded into escrow before work begins.",
      "Acceptance window of 5 business days per deliverable.",
      "Two rounds of revision included per deliverable.",
      "Outcome verification over a 14-day measurement window after delivery.",
      "Either party may terminate with 14 days' notice; funded milestones are settled pro rata.",
    ],
  },
  finance: {
    milestones: [
      { label: "Milestone 1 — Activation research", amount: money(15000), status: "released" },
      { label: "Milestone 2 — Onboarding redesign", amount: money(18000), status: "funded" },
      { label: "Milestone 3 — Instrumentation & lifecycle", amount: money(12000), status: "unfunded" },
    ],
    invoices: [
      { id: "INV-4411", amount: money(12000), status: "pending", due: dateOnly(9) },
      { id: "INV-4390", amount: money(18000), status: "paid", due: dateOnly(-10) },
      { id: "INV-4372", amount: money(15000), status: "paid", due: dateOnly(-24) },
    ],
    payments: [
      { id: "PMT-8821", amount: money(18000), method: "Bank transfer", at: dateOnly(-12) },
      { id: "PMT-8790", amount: money(15000), method: "Bank transfer", at: dateOnly(-26) },
    ],
    fees: money(1350) + " platform fee (3%)",
    payouts: money(33000) + " released to Northwind Labs",
    refunds: "None",
    credits: money(450) + " service credit applied for the late QA environment",
  },
  outcome: {
    metric: "Trial-to-paid conversion for mid-market accounts",
    baseline: "6.2%",
    target: "14.0%",
    current: "9.8%",
    measurement: "14-day cohort conversion measured in the warehouse, verified against billing events",
    evidence: ["Cohort query snapshot " + dateOnly(-4), "Warehouse dashboard link", "Activation funnel export"],
    dependencies: ["Billing event access", "Two full cohorts after launch"],
    confidence: 0.71,
    acceptance: "measuring",
  },
};

function derivedWorkspace(id: string, name: string, provider: string, health: ProjectWorkspace["health"], progress: number): ProjectWorkspace {
  return {
    ...activationWorkspace,
    id,
    name,
    provider,
    health,
    progress,
    metrics: [
      { label: "Progress", value: `${progress}%` },
      ...activationWorkspace.metrics.slice(1),
    ],
  };
}

/** A project that was just funded through checkout: kickoff state, nothing delivered yet. */
function kickoffWorkspace(id: string): ProjectWorkspace {
  return {
    ...activationWorkspace,
    id,
    name: "New engagement",
    provider: "Your selected provider",
    engagementType: "Scoped project",
    health: "healthy",
    healthExplanation:
      "Funded and scheduled. Nothing is late yet — the first checkpoint is the kickoff call, then milestone 1 acceptance.",
    progress: 0,
    startedAt: dateOnly(0),
    dueAt: dateOnly(45),
    summary:
      "Scope, price and milestones were agreed during discovery. Escrow is funded and released milestone by milestone, only after you accept the work.",
    metrics: [
      { label: "Progress", value: "0%", hint: "Kickoff scheduled" },
      { label: "Escrow funded", value: money(15000), hint: "Milestone 1" },
      { label: "Days remaining", value: "45", hint: "Due " + dateOnly(45) },
      { label: "Open risks", value: "0", hint: "None flagged yet" },
    ],
    timeline: [
      { id: "k1", title: "Project funded", at: dateOnly(0), detail: "Escrow held by USAM" },
      { id: "k2", title: "Kickoff call", at: dateOnly(2), detail: "Scheduled with the provider" },
      { id: "k3", title: "Milestone 1 delivery", at: dateOnly(14), detail: "Not started" },
      { id: "k4", title: "Milestone 2 delivery", at: dateOnly(32), detail: "Not started" },
      { id: "k5", title: "Outcome verification", at: dateOnly(45), detail: "Measured after acceptance" },
    ],
    tasks: [
      {
        name: "Backlog",
        cards: [
          { id: "kt1", title: "Share access and source material", assignee: "You", priority: "high", due: dateOnly(2) },
          { id: "kt2", title: "Agree working rhythm and check-in slot", assignee: "Provider", priority: "medium", due: dateOnly(2) },
        ],
      },
      { name: "In progress", cards: [{ id: "kt3", title: "Kickoff call", assignee: "Both", priority: "high", due: dateOnly(2) }] },
      { name: "In review", cards: [] },
      { name: "Done", cards: [{ id: "kt4", title: "Contract signed and funded", assignee: "You", priority: "high", due: dateOnly(0) }] },
    ],
    milestones: activationWorkspace.milestones.map((m, index) => ({
      ...m,
      due: dateOnly(index === 0 ? 14 : index === 1 ? 32 : 45),
      progress: 0,
      payment: index === 0 ? "funded" : "unfunded",
      acceptance: "pending",
    })),
    deliverables: [],
    files: [],
    messages: [
      { id: "km1", author: "USAM", at: dateOnly(0), body: "Project funded. Escrow is held until you accept each milestone." },
    ],
    meetings: [{ id: "kmt1", title: "Kickoff call", at: dateOnly(2), attendees: ["You", "Provider"] }],
    approvals: [],
    changeRequests: [],
    risks: [],
    activity: [{ id: "ka1", title: "Project created from discovery", at: dateOnly(0), detail: "Scope, price and milestones carried over from your brief" }],
    aiPm: {
      ...activationWorkspace.aiPm,
      summary: "Nothing to flag yet. The first signal will come from the kickoff call and the milestone 1 checkpoint.",
      changed: [],
      late: [],
      blocked: [],
      riskPrediction: "Too early to predict. Access delays are the most common cause of week-one slippage.",
      recommendedActions: ["Share access before the kickoff call", "Confirm who accepts deliverables on your side"],
      resourceIssue: "None detected.",
      deadlinePrediction: "On track for " + dateOnly(45),
    },
    outcome: {
      ...activationWorkspace.outcome,
      current: "Not measured yet",
      evidence: [],
      confidence: 0.5,
      acceptance: "not_started",
    },
  };
}

const WORKSPACES: Record<string, ProjectWorkspace> = {
  prj_activation: activationWorkspace,
  prj_dataroom: derivedWorkspace("prj_dataroom", "Finance data room automation", "Vega Systems", "healthy", 41),
  prj_retainer: derivedWorkspace("prj_retainer", "Growth analytics retainer", "Amina K.", "healthy", 62),
  prj_brand: derivedWorkspace("prj_brand", "Brand system refresh", "Studio Merge", "at_risk", 85),
};

/* --------------------------------- disputes -------------------------------- */

const DISPUTES: Dispute[] = [
  {
    id: "DSP-3021",
    project: "Brand system refresh",
    reason: "Delivered brand kit is missing the motion guidelines agreed in the statement of work.",
    status: "evidence",
    openedAt: dateOnly(-5),
    amount: money(6400),
    evidence: ["SOW section 3.2", "Deliverable v2 file list", "Message thread " + dateOnly(-9)],
    deliverables: ["Brand guidelines v3", "Motion guidelines (missing)"],
    messages: [
      { id: "dm1", author: "You", at: dateOnly(-5), body: "Motion guidelines were in scope but are not in the delivered kit." },
      { id: "dm2", author: "Studio Merge", at: dateOnly(-4), body: "Agreed they are in scope. We can deliver them within 6 working days." },
      { id: "dm3", author: "Mediation", at: dateOnly(-3), body: "Evidence window open until " + dateOnly(2) + "." },
    ],
    timeline: [
      { id: "dt1", title: "Dispute opened", at: dateOnly(-5), detail: money(6400) + " held" },
      { id: "dt2", title: "Provider responded", at: dateOnly(-4), detail: "Accepted scope, proposed remedy" },
      { id: "dt3", title: "Evidence window", at: dateOnly(-3), detail: "Closes " + dateOnly(2) },
    ],
    resolution: "Proposed: deliver motion guidelines within 6 working days, no refund.",
  },
];

/* ------------------------------- members ---------------------------------- */

const MEMBERS: OrgMember[] = [
  { id: "u1", name: "You", email: "you@harbor.example", role: "owner", department: "Executive", team: "Leadership", status: "active", permissions: ["All permissions"] },
  { id: "u2", name: "R. Haddad", email: "r.haddad@harbor.example", role: "procurement", department: "Procurement", team: "Sourcing", status: "active", permissions: ["Create purchase requests", "Compare quotes", "Manage vendors"] },
  { id: "u3", name: "N. Reyes", email: "n.reyes@harbor.example", role: "finance", department: "Finance", team: "Controlling", status: "active", permissions: ["Approve invoices", "View spend", "Release payments"] },
  { id: "u4", name: "T. Novak", email: "t.novak@harbor.example", role: "manager", department: "Product", team: "Activation", status: "active", permissions: ["Create requests", "Approve up to " + money(25000), "Manage projects"] },
  { id: "u5", name: "K. Mensah", email: "k.mensah@harbor.example", role: "member", department: "Data", team: "Platform", status: "invited", permissions: ["Create requests", "View projects"] },
  { id: "u6", name: "L. Fischer", email: "l.fischer@harbor.example", role: "viewer", department: "Marketing", team: "Lifecycle", status: "suspended", permissions: ["View projects"] },
];

const DEPARTMENTS = ["Executive", "Product", "Data", "Marketing", "Operations", "Finance", "Procurement"];
const TEAMS = ["Leadership", "Activation", "Platform", "Lifecycle", "Sourcing", "Controlling"];

/* -------------------------------- procurement ------------------------------ */

const PROCUREMENT = {
  request: {
    id: "PR-8814",
    title: "Customer data platform modernisation",
    requester: "R. Haddad · Procurement",
    department: "Product",
    budgetLine: "Product / FY26 Q4",
    amount: money(320000),
    need: "Replace three stitched-together pipelines with one governed customer data platform.",
    status: "awaiting_approval" as const,
    createdAt: dateOnly(-3),
  },
  approvals: [
    { id: "pa1", step: "Department head", approver: "T. Novak", status: "approved", at: dateOnly(-2) },
    { id: "pa2", step: "Finance", approver: "N. Reyes", status: "approved", at: dateOnly(-1) },
    { id: "pa3", step: "CFO", approver: "M. Aziz", status: "pending", at: "—" },
  ],
  vendors: [
    { id: "pv1", name: "Vega Systems", performance: "4.8 · 96% on time", risk: "Low", compliance: "Complete", spendYtd: money(482000), concentration: "24% of vendor spend" },
    { id: "pv2", name: "Atlas Partners", performance: "4.2 · 78% on time", risk: "Medium", compliance: "Expiring " + dateOnly(21), spendYtd: money(240000), concentration: "12% of vendor spend" },
    { id: "pv3", name: "Northwind Labs", performance: "4.9 · 94% on time", risk: "Low", compliance: "Complete", spendYtd: money(196000), concentration: "9% of vendor spend" },
  ],
  quotes: [
    { id: "pq1", vendor: "Vega Systems", price: money(320000), timeline: "20 weeks", payment: "4 milestones", warranty: "90 days", includes: ["Discovery", "Platform build", "Migration", "Runbook", "Outcome verification"], excludes: ["Third-party licences"] },
    { id: "pq2", vendor: "Atlas Partners", price: money(268000), timeline: "26 weeks", payment: "Monthly", warranty: "30 days", includes: ["Platform build", "Migration"], excludes: ["Discovery", "Runbook", "Outcome verification"] },
    { id: "pq3", vendor: "Northwind Labs", price: money(342000), timeline: "18 weeks", payment: "4 milestones", warranty: "120 days", includes: ["Discovery", "Platform build", "Migration", "Runbook", "Enablement"], excludes: ["Licences", "24/7 support"] },
  ],
  recommendation:
    "Vega Systems is the balanced choice: 16% cheaper than Northwind Labs with a comparable delivery record, and the only quote whose scope covers outcome verification at this price. Atlas Partners is cheapest but excludes discovery and has an expiring compliance document.",
  po: {
    number: "PO-2026-0418 (draft)",
    vendor: "Vega Systems",
    amount: money(320000),
    currency: "USD",
    terms: "Net 30 · 4 milestone payments",
    costCentre: "PRD-4402",
    deliveryDate: dateOnly(140),
  },
  invoice: { id: "INV-7702", amount: money(96000), status: "pending", due: dateOnly(11), milestone: "Milestone 1 — discovery & architecture" },
};

/* --------------------------------- handler --------------------------------- */

export function orgHandler(resource: string, id: string | undefined, extra: string | undefined, body: Record<string, unknown>): unknown {
  const pageOf = <T,>(results: T[]) => ({ count: results.length, next: null, previous: null, results });
  const notFound = (message: string): never => {
    throw { status: 404, code: "not_found", message, fieldErrors: null };
  };

  switch (resource) {
    case "sections": {
      const persona = (id ?? "client") as OrgPersona;
      const key = extra ?? "index";
      const section = SECTIONS[persona]?.[key];
      if (!section) return notFound(`No section ${persona}/${key}`);
      return section;
    }
    case "requests": {
      if (!id) return pageOf(REQUESTS);
      const target = REQUEST_ALIASES[id] ?? id;
      const found = REQUESTS.find((r) => r.id === target);
      if (!found) return notFound(`Request ${id} not found`);
      return { ...found, reference: id, id };
    }
    case "request-answer": {
      const target = REQUEST_ALIASES[String(body["id"] ?? "")] ?? String(body["id"] ?? "");
      const found = REQUESTS.find((r) => r.id === target) ?? REQUESTS[0]!;
      const questionId = String(body["questionId"] ?? "");
      return {
        ...found,
        clarifications: found.clarifications.map((c) =>
          c.id === questionId ? { ...c, answer: String(body["answer"] ?? "") } : c,
        ),
      };
    }
    case "projects": {
      if (!id) return pageOf(Object.values(WORKSPACES));
      const found = workspace(id);
      if (!found) return notFound(`Project ${id} not found`);
      return found;
    }
    case "disputes": {
      if (id) {
        const found = DISPUTES.find((d) => d.id === id);
        if (!found) return notFound(`Dispute ${id} not found`);
        return found;
      }
      return pageOf(DISPUTES);
    }
    case "dispute-open": {
      const dispute: Dispute = {
        ...DISPUTES[0]!,
        id: `DSP-${3000 + Math.floor(Math.random() * 900)}`,
        project: String(body["project"] ?? "Untitled project"),
        reason: String(body["reason"] ?? ""),
        status: "open",
        openedAt: new Date().toISOString().slice(0, 10),
        resolution: "Awaiting provider response.",
      };
      return dispute;
    }
    case "integrations": {
      if (id === "toggle") {
        const key = String(body["id"] ?? "");
        const found = INTEGRATIONS.find((i) => i.id === key);
        if (!found) return notFound(`Integration ${key} not found`);
        return { ...found, status: found.status === "connected" ? "available" : "connected" };
      }
      return pageOf(INTEGRATIONS);
    }
    case "members": {
      if (id === "invite") {
        return {
          id: `u_${Date.now()}`,
          name: String(body["name"] ?? "New member"),
          email: String(body["email"] ?? ""),
          role: (body["role"] as OrgMember["role"]) ?? "member",
          department: String(body["department"] ?? "Product"),
          team: String(body["team"] ?? "Activation"),
          status: "invited",
          permissions: ["Create requests", "View projects"],
        } satisfies OrgMember;
      }
      return pageOf(MEMBERS);
    }
    case "org": {
      return {
        departments: DEPARTMENTS,
        teams: TEAMS,
        workspaces: [
          { id: "ws_client", name: "Harbor Analytics", persona: "client", plan: "Growth" },
          { id: "ws_business", name: "Harbor Group", persona: "business", plan: "Business" },
          { id: "ws_enterprise", name: "Harbor Group Enterprise", persona: "enterprise", plan: "Enterprise" },
        ],
      };
    }
    case "procurement":
      return PROCUREMENT;
    default:
      return notFound(`Unknown org resource ${resource}`);
  }
}
