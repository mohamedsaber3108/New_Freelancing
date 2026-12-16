/**
 * Deterministic mock brain for the freelancer operating system.
 * Everything here is fabricated data shaped exactly like the future Django REST
 * responses, so screens exercise real states without a backend.
 */
import type {
  AgentMessage,
  AIRecommendation,
  AvailabilityPlan,
  CapacityPlan,
  CaseStudy,
  ClientRecord,
  Earnings,
  FreelancerAnalytics,
  FreelancerOverview,
  FreelancerProject,
  FreelancerService,
  FreelancerSettings,
  GrowthPlan,
  Invoice,
  LaunchpadState,
  LearningPlan,
  Lead,
  Opportunity,
  PortfolioItem,
  PricingIntelligence,
  ProposalDoc,
  Reputation,
  Retainer,
  SkillRecord,
} from "@/types/freelancer";

const hash = (value: string) =>
  Math.abs([...value].reduce((acc, char) => (acc * 31 + char.charCodeAt(0)) | 0, 11));

const day = (offset: number) => {
  const base = new Date("2026-09-06T09:00:00.000Z");
  base.setUTCDate(base.getUTCDate() + offset);
  return base.toISOString();
};

const dateOnly = (offset: number) => day(offset).slice(0, 10);

/* ------------------------------- opportunities ------------------------------ */

const OPPORTUNITY_SEED: {
  title: string;
  summary: string;
  engagementType: string;
  skills: string[];
  budget: [number, number];
  model: string;
  timeline: string;
  client: Opportunity["client"];
  risk: Opportunity["clientRisk"];
  riskReasons: string[];
  hours: number;
}[] = [
  {
    title: "Reduce trial-to-paid drop-off for a B2B analytics SaaS",
    summary:
      "Activation stalls after day 3. They need a diagnosis, an instrumentation fix and a re-designed onboarding sequence with measurable lift.",
    engagementType: "Managed outcome",
    skills: ["Lifecycle analytics", "Product analytics", "Experimentation", "Onboarding design"],
    budget: [9000, 14000],
    model: "Milestone-based",
    timeline: "6 weeks",
    client: { name: "Northwind Metrics", type: "Scale-up", country: "Netherlands", verified: true, hires: 14, rating: 4.8 },
    risk: "low",
    riskReasons: ["14 previous hires, all funded upfront", "Average payment release: 2 days", "Clear success metric agreed in brief"],
    hours: 14,
  },
  {
    title: "Rebuild checkout conversion for a DTC skincare brand",
    summary:
      "Cart abandonment sits at 78%. Wants a conversion audit, a rebuilt checkout flow and a 90-day experiment roadmap.",
    engagementType: "Service",
    skills: ["Conversion design", "Shopify", "Payments", "A/B testing"],
    budget: [4500, 7000],
    model: "Fixed price",
    timeline: "4 weeks",
    client: { name: "Aurelia Skin", type: "SMB", country: "UAE", verified: true, hires: 5, rating: 4.6 },
    risk: "medium",
    riskReasons: ["Two scope changes on the previous contract", "Decision maker not yet on the thread", "Budget ceiling below your usual range"],
    hours: 10,
  },
  {
    title: "LLM evaluation harness for a support automation team",
    summary:
      "They ship an AI support agent weekly and have no regression safety net. Needs an eval dataset, scoring harness and CI gate.",
    engagementType: "Talent hire",
    skills: ["LLM engineering", "Evaluation", "Python", "CI/CD"],
    budget: [12000, 18000],
    model: "Weekly retainer",
    timeline: "3 months",
    client: { name: "Helpdesk Labs", type: "Series A", country: "United States", verified: true, hires: 9, rating: 4.9 },
    risk: "low",
    riskReasons: ["Escrow funded before kickoff on every hire", "Technical counterpart assigned", "Well-defined acceptance criteria"],
    hours: 20,
  },
  {
    title: "Analytics warehouse clean-up before a Series B raise",
    summary: "Metrics disagree across tools. Needs a single source of truth, dbt models and a board-ready dashboard.",
    engagementType: "Solution",
    skills: ["Analytics engineering", "dbt", "Warehouse modelling", "BI"],
    budget: [15000, 22000],
    model: "Milestone-based",
    timeline: "8 weeks",
    client: { name: "Cadence Health", type: "Scale-up", country: "United Kingdom", verified: true, hires: 3, rating: 4.4 },
    risk: "medium",
    riskReasons: ["Data access approval still pending", "Three stakeholders with different definitions", "Timeline tied to an external fundraise"],
    hours: 18,
  },
  {
    title: "Fractional growth lead for a marketplace launch",
    summary: "Pre-launch marketplace needs positioning, pricing and a first acquisition engine over two quarters.",
    engagementType: "Retainer",
    skills: ["Growth strategy", "Pricing", "Positioning", "Paid acquisition"],
    budget: [6000, 9000],
    model: "Monthly retainer",
    timeline: "6 months",
    client: { name: "Souq Collective", type: "Startup", country: "Egypt", verified: false, hires: 0, rating: 0 },
    risk: "high",
    riskReasons: ["First hire on the platform, no payment history", "Identity not yet verified", "Budget not funded into escrow"],
    hours: 8,
  },
  {
    title: "Design system consolidation across three product lines",
    summary: "Fragmented UI across web, mobile and admin. Wants one token system, component audit and migration plan.",
    engagementType: "Custom project",
    skills: ["Design systems", "Tokens", "Accessibility", "Documentation"],
    budget: [8000, 11000],
    model: "Fixed price",
    timeline: "7 weeks",
    client: { name: "Vector Retail", type: "Enterprise", country: "Germany", verified: true, hires: 22, rating: 4.7 },
    risk: "low",
    riskReasons: ["Enterprise-verified with procurement in place", "Historically pays within terms", "Dedicated design counterpart"],
    hours: 16,
  },
];

export const mockOpportunityFeed: Opportunity[] = OPPORTUNITY_SEED.map((seed, index) => {
  const id = `opp_${index + 1}`;
  const score = 96 - index * 5 - (hash(seed.title) % 4);
  return {
    id,
    title: seed.title,
    summary: seed.summary,
    engagementType: seed.engagementType,
    matchScore: score,
    whyMatched: [
      `${seed.skills[0]} is one of your three strongest verified skills`,
      `You delivered ${2 + (index % 4)} comparable engagements with verified outcomes`,
      `Budget sits ${index % 2 === 0 ? "inside" : "just under"} your target range`,
      `Start date fits your ${seed.hours}h/week open capacity`,
    ],
    budget: { min: seed.budget[0], max: seed.budget[1], currency: "USD", model: seed.model },
    timeline: seed.timeline,
    startsAt: dateOnly(4 + index * 3),
    client: seed.client,
    clientRisk: seed.risk,
    clientRiskReasons: seed.riskReasons,
    similarPastWork: [
      { title: `${seed.skills[0]} programme for a ${seed.client.type.toLowerCase()}`, outcome: `+${18 + index * 4}% on the target metric` },
      { title: `${seed.engagementType} delivery in ${seed.timeline}`, outcome: "Accepted first review, no overruns" },
    ],
    availabilityFit: {
      fits: seed.hours <= 18,
      note:
        seed.hours <= 18
          ? `Fits alongside your current commitments (${seed.hours}h/week)`
          : `Needs ${seed.hours}h/week — you would be overbooked by ${seed.hours - 18}h`,
      hoursPerWeek: seed.hours,
    },
    status: "new",
    postedAt: day(-1 - index),
    skills: seed.skills,
  };
});

/* --------------------------------- overview -------------------------------- */

const RECOMMENDATIONS: AIRecommendation[] = [
  {
    id: "rec_1",
    kind: "opportunity",
    title: "Respond to Helpdesk Labs within 12 hours",
    rationale: "Your win rate on LLM evaluation work is 71%, and this client funds escrow before kickoff.",
    impact: "Est. $15,000 over 3 months",
    confidence: 0.86,
    requiresConfirmation: true,
    action: "Generate proposal",
  },
  {
    id: "rec_2",
    kind: "pricing",
    title: "Raise your analytics package by 12%",
    rationale: "You have won 9 of the last 11 analytics quotes at the top of your range, and demand is up 18% this quarter.",
    impact: "+$640 per average project",
    confidence: 0.74,
    requiresConfirmation: true,
    action: "Review pricing",
  },
  {
    id: "rec_3",
    kind: "follow_up",
    title: "Follow up with Aurelia Skin",
    rationale: "Proposal was viewed twice, no reply for 5 days. Similar follow-ups convert 34% of the time.",
    impact: "$6,200 pipeline at risk",
    confidence: 0.68,
    requiresConfirmation: false,
    action: "Draft follow-up",
  },
  {
    id: "rec_4",
    kind: "capacity",
    title: "You are 92% booked in three weeks",
    rationale: "Two milestones overlap in week 40. Accepting another 18h/week engagement would put you over capacity.",
    impact: "Protects on-time delivery score",
    confidence: 0.91,
    requiresConfirmation: false,
    action: "Adjust availability",
  },
  {
    id: "rec_5",
    kind: "client_risk",
    title: "Souq Collective is unverified and unfunded",
    rationale: "No payment history and escrow not funded. Comparable engagements had a 3x higher dispute rate.",
    impact: "Avoid $9,000 exposure",
    confidence: 0.79,
    requiresConfirmation: true,
    action: "Request escrow funding",
  },
];

export const mockOverview: FreelancerOverview = {
  headline: "You are on track for your strongest quarter — two decisions need you today.",
  metrics: [
    { id: "revenue", label: "Revenue (90 days)", value: "$48,600", delta: "+18% vs last quarter", tone: "success" },
    { id: "pipeline", label: "Open pipeline", value: "$61,200", delta: "7 live opportunities", tone: "neutral" },
    { id: "active", label: "Active projects", value: "4", delta: "1 in client review", tone: "neutral" },
    { id: "utilisation", label: "Utilisation", value: "78%", delta: "Target 80%", tone: "success" },
    { id: "win", label: "Win rate", value: "62%", delta: "+9 pts", tone: "success" },
    { id: "repeat", label: "Repeat clients", value: "58%", delta: "7 of 12 clients", tone: "success" },
    { id: "reputation", label: "Reputation", value: "4.89", delta: "Top 4% in category", tone: "success" },
    { id: "response", label: "Response time", value: "3.2h", delta: "Under your 6h goal", tone: "success" },
  ],
  revenue: [
    { month: "Apr", earned: 11200, pipeline: 8000 },
    { month: "May", earned: 13800, pipeline: 9400 },
    { month: "Jun", earned: 12400, pipeline: 12000 },
    { month: "Jul", earned: 15600, pipeline: 14500 },
    { month: "Aug", earned: 17400, pipeline: 16800 },
    { month: "Sep", earned: 15600, pipeline: 20400 },
  ],
  activeProjects: [
    { id: "prj_1", name: "Activation rebuild", client: "Northwind Metrics", progress: 62, state: "In progress" },
    { id: "prj_2", name: "Checkout conversion sprint", client: "Aurelia Skin", progress: 88, state: "Client review" },
    { id: "prj_3", name: "Eval harness", client: "Helpdesk Labs", progress: 34, state: "In progress" },
    { id: "prj_4", name: "Warehouse clean-up", client: "Cadence Health", progress: 12, state: "Kickoff" },
  ],
  deadlines: [
    { id: "dl_1", project: "Checkout conversion sprint", client: "Aurelia Skin", milestone: "Final acceptance", dueAt: dateOnly(2), daysLeft: 2, risk: "medium" },
    { id: "dl_2", project: "Activation rebuild", client: "Northwind Metrics", milestone: "Experiment launch", dueAt: dateOnly(5), daysLeft: 5, risk: "low" },
    { id: "dl_3", project: "Eval harness", client: "Helpdesk Labs", milestone: "Dataset sign-off", dueAt: dateOnly(9), daysLeft: 9, risk: "low" },
    { id: "dl_4", project: "Warehouse clean-up", client: "Cadence Health", milestone: "Access + audit", dueAt: dateOnly(12), daysLeft: 12, risk: "high" },
  ],
  utilisationPct: 78,
  capacityHours: { committed: 28, available: 8 },
  winRatePct: 62,
  repeatClientsPct: 58,
  availability: "limited",
  reputationScore: 4.89,
  recommendations: RECOMMENDATIONS,
};

/* --------------------------------- services -------------------------------- */

export const mockFreelancerServices: FreelancerService[] = [
  {
    id: "svc_1",
    title: "Activation diagnosis and onboarding rebuild",
    slug: "activation-diagnosis",
    description:
      "A six-week programme that finds where new users stall, rebuilds the first-run experience and proves the lift with a controlled experiment.",
    category: "Growth & lifecycle",
    skills: ["Lifecycle analytics", "Onboarding design", "Experimentation"],
    deliverables: ["Activation diagnosis report", "Instrumentation fix list", "Redesigned onboarding flow", "Experiment readout"],
    packages: [
      { id: "pkg_1", name: "Diagnosis", price: 2400, deliveryDays: 10, revisions: 1, includes: ["Funnel audit", "Instrumentation review", "Priority list"] },
      { id: "pkg_2", name: "Diagnosis + rebuild", price: 6800, deliveryDays: 28, revisions: 2, includes: ["Everything in Diagnosis", "Onboarding redesign", "Copy and spec", "Handover session"] },
      { id: "pkg_3", name: "Managed outcome", price: 12500, deliveryDays: 45, revisions: 3, includes: ["Everything in rebuild", "Experiment run", "Weekly monitoring", "Verified outcome report"] },
    ],
    addOns: [
      { name: "Extra experiment cycle", price: 1200, days: 10 },
      { name: "Team enablement workshop", price: 850, days: 2 },
      { name: "Priority delivery", price: 950, days: 0 },
    ],
    timeline: "10 to 45 days depending on package",
    requirements: ["Analytics access (read-only)", "One product counterpart", "Agreed success metric"],
    faq: [
      { q: "What if the metric does not move?", a: "The managed outcome package includes a second experiment cycle at no extra cost." },
      { q: "Do you work with our tooling?", a: "Yes — Amplitude, Mixpanel, PostHog and warehouse-native setups." },
    ],
    portfolio: ["Northwind Metrics activation", "Cadence Health onboarding"],
    status: "published",
    stats: { views: 1840, orders: 11, conversionPct: 4.2, rating: 4.9 },
  },
  {
    id: "svc_2",
    title: "LLM evaluation harness setup",
    slug: "llm-eval-harness",
    description: "Ship AI features weekly without regressions: eval dataset, scoring harness and a CI gate your team owns.",
    category: "AI engineering",
    skills: ["LLM engineering", "Evaluation", "Python"],
    deliverables: ["Eval dataset", "Scoring harness", "CI gate", "Runbook"],
    packages: [
      { id: "pkg_4", name: "Starter harness", price: 3200, deliveryDays: 14, revisions: 1, includes: ["50-case dataset", "Scoring script", "Local runner"] },
      { id: "pkg_5", name: "Team harness", price: 7400, deliveryDays: 30, revisions: 2, includes: ["200-case dataset", "CI integration", "Dashboards", "Training"] },
    ],
    addOns: [
      { name: "Adversarial test pack", price: 1400, days: 7 },
      { name: "Monthly regression review", price: 900, days: 0 },
    ],
    timeline: "2 to 4 weeks",
    requirements: ["Repo access", "Sample production traces", "Owner for CI changes"],
    faq: [{ q: "Which models?", a: "Model-agnostic — the harness scores outputs, not vendors." }],
    portfolio: ["Helpdesk Labs eval harness"],
    status: "published",
    stats: { views: 960, orders: 5, conversionPct: 3.1, rating: 4.8 },
  },
  {
    id: "svc_3",
    title: "Pricing and packaging teardown",
    slug: "pricing-teardown",
    description: "A focused two-week review of pricing, packaging and expansion paths, with a tested recommendation.",
    category: "Strategy",
    skills: ["Pricing", "Positioning", "Growth strategy"],
    deliverables: ["Pricing teardown", "Packaging options", "Willingness-to-pay read", "Rollout plan"],
    packages: [
      { id: "pkg_6", name: "Teardown", price: 1900, deliveryDays: 10, revisions: 1, includes: ["Current-state review", "Three packaging options"] },
    ],
    addOns: [{ name: "Customer interviews (5)", price: 1500, days: 7 }],
    timeline: "10 days",
    requirements: ["Current price list", "Last 12 months of deal data"],
    faq: [{ q: "Do you run the rollout?", a: "Rollout support is available as a separate retainer." }],
    portfolio: ["Souq Collective pricing"],
    status: "draft",
    stats: { views: 210, orders: 0, conversionPct: 0, rating: 0 },
  },
];

/* -------------------------------- proposals -------------------------------- */

export const mockProposals: ProposalDoc[] = [
  {
    id: "prop_1",
    opportunityId: "opp_2",
    opportunityTitle: "Rebuild checkout conversion for a DTC skincare brand",
    client: "Aurelia Skin",
    status: "viewed",
    value: 6200,
    currency: "USD",
    sentAt: day(-5),
    scope: ["Conversion audit of the full checkout", "Rebuilt checkout flow spec", "90-day experiment roadmap"],
    approach: ["Instrument the funnel and isolate the drop-off", "Rebuild the highest-loss step first", "Prove the lift with a controlled test"],
    timeline: [
      { phase: "Audit", duration: "Week 1", output: "Drop-off map with revenue impact" },
      { phase: "Rebuild", duration: "Weeks 2-3", output: "New checkout flow and copy" },
      { phase: "Validate", duration: "Week 4", output: "Experiment readout" },
    ],
    price: [
      { line: "Conversion audit", amount: 1800 },
      { line: "Checkout rebuild", amount: 3400 },
      { line: "Experiment and readout", amount: 1000 },
    ],
    evidence: ["78% → 54% abandonment for a comparable DTC brand", "Verified outcome report from Vector Retail"],
    caseStudies: ["Vector Retail checkout consolidation"],
    terms: ["50% on kickoff, 50% on acceptance", "Two revision rounds included", "14-day acceptance window"],
    aiNotes: ["Client compares on speed — lead with the 4-week timeline", "Add the abandonment benchmark to the opening paragraph"],
  },
  {
    id: "prop_2",
    opportunityId: "opp_3",
    opportunityTitle: "LLM evaluation harness for a support automation team",
    client: "Helpdesk Labs",
    status: "draft",
    value: 14800,
    currency: "USD",
    sentAt: null,
    scope: ["Eval dataset from production traces", "Scoring harness", "CI regression gate"],
    approach: ["Mine real failures first", "Score what the business cares about", "Gate releases automatically"],
    timeline: [
      { phase: "Dataset", duration: "Weeks 1-2", output: "200 scored cases" },
      { phase: "Harness", duration: "Weeks 3-6", output: "Runner + dashboards" },
      { phase: "CI gate", duration: "Weeks 7-12", output: "Blocking checks and runbook" },
    ],
    price: [
      { line: "Dataset construction", amount: 4200 },
      { line: "Harness build", amount: 7200 },
      { line: "CI integration and training", amount: 3400 },
    ],
    evidence: ["Cut regression escapes by 62% at a comparable Series A"],
    caseStudies: ["Helpdesk pilot readout"],
    terms: ["Monthly milestones", "Escrow funded per milestone", "Source code owned by the client"],
    aiNotes: ["Technical buyer — keep the approach section concrete", "Name the CI stack explicitly"],
  },
  {
    id: "prop_3",
    opportunityId: "opp_1",
    opportunityTitle: "Reduce trial-to-paid drop-off for a B2B analytics SaaS",
    client: "Northwind Metrics",
    status: "won",
    value: 12500,
    currency: "USD",
    sentAt: day(-38),
    scope: ["Activation diagnosis", "Onboarding rebuild", "Managed experiment"],
    approach: ["Diagnose", "Rebuild", "Prove"],
    timeline: [{ phase: "Full programme", duration: "6 weeks", output: "Verified activation lift" }],
    price: [{ line: "Managed outcome package", amount: 12500 }],
    evidence: ["Verified +24% activation for a similar analytics product"],
    caseStudies: ["Northwind pilot"],
    terms: ["Milestone escrow", "Outcome verification on acceptance"],
    aiNotes: ["Won at full rate — reuse this structure for outcome deals"],
  },
];

/* --------------------------------- projects -------------------------------- */

export const mockFreelancerProjects: FreelancerProject[] = [
  {
    id: "prj_1",
    name: "Activation rebuild",
    client: "Northwind Metrics",
    engagementType: "Managed outcome",
    state: "in_progress",
    progress: 62,
    budget: 12500,
    paid: 6250,
    startedAt: dateOnly(-24),
    dueAt: dateOnly(18),
    health: "on_track",
    milestones: [
      { id: "ms_1", name: "Diagnosis", due: dateOnly(-14), status: "accepted", amount: 3750 },
      { id: "ms_2", name: "Onboarding rebuild", due: dateOnly(4), status: "in_progress", amount: 5000 },
      { id: "ms_3", name: "Verified outcome", due: dateOnly(18), status: "pending", amount: 3750 },
    ],
    deliverables: [
      { name: "Activation diagnosis report", status: "accepted" },
      { name: "Instrumentation fix list", status: "accepted" },
      { name: "Redesigned onboarding flow", status: "in review" },
      { name: "Experiment readout", status: "not started" },
    ],
    risks: ["Experiment needs 2 weeks of traffic — start by Friday to hold the date"],
    outcomeTargets: [
      { metric: "Trial-to-paid", target: "+20%", current: "+11%" },
      { metric: "Day-3 activation", target: "55%", current: "48%" },
    ],
    activity: [
      { at: day(-2), text: "Client approved the new onboarding copy." },
      { at: day(-5), text: "AI monitoring flagged a tracking gap on step 3." },
    ],
  },
  {
    id: "prj_2",
    name: "Checkout conversion sprint",
    client: "Aurelia Skin",
    engagementType: "Service",
    state: "client_review",
    progress: 88,
    budget: 6200,
    paid: 3100,
    startedAt: dateOnly(-30),
    dueAt: dateOnly(2),
    health: "at_risk",
    milestones: [
      { id: "ms_4", name: "Audit", due: dateOnly(-22), status: "accepted", amount: 1800 },
      { id: "ms_5", name: "Rebuild", due: dateOnly(-6), status: "accepted", amount: 3400 },
      { id: "ms_6", name: "Experiment readout", due: dateOnly(2), status: "in review", amount: 1000 },
    ],
    deliverables: [
      { name: "Conversion audit", status: "accepted" },
      { name: "Checkout rebuild spec", status: "accepted" },
      { name: "Experiment readout", status: "in review" },
    ],
    risks: ["Client has not responded for 5 days — acceptance window closes in 2 days"],
    outcomeTargets: [{ metric: "Cart abandonment", target: "-15 pts", current: "-12 pts" }],
    activity: [
      { at: day(-5), text: "Readout submitted for client review." },
      { at: day(-9), text: "Rebuild accepted, payment released." },
    ],
  },
  {
    id: "prj_3",
    name: "Eval harness",
    client: "Helpdesk Labs",
    engagementType: "Talent hire",
    state: "in_progress",
    progress: 34,
    budget: 14800,
    paid: 4200,
    startedAt: dateOnly(-12),
    dueAt: dateOnly(60),
    health: "on_track",
    milestones: [
      { id: "ms_7", name: "Dataset", due: dateOnly(9), status: "in_progress", amount: 4200 },
      { id: "ms_8", name: "Harness", due: dateOnly(34), status: "pending", amount: 7200 },
      { id: "ms_9", name: "CI gate", due: dateOnly(60), status: "pending", amount: 3400 },
    ],
    deliverables: [
      { name: "200-case eval dataset", status: "in progress" },
      { name: "Scoring harness", status: "not started" },
      { name: "CI gate", status: "not started" },
    ],
    risks: [],
    outcomeTargets: [{ metric: "Regression escapes", target: "-60%", current: "baseline set" }],
    activity: [{ at: day(-1), text: "First 80 cases labelled and reviewed." }],
  },
  {
    id: "prj_4",
    name: "Warehouse clean-up",
    client: "Cadence Health",
    engagementType: "Solution",
    state: "kickoff",
    progress: 12,
    budget: 18000,
    paid: 0,
    startedAt: dateOnly(-3),
    dueAt: dateOnly(52),
    health: "blocked",
    milestones: [
      { id: "ms_10", name: "Access + audit", due: dateOnly(12), status: "blocked", amount: 4500 },
      { id: "ms_11", name: "Core models", due: dateOnly(32), status: "pending", amount: 9000 },
      { id: "ms_12", name: "Board dashboard", due: dateOnly(52), status: "pending", amount: 4500 },
    ],
    deliverables: [
      { name: "Source audit", status: "blocked" },
      { name: "dbt core models", status: "not started" },
      { name: "Board dashboard", status: "not started" },
    ],
    risks: ["Warehouse access approval outstanding for 6 days", "Metric definitions disputed between finance and product"],
    outcomeTargets: [{ metric: "Metric agreement", target: "100% of board metrics", current: "0%" }],
    activity: [{ at: day(-3), text: "Kickoff held. Access request submitted." }],
  },
];

/* ----------------------------------- CRM ----------------------------------- */

export const mockLeads: Lead[] = [
  { id: "lead_1", name: "Marta Rossi", company: "Fintra", source: "Platform match", stage: "qualified", value: 8400, nextStep: "Send scoping call invite", nextStepAt: dateOnly(1), notes: ["Wants a diagnosis before committing"] },
  { id: "lead_2", name: "Sam Okoye", company: "Loopcart", source: "Referral", stage: "proposal", value: 5200, nextStep: "Follow up on proposal", nextStepAt: dateOnly(0), notes: ["Budget approved, waiting on legal"] },
  { id: "lead_3", name: "Dana Levi", company: "Northwind Metrics", source: "Repeat client", stage: "negotiation", value: 14000, nextStep: "Agree retainer terms", nextStepAt: dateOnly(3), notes: ["Wants quarterly outcome reviews"] },
  { id: "lead_4", name: "Youssef Adel", company: "Souq Collective", source: "Inbound", stage: "new", value: 9000, nextStep: "Verify identity and escrow", nextStepAt: dateOnly(2), notes: ["Unverified client — do not start unfunded"] },
  { id: "lead_5", name: "Priya Nair", company: "Cadence Health", source: "Platform match", stage: "won", value: 18000, nextStep: "Unblock warehouse access", nextStepAt: dateOnly(1), notes: [] },
];

export const mockClients: ClientRecord[] = [
  { id: "cl_1", name: "Dana Levi", company: "Northwind Metrics", since: "2024", projects: 4, lifetimeValue: 38200, lastEngagement: "Activation rebuild", satisfaction: 4.9, risk: "low", paymentStatus: "current", notes: ["Prefers async updates", "Quarterly outcome review"] },
  { id: "cl_2", name: "Lina Haddad", company: "Aurelia Skin", since: "2025", projects: 2, lifetimeValue: 11400, lastEngagement: "Checkout sprint", satisfaction: 4.3, risk: "medium", paymentStatus: "pending", notes: ["Slow on acceptance", "Scope creep on last project"] },
  { id: "cl_3", name: "Ben Turner", company: "Helpdesk Labs", since: "2026", projects: 1, lifetimeValue: 14800, lastEngagement: "Eval harness", satisfaction: 5, risk: "low", paymentStatus: "current", notes: ["Strong technical counterpart"] },
  { id: "cl_4", name: "Priya Nair", company: "Cadence Health", since: "2026", projects: 1, lifetimeValue: 18000, lastEngagement: "Warehouse clean-up", satisfaction: 4, risk: "high", paymentStatus: "overdue", notes: ["Access approvals are slow", "Invoice 12 days overdue"] },
];

export const mockInvoices: Invoice[] = [
  { id: "inv_1", number: "OV-2026-041", client: "Northwind Metrics", project: "Activation rebuild", amount: 3750, currency: "USD", issuedAt: dateOnly(-14), dueAt: dateOnly(1), status: "sent" },
  { id: "inv_2", number: "OV-2026-039", client: "Aurelia Skin", project: "Checkout sprint", amount: 3400, currency: "USD", issuedAt: dateOnly(-20), dueAt: dateOnly(-6), status: "paid" },
  { id: "inv_3", number: "OV-2026-044", client: "Cadence Health", project: "Warehouse clean-up", amount: 4500, currency: "USD", issuedAt: dateOnly(-18), dueAt: dateOnly(-12), status: "overdue" },
  { id: "inv_4", number: "OV-2026-046", client: "Helpdesk Labs", project: "Eval harness", amount: 4200, currency: "USD", issuedAt: dateOnly(-2), dueAt: dateOnly(12), status: "sent" },
  { id: "inv_5", number: "OV-2026-047", client: "Northwind Metrics", project: "Retainer", amount: 2800, currency: "USD", issuedAt: dateOnly(0), dueAt: dateOnly(14), status: "draft" },
];

export const mockEarnings: Earnings = {
  totals: { revenue: 48600, pending: 12450, available: 6250, paid: 29900, fees: 2430 },
  currency: "USD",
  byMonth: [
    { month: "Apr", gross: 11200, fees: 560, net: 10640 },
    { month: "May", gross: 13800, fees: 690, net: 13110 },
    { month: "Jun", gross: 12400, fees: 620, net: 11780 },
    { month: "Jul", gross: 15600, fees: 780, net: 14820 },
    { month: "Aug", gross: 17400, fees: 870, net: 16530 },
    { month: "Sep", gross: 15600, fees: 780, net: 14820 },
  ],
  payouts: [
    { id: "po_1", at: dateOnly(-4), amount: 6400, method: "Bank transfer", status: "completed" },
    { id: "po_2", at: dateOnly(-18), amount: 5200, method: "Bank transfer", status: "completed" },
    { id: "po_3", at: dateOnly(1), amount: 6250, method: "Bank transfer", status: "scheduled" },
  ],
  invoices: mockInvoices,
  taxNote: "Tax handling is a placeholder in this phase — withholding, VAT and local filing rules will come from the finance service.",
};

/* -------------------------------- analytics -------------------------------- */

export const mockAnalytics: FreelancerAnalytics = {
  currency: "USD",
  revenue: [
    { month: "Apr", value: 11200 },
    { month: "May", value: 13800 },
    { month: "Jun", value: 12400 },
    { month: "Jul", value: 15600 },
    { month: "Aug", value: 17400 },
    { month: "Sep", value: 15600 },
  ],
  winRatePct: 62,
  conversionPct: 18,
  averageProject: 9450,
  retentionPct: 58,
  utilisationPct: 78,
  responseTimeHours: 3.2,
  rating: 4.89,
  outcomePerformance: [
    { metric: "Outcome targets met", value: "89%", benchmark: "Category 71%" },
    { metric: "On-time acceptance", value: "94%", benchmark: "Category 82%" },
    { metric: "Revision rounds", value: "1.2 avg", benchmark: "Category 2.1" },
    { metric: "Dispute rate", value: "0%", benchmark: "Category 3%" },
  ],
  funnel: [
    { stage: "Matched", count: 74 },
    { stage: "Viewed", count: 52 },
    { stage: "Proposed", count: 26 },
    { stage: "Shortlisted", count: 17 },
    { stage: "Won", count: 11 },
  ],
};

/* --------------------------- availability & capacity ------------------------ */

export const mockAvailability: AvailabilityPlan = {
  status: "limited",
  hoursPerWeek: 36,
  committedHours: 28,
  timezone: "Africa/Cairo (UTC+3)",
  weekly: [
    { day: "Monday", hours: 8 },
    { day: "Tuesday", hours: 8 },
    { day: "Wednesday", hours: 6 },
    { day: "Thursday", hours: 8 },
    { day: "Friday", hours: 6 },
    { day: "Saturday", hours: 0 },
    { day: "Sunday", hours: 0 },
  ],
  preferredEngagements: ["Managed outcome", "Retainer", "Solution"],
  vacations: [{ from: dateOnly(40), to: dateOnly(52), label: "Annual leave" }],
  blockedDates: [dateOnly(7), dateOnly(8), dateOnly(21)],
};

export const mockCapacity: CapacityPlan = {
  utilisationPct: 78,
  overbooked: false,
  workload: [
    { project: "Activation rebuild", hoursPerWeek: 12, until: dateOnly(18) },
    { project: "Eval harness", hoursPerWeek: 10, until: dateOnly(60) },
    { project: "Checkout sprint", hoursPerWeek: 3, until: dateOnly(2) },
    { project: "Warehouse clean-up", hoursPerWeek: 3, until: dateOnly(52) },
  ],
  forecast: [
    { week: "W37", committed: 28, capacity: 36 },
    { week: "W38", committed: 30, capacity: 36 },
    { week: "W39", committed: 33, capacity: 36 },
    { week: "W40", committed: 38, capacity: 36 },
    { week: "W41", committed: 26, capacity: 36 },
    { week: "W42", committed: 22, capacity: 36 },
  ],
  advice: [
    "Week 40 is overbooked by 2 hours — move the dataset review or reduce retainer hours.",
    "You have 8 open hours per week until week 39: enough for one short service, not a new retainer.",
    "Two milestones land in the same week — stagger them to protect your on-time score.",
  ],
};

/* -------------------------- portfolio & case studies ------------------------ */

export const mockPortfolio: PortfolioItem[] = [
  {
    id: "pf_1",
    title: "Activation rebuild for a B2B analytics platform",
    client: "Northwind Metrics",
    cover: "activation",
    summary: "Found the day-3 drop-off, rebuilt onboarding and proved the lift with a controlled experiment.",
    skills: ["Lifecycle analytics", "Onboarding design", "Experimentation"],
    outcomes: [
      { metric: "Trial-to-paid", value: "+24%" },
      { metric: "Day-3 activation", value: "41% → 56%" },
    ],
    verified: true,
    year: "2026",
  },
  {
    id: "pf_2",
    title: "Checkout consolidation across three storefronts",
    client: "Vector Retail",
    cover: "checkout",
    summary: "One checkout, one payment stack, one measurement model across three product lines.",
    skills: ["Conversion design", "Payments", "Design systems"],
    outcomes: [
      { metric: "Abandonment", value: "-18 pts" },
      { metric: "Revenue per session", value: "+12%" },
    ],
    verified: true,
    year: "2025",
  },
  {
    id: "pf_3",
    title: "Eval harness for a weekly-shipping AI support agent",
    client: "Helpdesk Labs",
    cover: "eval",
    summary: "Dataset from real failures, scoring harness and a CI gate the team runs themselves.",
    skills: ["LLM engineering", "Evaluation", "Python"],
    outcomes: [{ metric: "Regression escapes", value: "-62%" }],
    verified: false,
    year: "2026",
  },
];

export const mockCaseStudies: CaseStudy[] = [
  {
    id: "cs_1",
    title: "How Northwind lifted trial-to-paid by 24% in six weeks",
    client: "Northwind Metrics",
    problem: "Signups were healthy but only 9% of trials converted, and nobody could say where users stalled.",
    approach: ["Instrumented the full first-run journey", "Isolated the day-3 stall to a data-import step", "Rebuilt that step and ran a controlled experiment"],
    result: "Trial-to-paid rose from 9% to 11.2% (+24% relative), verified by the platform outcome check.",
    metrics: [
      { metric: "Trial-to-paid", value: "+24%" },
      { metric: "Time to first value", value: "-3.1 days" },
    ],
    proof: ["Verified outcome report", "Experiment readout", "Client acceptance record"],
    published: true,
  },
  {
    id: "cs_2",
    title: "Cutting AI regressions before they reached customers",
    client: "Helpdesk Labs",
    problem: "A weekly-shipping support agent regressed silently, and every fix risked breaking something else.",
    approach: ["Mined production failures into a labelled dataset", "Built a scoring harness for business-relevant criteria", "Gated releases in CI"],
    result: "Regression escapes down 62% within two release cycles.",
    metrics: [{ metric: "Regression escapes", value: "-62%" }],
    proof: ["CI dashboard export", "Client testimonial"],
    published: false,
  },
];

/* ---------------------------- skills & reputation --------------------------- */

export const mockSkillRecords: SkillRecord[] = [
  { id: "sk_1", name: "Lifecycle analytics", level: "expert", verified: true, demandIndex: 88, ratePremiumPct: 18, evidence: ["4 verified outcomes", "Assessment score 92"] },
  { id: "sk_2", name: "Experimentation", level: "strong", verified: true, demandIndex: 76, ratePremiumPct: 12, evidence: ["3 verified outcomes"] },
  { id: "sk_3", name: "LLM engineering", level: "working", verified: false, demandIndex: 94, ratePremiumPct: 26, evidence: ["1 project in delivery"] },
  { id: "sk_4", name: "Analytics engineering", level: "strong", verified: true, demandIndex: 71, ratePremiumPct: 9, evidence: ["2 warehouse projects"] },
  { id: "sk_5", name: "Pricing", level: "working", verified: false, demandIndex: 64, ratePremiumPct: 15, evidence: ["1 teardown delivered"] },
  { id: "sk_6", name: "Design systems", level: "learning", verified: false, demandIndex: 58, ratePremiumPct: 6, evidence: [] },
];

export const mockReputation: Reputation = {
  score: 4.89,
  level: "Top 4% in Growth & lifecycle",
  verification: "Identity + outcome verified",
  breakdown: [
    { label: "Quality", value: 4.9 },
    { label: "Reliability", value: 4.95 },
    { label: "Communication", value: 4.8 },
    { label: "On-time delivery", value: 4.94 },
    { label: "Outcome achievement", value: 4.85 },
    { label: "Client satisfaction", value: 4.88 },
  ],
  complexityAdjusted: 4.93,
  clientSatisfaction: 96,
  history: [
    { month: "Apr", score: 4.78 },
    { month: "May", score: 4.8 },
    { month: "Jun", score: 4.83 },
    { month: "Jul", score: 4.85 },
    { month: "Aug", score: 4.88 },
    { month: "Sep", score: 4.89 },
  ],
  signals: [
    { label: "Complexity-adjusted score above raw score", detail: "You take harder-than-average work and still deliver.", tone: "positive" },
    { label: "Communication is your lowest pillar", detail: "Two clients mentioned slower replies during delivery weeks.", tone: "watch" },
    { label: "Zero disputes in 18 engagements", detail: "Strongest reliability signal in your category.", tone: "positive" },
  ],
  reviews: [
    {
      id: "rev_1",
      client: "Meridian Health",
      project: "Activation lifecycle rebuild",
      rating: 5,
      at: "2026-08-28",
      outcome: "Day-7 activation 31% → 44%",
      body: "She reframed the problem before touching the funnel. The weekly instrumentation reviews meant we never argued about whose numbers were right.",
      reply: "Thank you — the metric definitions your team locked early made the whole thing faster.",
    },
    {
      id: "rev_2",
      client: "Northwind Metrics",
      project: "Pricing and packaging teardown",
      rating: 5,
      at: "2026-07-15",
      outcome: "Expansion revenue +18% in one quarter",
      body: "Clear scope, no surprises on cost, and she pushed back where our assumptions were weak. We rehired within a month.",
    },
    {
      id: "rev_3",
      client: "Kite Labs",
      project: "Onboarding experiment programme",
      rating: 4,
      at: "2026-06-02",
      outcome: "12 experiments shipped, 4 winners",
      body: "Excellent work and honest reporting on the experiments that failed. Replies slowed a little in the final delivery week.",
      reply: "Fair. I now block a daily response window during delivery weeks.",
    },
    {
      id: "rev_4",
      client: "Atlas Freight",
      project: "Retention diagnostic",
      rating: 5,
      at: "2026-04-19",
      outcome: "Churn driver identified and fixed",
      body: "Delivered a week early with a handover doc our own team still uses.",
    },
  ],
};

/* ------------------------------ growth & learning --------------------------- */

export const mockGrowth: GrowthPlan = {
  position: { rank: "Expert tier", percentile: 96, category: "Growth & lifecycle" },
  skillGaps: [
    { skill: "LLM evaluation", gap: "Working → Strong: needs one verified outcome", demand: 94 },
    { skill: "Pricing strategy", gap: "Working → Strong: needs an assessment + case study", demand: 64 },
    { skill: "Data governance", gap: "Not started, appears in 31% of your matched briefs", demand: 69 },
  ],
  marketDemand: [
    { area: "AI evaluation & safety", index: 94, trend: "up" },
    { area: "Lifecycle & activation", index: 88, trend: "up" },
    { area: "Analytics engineering", index: 71, trend: "flat" },
    { area: "Conversion design", index: 66, trend: "down" },
  ],
  recommendedSkills: ["LLM evaluation", "Data governance", "Outcome instrumentation"],
  recommendedServices: ["Managed activation outcome (12-week)", "AI release safety retainer", "Metric definition workshop"],
  recommendedIndustries: ["B2B SaaS", "Health tech", "AI tooling"],
  incomeOpportunities: [
    { title: "Convert Northwind into a quarterly retainer", potential: 33600, effort: "Low — existing relationship" },
    { title: "Package the eval harness as a fixed-price service", potential: 22200, effort: "Medium — needs one case study" },
    { title: "Raise analytics package pricing by 12%", potential: 7700, effort: "Low — pricing change only" },
  ],
};

export const mockLearning: LearningPlan = {
  roadmap: [
    { id: "lr_1", title: "Evaluation fundamentals for LLM products", status: "done", weeks: 2, outcome: "Can design a scoring rubric" },
    { id: "lr_2", title: "Production eval datasets from real traces", status: "active", weeks: 3, outcome: "Ship a 200-case dataset" },
    { id: "lr_3", title: "Data governance for regulated clients", status: "planned", weeks: 4, outcome: "Handle health-tech briefs" },
    { id: "lr_4", title: "Pricing outcomes, not hours", status: "planned", weeks: 2, outcome: "Publish an outcome-priced service" },
  ],
  assessments: [
    { skill: "Lifecycle analytics", score: 92, takenAt: dateOnly(-60) },
    { skill: "Experimentation", score: 88, takenAt: dateOnly(-45) },
    { skill: "LLM evaluation", score: 0, takenAt: null },
  ],
  resources: [
    { title: "Designing evals that predict production failures", type: "Course", provider: "USAM Academy", hours: 6 },
    { title: "Outcome pricing playbook", type: "Guide", provider: "USAM", hours: 2 },
    { title: "Warehouse modelling patterns", type: "Workshop", provider: "Partner", hours: 8 },
  ],
  progressPct: 42,
};

/* --------------------------------- retainers -------------------------------- */

export const mockRetainers: Retainer[] = [
  {
    id: "ret_1",
    client: "Northwind Metrics",
    monthlyValue: 2800,
    currency: "USD",
    hoursIncluded: 20,
    hoursUsed: 17,
    deliverables: ["Weekly experiment review", "Monthly activation readout", "Async advisory"],
    overageRate: 165,
    overageHours: 0,
    renewsAt: dateOnly(24),
    status: "active",
  },
  {
    id: "ret_2",
    client: "Vector Retail",
    monthlyValue: 1900,
    currency: "USD",
    hoursIncluded: 12,
    hoursUsed: 14,
    deliverables: ["Design system office hours", "Quarterly audit"],
    overageRate: 150,
    overageHours: 2,
    renewsAt: dateOnly(9),
    status: "active",
  },
  {
    id: "ret_3",
    client: "Loopcart",
    monthlyValue: 1500,
    currency: "USD",
    hoursIncluded: 10,
    hoursUsed: 0,
    deliverables: ["Conversion advisory"],
    overageRate: 140,
    overageHours: 0,
    renewsAt: dateOnly(3),
    status: "paused",
  },
];

/* -------------------------------- launchpad --------------------------------- */

export const mockLaunchpad: LaunchpadState = {
  applicationStatus: "not_started",
  stage: "first_proposal",
  isNew: true,
  mentor: null,
  learningModules: [],
  supervisedWork: [],
  steps: [
    { id: "portfolio", done: false, href: "/freelancer/portfolio" },
    { id: "headline", done: true, href: "/freelancer/settings" },
  ],
  profileScore: 60,
  progression: [
    { level: "first_proposal", requirement: "Send your first proposal", met: false },
    { level: "first_win", requirement: "Have a proposal accepted", met: false },
    { level: "first_delivery", requirement: "Deliver a project", met: false },
    { level: "first_review", requirement: "Receive a client review", met: false },
  ],
  portfolioEvidence: [],
  quickServiceTemplates: ["landing_page", "logo_basic", "translation_ar_en", "social_posts", "data_entry"],
};

/* --------------------------------- settings --------------------------------- */

export const mockFreelancerSettings: FreelancerSettings = {
  profile: { displayName: "Nour Hassan", headline: "Activation & lifecycle consultant for B2B SaaS", timezone: "Africa/Cairo (UTC+3)", languages: ["English", "Arabic"] },
  rates: { hourly: 145, minimumProject: 1800, currency: "USD" },
  notifications: { newMatches: true, proposalUpdates: true, payments: true, weeklyDigest: false },
  privacy: { publicProfile: true, showEarnings: false, searchable: true },
  payouts: { method: "Bank transfer", schedule: "Weekly, every Monday", account: "•••• 4421" },
};

/* --------------------------------- dynamics --------------------------------- */

export function pricingFor(input: {
  base?: number;
  complexity?: number;
  urgency?: number;
  demand?: number;
  title?: string;
}): PricingIntelligence {
  const seed = hash(input.title ?? "service");
  const base = input.base ?? 6800;
  const complexity = input.complexity ?? 3;
  const urgency = input.urgency ?? 2;
  const demand = input.demand ?? 78;
  const multiplier = 1 + (complexity - 3) * 0.09 + (urgency - 2) * 0.07 + (demand - 70) * 0.004;
  const recommended = Math.round((base * multiplier) / 50) * 50;
  return {
    suggestedRange: { min: Math.round((recommended * 0.82) / 50) * 50, max: Math.round((recommended * 1.24) / 50) * 50, currency: "USD" },
    recommended,
    marketPercentile: 68 + (seed % 12),
    historicalWinRatePct: 62,
    demandIndex: demand,
    complexityIndex: complexity * 20,
    urgencyIndex: urgency * 25,
    availabilityIndex: 100 - mockCapacity.utilisationPct,
    drivers: [
      { label: "Historical win rate at top of range", effect: "+6%" },
      { label: `Demand for ${input.title ?? "this category"}`, effect: demand > 75 ? "+9%" : "+2%" },
      { label: "Complexity of the scope", effect: complexity > 3 ? "+11%" : "0%" },
      { label: "Your remaining capacity", effect: mockCapacity.utilisationPct > 75 ? "+7%" : "-3%" },
      { label: "Urgency requested by the client", effect: urgency > 2 ? "+8%" : "0%" },
    ],
    reasoning:
      "Priced from your last 11 comparable engagements, current category demand and the capacity you have left this month. You can override any number — the recommendation is advice, not a rule.",
  };
}

export function generateProposal(input: { opportunityId?: string; tone?: string }): ProposalDoc {
  const opportunity =
    mockOpportunityFeed.find((o) => o.id === input.opportunityId) ?? mockOpportunityFeed[0]!;
  const mid = Math.round((opportunity.budget.min + opportunity.budget.max) / 2 / 100) * 100;
  return {
    id: `prop_draft_${opportunity.id}`,
    opportunityId: opportunity.id,
    opportunityTitle: opportunity.title,
    client: opportunity.client.name,
    status: "draft",
    value: mid,
    currency: "USD",
    sentAt: null,
    scope: [
      `Diagnose the root cause behind: ${opportunity.summary.split(".")[0]}.`,
      `Deliver the ${opportunity.engagementType.toLowerCase()} scope agreed at kickoff`,
      "Prove the result against one agreed success metric",
    ],
    approach: [
      "Week 1 — establish the baseline and agree the success metric",
      "Weeks 2-4 — deliver the core work in reviewable increments",
      "Final week — verify the outcome and hand over documentation",
    ],
    timeline: [
      { phase: "Baseline", duration: "Week 1", output: "Agreed metric and current state" },
      { phase: "Delivery", duration: opportunity.timeline, output: "Core deliverables" },
      { phase: "Verification", duration: "Final week", output: "Outcome evidence and handover" },
    ],
    price: [
      { line: "Discovery and baseline", amount: Math.round(mid * 0.2) },
      { line: "Core delivery", amount: Math.round(mid * 0.6) },
      { line: "Verification and handover", amount: Math.round(mid * 0.2) },
    ],
    evidence: opportunity.similarPastWork.map((w) => `${w.title} — ${w.outcome}`),
    caseStudies: mockCaseStudies.filter((c) => c.published).map((c) => c.title),
    terms: ["Milestone escrow funding", "Two revision rounds per deliverable", "14-day acceptance window"],
    aiNotes: [
      `Tone: ${input.tone ?? "direct and evidence-led"}`,
      `Client risk is ${opportunity.clientRisk} — ${opportunity.clientRisk === "low" ? "you can propose standard terms" : "ask for escrow funding before kickoff"}`,
      `Lead with: ${opportunity.whyMatched[0]}`,
    ],
  };
}

export function agentReply(prompt: string): AgentMessage {
  const text = prompt.toLowerCase();
  const pickActions = (kinds: AIRecommendation["kind"][]) =>
    RECOMMENDATIONS.filter((r) => kinds.includes(r.kind));

  let content =
    "Here is what I see across your pipeline, capacity and reputation right now. Nothing is actioned until you confirm it.";
  let actions = RECOMMENDATIONS.slice(0, 3);

  if (/price|pricing|rate|charge/.test(text)) {
    content =
      "Your analytics work wins at the top of its range 9 times out of 11, and category demand is up 18%. I would move the package from $6,800 to $7,600 and hold your hourly at $145 for retainers.";
    actions = pickActions(["pricing"]);
  } else if (/opportun|match|work|lead/.test(text)) {
    content =
      "Three matches are worth your time this week. Helpdesk Labs is the strongest: 94% match, escrow-funded client, and it fits your open 20 hours.";
    actions = pickActions(["opportunity"]);
  } else if (/proposal|bid|quote/.test(text)) {
    content =
      "I can draft a proposal from your winning Northwind structure: baseline, delivery, verification, with milestone escrow. You review every line before it sends.";
    actions = pickActions(["proposal", "follow_up"]);
  } else if (/capacity|busy|hours|book/.test(text)) {
    content =
      "You are 78% utilised and week 40 is already 2 hours over. Taking anything above 8h/week before week 41 puts an on-time milestone at risk.";
    actions = pickActions(["capacity"]);
  } else if (/risk|client|dispute|late/.test(text)) {
    content =
      "Two risks: Cadence Health is 12 days overdue on an invoice with access still blocked, and Souq Collective is unverified with no escrow. I would not start unfunded work there.";
    actions = pickActions(["client_risk", "project_risk"]);
  } else if (/skill|learn|grow|career/.test(text)) {
    content =
      "LLM evaluation is your highest-leverage gap: 94 demand index, 26% rate premium, and you are one verified outcome away from Strong.";
    actions = pickActions(["skill", "service"]);
  }

  return {
    id: `agent_${hash(prompt)}`,
    role: "assistant",
    content,
    at: new Date().toISOString(),
    actions,
  };
}

const pageOf = <T,>(results: T[]) => ({ count: results.length, next: null, previous: null, results });

/** Single entry point used by the mock adapter for /freelancer/:resource/:id. */
export function freelancerHandler(
  resource: string,
  id: string | undefined,
  body: Record<string, unknown>,
): unknown {
  switch (resource) {
    case "overview":
      return mockOverview;
    case "opportunities": {
      if (id === "action") {
        const target = String(body["id"] ?? "");
        const action = String(body["action"] ?? "save");
        const opportunity = mockOpportunityFeed.find((o) => o.id === target);
        if (!opportunity) {
          throw { status: 404, code: "not_found", message: "Opportunity not found", fieldErrors: null };
        }
        const status = action === "accept" ? "accepted" : action === "ignore" ? "ignored" : "saved";
        opportunity.status = status as Opportunity["status"];
        return { ...opportunity };
      }
      if (id) {
        const found = mockOpportunityFeed.find((o) => o.id === id);
        if (!found) throw { status: 404, code: "not_found", message: "Opportunity not found", fieldErrors: null };
        return found;
      }
      return pageOf(mockOpportunityFeed);
    }
    case "match-preferences":
      return {
        minBudget: 4000,
        hoursPerWeek: 20,
        engagementTypes: ["Managed outcome", "Retainer", "Solution"],
        industries: ["B2B SaaS", "AI tooling", "Health tech"],
        autoMatch: true,
      };
    case "services": {
      if (id === "save") {
        const draft = body as unknown as Partial<FreelancerService>;
        return {
          ...mockFreelancerServices[0]!,
          ...draft,
          id: draft.id ?? `svc_${Date.now()}`,
          status: (draft.status as FreelancerService["status"]) ?? "draft",
        };
      }
      if (id) {
        const found = mockFreelancerServices.find((s) => s.id === id || s.slug === id);
        if (!found) throw { status: 404, code: "not_found", message: "Service not found", fieldErrors: null };
        return found;
      }
      return pageOf(mockFreelancerServices);
    }
    case "pricing":
      return pricingFor(body as never);
    case "proposals": {
      if (id === "generate") return generateProposal(body as never);
      if (id) {
        const found = mockProposals.find((p) => p.id === id);
        if (!found) throw { status: 404, code: "not_found", message: "Proposal not found", fieldErrors: null };
        return found;
      }
      return pageOf(mockProposals);
    }
    case "projects": {
      if (id) {
        const found = mockFreelancerProjects.find((p) => p.id === id);
        if (!found) throw { status: 404, code: "not_found", message: "Project not found", fieldErrors: null };
        return found;
      }
      return pageOf(mockFreelancerProjects);
    }
    case "leads":
      if (id) return { id: id === "create" ? `lead_${Date.now()}` : id, notes: [], ...body };
      return pageOf(mockLeads);
    case "clients":
      if (id) return { id: id === "create" ? `client_${Date.now()}` : id, notes: [], ...body };
      return pageOf(mockClients);
    case "profile-strength":
      return { score: 0, items: [], nextActions: [] };
    case "entitlements":
      return {
        pro: { enabled: false, prices: [], active: false, entitlements: [] },
        proposals: { unlimited: true, limit: null, used: 0, remaining: null },
      };
    case "saved-searches":
      return pageOf([]);
    case "pricing-stats":
      return { available: false, sample: 0, minSample: 10, reason: "no_data" };
    case "invoices":
      return pageOf(mockInvoices);
    case "earnings":
      if (id === "summary") return { currencies: [], years: [], taxNote: "" };
      if (id === "export") return { filename: "earnings.csv", csv: "" };
      return mockEarnings;
    case "analytics":
      return mockAnalytics;
    case "availability": {
      if (id === "save") return { ...mockAvailability, ...(body as Partial<AvailabilityPlan>) };
      return mockAvailability;
    }
    case "capacity":
      return mockCapacity;
    case "portfolio":
      if (id === "import") {
        throw { status: 404, code: "not_found", message: "Import is off in demo mode", fieldErrors: null };
      }
      return pageOf(mockPortfolio);
    case "case-studies":
      return pageOf(mockCaseStudies);
    case "skills":
      return pageOf(mockSkillRecords);
    case "reputation":
      return mockReputation;
    case "growth":
      return mockGrowth;
    case "learning":
      return mockLearning;
    case "retainers":
      return pageOf(mockRetainers);
    case "launchpad":
      return mockLaunchpad;
    case "agent":
      return agentReply(String(body["prompt"] ?? ""));
    case "settings":
      return mockFreelancerSettings;
    default:
      throw {
        status: 404,
        code: "not_found",
        message: `Unknown freelancer resource ${resource}`,
        fieldErrors: null,
      };
  }
}
