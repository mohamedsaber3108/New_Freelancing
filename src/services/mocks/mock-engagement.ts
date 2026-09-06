/**
 * Deterministic mock brain for the problem-to-engagement journey.
 * Everything is derived from the intake text so demos feel responsive without
 * a backend. Replaceable 1:1 by Django REST responses.
 */
import type {
  CheckoutSummary,
  ContractSummary,
  DiscoveryTurn,
  DynamicQuote,
  ExtractedBrief,
  FundingResult,
  InterviewKit,
  MatchCandidate,
  ProposalDraft,
  QuoteLine,
  RoutePathId,
  RoutingOption,
  SolutionBlueprint,
} from "@/types/engagement";

import { allDiscoveryItems } from "./mock-discovery";

const hash = (value: string) =>
  Math.abs([...value].reduce((acc, char) => (acc * 31 + char.charCodeAt(0)) | 0, 7));

const pick = <T,>(list: T[], seed: number, count: number) =>
  list.filter((_, index) => (index + seed) % Math.max(2, Math.ceil(list.length / count)) === 0).slice(0, count);

const round = (value: number, step = 50) => Math.round(value / step) * step;

const SKILL_MAP: { match: RegExp; skills: string[]; industry: string }[] = [
  { match: /(churn|retention|activation|growth|funnel)/i, skills: ["Lifecycle analytics", "Growth strategy", "Product analytics", "Experimentation"], industry: "SaaS" },
  { match: /(shop|store|ecommerce|checkout|catalog)/i, skills: ["Shopify", "Conversion design", "Payments", "Merchandising"], industry: "E-commerce" },
  { match: /(ai|model|llm|automation|agent)/i, skills: ["LLM engineering", "Data pipelines", "Evaluation", "Python"], industry: "AI & Automation" },
  { match: /(app|mobile|ios|android)/i, skills: ["React Native", "Mobile UX", "App Store release", "QA"], industry: "Mobile" },
  { match: /(brand|design|website|landing)/i, skills: ["Brand systems", "Web design", "Copywriting", "Webflow"], industry: "Marketing" },
  { match: /(data|dashboard|report|warehouse)/i, skills: ["Analytics engineering", "dbt", "Warehouse modelling", "BI"], industry: "Data" },
];

const PRIORITY_MAP: { match: RegExp; priority: ExtractedBrief["priority"] }[] = [
  { match: /(urgent|asap|fast|quick|deadline|weeks?)/i, priority: "speed" },
  { match: /(cheap|budget|affordable|cost)/i, priority: "cost" },
  { match: /(risk|compliance|secure|audit)/i, priority: "risk" },
];

function budgetFromText(text: string, seed: number): [number, number] {
  const explicit = text.match(/\$?\s?(\d{3,6})/);
  if (explicit?.[1]) {
    const base = Number(explicit[1]);
    return [round(base * 0.85, 100), round(base * 1.35, 100)];
  }
  const base = 4000 + (seed % 9) * 1500;
  return [round(base, 500), round(base * 2.1, 500)];
}

export function extractBrief(text: string, attachments: number = 0): ExtractedBrief {
  const seed = hash(text || "brief");
  const domain = SKILL_MAP.find((entry) => entry.match.test(text)) ?? {
    skills: ["Discovery", "Delivery management", "Solution design", "QA"],
    industry: "Cross-industry",
  };
  const priority = PRIORITY_MAP.find((entry) => entry.match.test(text))?.priority ?? "quality";
  const [budgetMin, budgetMax] = budgetFromText(text, seed);
  const weeks = 4 + (seed % 9);
  const cleaned = text.trim().replace(/\s+/g, " ");
  const goal = cleaned
    ? cleaned.length > 120
      ? `${cleaned.slice(0, 117)}…`
      : cleaned
    : "Define and deliver a measurable business outcome";

  return {
    goal,
    scope: `A ${weeks}-week engagement covering diagnosis, build and validation, with a named owner accountable for the outcome.`,
    industry: domain.industry,
    skills: domain.skills,
    timeline: `${weeks} weeks, starting within ${1 + (seed % 3)} week(s)`,
    budgetMin,
    budgetMax,
    currency: "USD",
    constraints: [
      priority === "speed" ? "Hard deadline — delivery cannot slip" : "Quality bar over speed",
      "Work must fit existing tooling and data access",
      attachments > 0 ? `${attachments} attached reference(s) treated as source of truth` : "No existing documentation provided",
    ],
    dependencies: [
      "Access to analytics and production data",
      "One decision maker available weekly",
      "Design or brand assets where relevant",
    ],
    expectedOutcome:
      priority === "cost"
        ? "A working result delivered inside budget, with proof it performs."
        : "A verified improvement with evidence, handover docs and a monitoring plan.",
    priority,
    confidence: 62 + (seed % 30),
    clarifications: [
      "Who signs off on acceptance?",
      "Is there an existing system we must extend rather than replace?",
      "What does success look like 90 days after delivery?",
    ],
  };
}

export function discoveryReply(text: string, turnIndex: number): DiscoveryTurn {
  const seed = hash(text) + turnIndex;
  const openers = [
    "Got it. I'm reading this as an outcome problem rather than a task list.",
    "Understood. Let me tighten the scope before we route this.",
    "That helps. Here's what I'm hearing so far.",
  ];
  const follow = [
    "What does success need to look like, in numbers?",
    "Is there a deadline or event this has to land before?",
    "Do you already have a team or tooling in place we should work with?",
    "What's your comfortable range for this, so I route to the right path?",
  ];
  return {
    id: `turn_${Date.now()}_${turnIndex}`,
    role: "assistant",
    content: `${openers[seed % openers.length]} ${follow[seed % follow.length]}`,
    at: new Date().toISOString(),
    suggestions:
      turnIndex === 0
        ? ["It's a revenue problem", "It's a delivery-capacity problem", "I need an expert opinion first"]
        : ["That's right — continue", "Let me add more detail", "Skip ahead to options"],
  };
}

const ROUTE_LIBRARY: Record<RoutePathId, Omit<RoutingOption, "fit" | "recommended" | "estimatedCost" | "estimatedWeeks">> = {
  consultation: {
    id: "consultation",
    title: "Expert consultation",
    summary: "A paid diagnosis session that turns an ambiguous problem into a scoped plan.",
    why: ["The problem statement is still open-ended", "A wrong scope here is expensive later"],
    tradeoffs: ["Adds a few days before delivery starts"],
    bestWhen: "You are not yet sure what should be built.",
  },
  service: {
    id: "service",
    title: "Productised service",
    summary: "A fixed-scope, fixed-price package with a known delivery window.",
    why: ["The need maps to a repeatable deliverable", "Price and timeline are predictable"],
    tradeoffs: ["Less flexible if scope shifts mid-way"],
    bestWhen: "The deliverable is well understood.",
  },
  talent: {
    id: "talent",
    title: "Hire talent",
    summary: "Bring in a vetted specialist who works inside your process.",
    why: ["Work is ongoing rather than one-off", "You want direct control of priorities"],
    tradeoffs: ["You own coordination and quality control"],
    bestWhen: "You have capacity to manage the work.",
  },
  team: {
    id: "team",
    title: "Assemble a squad",
    summary: "A pre-formed multi-role team with a delivery lead.",
    why: ["Multiple disciplines are required", "Parallel workstreams shorten the timeline"],
    tradeoffs: ["Higher weekly burn than a single hire"],
    bestWhen: "Scope spans more than one skill.",
  },
  agency: {
    id: "agency",
    title: "Agency / vendor",
    summary: "An accountable company delivering end to end under one contract.",
    why: ["Procurement and compliance requirements", "Single point of accountability"],
    tradeoffs: ["Least flexible pricing"],
    bestWhen: "You need a vendor of record.",
  },
  managed_outcome: {
    id: "managed_outcome",
    title: "Managed outcome",
    summary: "We assemble and manage delivery, and the outcome is verified before acceptance.",
    why: ["You want the result, not the management overhead", "Acceptance is tied to verified outcomes"],
    tradeoffs: ["Management layer adds a premium"],
    bestWhen: "You have no internal owner for this.",
  },
  continuation: {
    id: "continuation",
    title: "Continue an existing project",
    summary: "Take over half-finished work with an audit-first handover.",
    why: ["Existing assets were referenced", "Rebuilding from scratch would waste spend"],
    tradeoffs: ["Requires an audit before commitments"],
    bestWhen: "Work already exists and stalled.",
  },
};

export function routeBrief(brief: ExtractedBrief): RoutingOption[] {
  const seed = hash(brief.goal);
  const weight: Record<RoutePathId, number> = {
    consultation: brief.confidence < 78 ? 92 : 64,
    service: brief.skills.length <= 4 && brief.budgetMax < 15000 ? 88 : 70,
    talent: brief.priority === "cost" ? 82 : 68,
    team: brief.budgetMax > 12000 ? 86 : 58,
    agency: brief.budgetMax > 30000 ? 74 : 47,
    managed_outcome: brief.priority === "risk" || brief.budgetMax > 20000 ? 84 : 61,
    continuation: /existing|legacy|continue|takeover|half/i.test(brief.goal) ? 90 : 39,
  };
  const options = (Object.keys(ROUTE_LIBRARY) as RoutePathId[]).map((id) => {
    const fit = Math.min(97, weight[id] + ((seed + id.length) % 6));
    const low = round(brief.budgetMin * (id === "consultation" ? 0.06 : id === "agency" ? 1.4 : 0.9), 50);
    const high = round(brief.budgetMax * (id === "consultation" ? 0.1 : id === "agency" ? 1.8 : 1.1), 50);
    return {
      ...ROUTE_LIBRARY[id],
      fit,
      recommended: false,
      estimatedCost: [low, high] as [number, number],
      estimatedWeeks: [
        id === "consultation" ? 1 : 2 + (seed % 2),
        id === "consultation" ? 1 : 5 + (seed % 6),
      ] as [number, number],
    };
  });
  options.sort((a, b) => b.fit - a.fit);
  return options.map((option, index) => ({ ...option, recommended: index === 0 }));
}

export function buildBlueprint(brief: ExtractedBrief, path: RoutePathId): SolutionBlueprint {
  const seed = hash(brief.goal + path);
  const weeks = path === "consultation" ? 1 : 4 + (seed % 8);
  const teamSize = path === "talent" ? 1 : path === "service" ? 2 : 3 + (seed % 3);
  const low = round(brief.budgetMin * 0.95, 100);
  const high = round(brief.budgetMax * 1.05, 100);
  const milestoneNames =
    path === "consultation"
      ? ["Diagnosis session", "Written plan"]
      : ["Discovery & baseline", "Build & iterate", "Validate & hand over"];

  return {
    id: `bp_${seed}`,
    title: `${ROUTE_LIBRARY[path].title} — ${brief.industry}`,
    summary: `${brief.expectedOutcome} Delivered over ${weeks} week(s) by a team of ${teamSize}.`,
    scope: [
      `Baseline the current state of: ${brief.goal.toLowerCase()}`,
      `Apply ${brief.skills.slice(0, 2).join(" and ")} to the highest-impact areas`,
      "Instrument the result so the outcome is measurable",
      "Hand over documentation and a monitoring plan",
    ],
    outOfScope: ["Ongoing operations after handover", "Third-party licence costs", "Content translation"],
    deliverables: [
      "Baseline report with agreed success metric",
      `Implemented ${brief.industry.toLowerCase()} improvements`,
      "Evidence pack (before/after, method, caveats)",
      "Handover session and documentation",
    ],
    roles: pick(
      [
        { role: "Delivery lead", allocation: "30%", seniority: "Principal" },
        { role: `${brief.skills[0] ?? "Specialist"} specialist`, allocation: "100%", seniority: "Senior" },
        { role: "Analyst", allocation: "50%", seniority: "Mid" },
        { role: "QA reviewer", allocation: "20%", seniority: "Senior" },
        { role: "Designer", allocation: "40%", seniority: "Senior" },
      ],
      seed,
      Math.max(1, teamSize),
    ),
    teamSize,
    milestones: milestoneNames.map((name, index) => ({
      id: `ms_${index}`,
      name,
      weeks: Math.max(1, Math.round(weeks / milestoneNames.length)),
      deliverables: [`${name} output`, index === milestoneNames.length - 1 ? "Outcome evidence" : "Progress review"],
      payoutPct: index === milestoneNames.length - 1 ? 100 - 30 * (milestoneNames.length - 1) : 30,
      acceptance: `Client reviews ${name.toLowerCase()} and accepts within 5 business days.`,
    })),
    weeks,
    budget: { low, high, currency: brief.currency },
    risks: [
      { risk: "Data or access delays", severity: "medium", mitigation: "Access checklist agreed in week one" },
      { risk: "Scope creep mid-delivery", severity: brief.priority === "speed" ? "high" : "medium", mitigation: "Change requests priced before work starts" },
      { risk: "Outcome not attributable", severity: "low", mitigation: "Baseline captured before any change ships" },
    ],
    dependencies: brief.dependencies,
    acceptanceCriteria: [
      "All milestone deliverables submitted and reviewed",
      "Agreed success metric measured against baseline",
      "No open blocker-severity issues",
      "Handover completed and documentation accessible",
    ],
  };
}

export function matchCandidates(brief: ExtractedBrief, path: RoutePathId): MatchCandidate[] {
  const kind = path === "consultation" ? "expert" : path === "service" ? "service" : path === "team" || path === "agency" ? "team" : path === "managed_outcome" ? "solution" : "talent";
  const pool = allDiscoveryItems.filter((item) => item.kind === kind);
  const source = pool.length ? pool : allDiscoveryItems;
  const seed = hash(brief.goal + path);

  return source.slice(0, 8).map((item, index) => {
    const score = Math.max(58, Math.min(98, item.matchScore - index * 3 + (seed % 7)));
    const price = item.price?.amount ?? round(brief.budgetMin * 0.8, 100);
    const budgetFit: MatchCandidate["budgetFit"] =
      price > brief.budgetMax ? "above" : price < brief.budgetMin * 0.7 ? "under" : "within";
    const riskLevel: MatchCandidate["risk"]["level"] = score > 88 ? "low" : score > 74 ? "medium" : "high";
    return {
      id: `mc_${item.id}`,
      discoveryId: item.id,
      name: item.providerName,
      kind: item.kind,
      headline: item.subtitle || item.title,
      initials: item.initials,
      score,
      why: [
        `Direct experience with ${brief.skills[index % brief.skills.length]}`,
        `Worked in ${brief.industry} on comparable scope`,
        budgetFit === "within" ? "Rate sits inside your stated range" : budgetFit === "under" ? "Comes in below your range" : "Above range — premium track record",
      ],
      evidence: [
        { label: "Verified outcomes", detail: `${6 + ((seed + index) % 14)} accepted outcomes on this platform` },
        { label: "Proof of work", detail: item.compare.evidence },
        { label: "Reviews", detail: `${item.rating.toFixed(1)} across ${item.reviewCount} engagements` },
      ],
      relevantProjects: [
        { title: `${brief.industry} ${brief.skills[0]?.toLowerCase() ?? "delivery"} programme`, outcome: "+18% on target metric", year: 2025 },
        { title: `Scoped ${path.replace("_", " ")} engagement`, outcome: "Delivered on time, accepted first pass", year: 2024 },
      ],
      outcomeHistory: {
        onTimePct: 84 + ((seed + index) % 15),
        acceptanceRate: 88 + ((seed + index * 2) % 11),
        rehireRate: 41 + ((seed + index * 3) % 45),
        delivered: 9 + ((seed + index) % 40),
      },
      availability: item.facets.availability,
      startWithinDays: 2 + ((seed + index) % 12),
      budgetFit,
      indicativePrice: price,
      currency: item.price?.currency ?? brief.currency,
      risk: {
        level: riskLevel,
        note:
          riskLevel === "low"
            ? "Strong evidence and current availability."
            : riskLevel === "medium"
              ? "Good fit, but capacity is partly committed."
              : "Adjacent experience — interview before committing.",
      },
      rating: item.rating,
      reviewCount: item.reviewCount,
    };
  });
}

export function interviewKit(candidate: MatchCandidate, brief: ExtractedBrief): InterviewKit {
  const seed = hash(candidate.id);
  return {
    candidateId: candidate.id,
    candidateName: candidate.name,
    questions: [
      { id: "q1", question: `Walk me through a time you improved ${brief.goal.toLowerCase()} — what did you actually change?`, intent: "Relevant experience", signal: "Specific, measurable actions rather than generalities" },
      { id: "q2", question: `How would you baseline success in the first ${1 + (seed % 2)} week(s)?`, intent: "Method", signal: "Mentions instrumentation before changes ship" },
      { id: "q3", question: "What would make you say this scope is wrong?", intent: "Judgement", signal: "Willing to challenge the brief" },
      { id: "q4", question: "Which parts would you not take on, and why?", intent: "Honesty", signal: "Clear exclusions" },
      { id: "q5", question: `How do you handle a slipped dependency like ${brief.dependencies[0]?.toLowerCase() ?? "delayed access"}?`, intent: "Risk handling", signal: "Escalation path with dates" },
    ],
    scorecard: [
      { id: "s1", criterion: "Relevant evidence", weight: 30 },
      { id: "s2", criterion: "Method and rigour", weight: 25 },
      { id: "s3", criterion: "Communication", weight: 20 },
      { id: "s4", criterion: "Risk handling", weight: 15 },
      { id: "s5", criterion: "Commercial fit", weight: 10 },
    ],
    suggestedEvidence: [
      "Ask for one before/after artefact from a comparable engagement",
      "Request the acceptance criteria they used last time",
      "Confirm named availability for your start date",
    ],
  };
}

export function draftProposal(candidate: MatchCandidate, brief: ExtractedBrief, blueprint: SolutionBlueprint): ProposalDraft {
  const valid = new Date(Date.now() + 1000 * 60 * 60 * 24 * 14);
  return {
    id: `prp_${candidate.id}`,
    candidateId: candidate.id,
    candidateName: candidate.name,
    scope: blueprint.scope,
    approach: [
      "Week 1 — baseline, access and success metric agreement",
      "Weeks 2+ — iterative delivery with weekly review checkpoints",
      "Final week — validation, evidence pack and handover",
    ],
    timeline: blueprint.milestones.map((m) => ({ phase: m.name, weeks: m.weeks })),
    price: round((blueprint.budget.low + blueprint.budget.high) / 2, 100),
    currency: brief.currency,
    assumptions: [
      "Access is granted within 3 business days of kickoff",
      "One decision maker reviews each milestone within 5 business days",
      "Existing tooling remains available for the engagement",
    ],
    exclusions: blueprint.outOfScope,
    risks: blueprint.risks.map((r) => `${r.risk} — ${r.mitigation}`),
    deliverables: blueprint.deliverables,
    validUntil: valid.toISOString(),
  };
}

export function buildQuote(input: {
  base: number;
  currency: string;
  addons: { id: string; label: string; detail: string; amount: number }[];
  complexity: number;
  rush: boolean;
  teamSize: number;
  weeks: number;
  taxable: boolean;
}): DynamicQuote {
  const lines: QuoteLine[] = [
    { id: "base", label: "Base engagement", detail: "Scoped deliverables from the solution blueprint", amount: input.base, kind: "base" },
  ];
  input.addons.forEach((addon) =>
    lines.push({ id: addon.id, label: addon.label, detail: addon.detail, amount: addon.amount, kind: "addon" }),
  );
  const complexityAmount = round(input.base * (input.complexity / 100), 10);
  if (complexityAmount) {
    lines.push({ id: "complexity", label: "Complexity adjustment", detail: `${input.complexity}% for integration and edge cases`, amount: complexityAmount, kind: "complexity" });
  }
  if (input.rush) {
    lines.push({ id: "rush", label: "Compressed timeline", detail: "Priority scheduling and parallel workstreams", amount: round(input.base * 0.18, 10), kind: "timeline" });
  }
  if (input.teamSize > 2) {
    lines.push({ id: "team", label: "Additional team members", detail: `${input.teamSize - 2} extra role(s) coordinated by a delivery lead`, amount: round((input.teamSize - 2) * input.weeks * 320, 10), kind: "team" });
  }
  const subtotal = lines.reduce((sum, line) => sum + line.amount, 0);
  const platformFee = round(subtotal * 0.07, 5);
  const taxes = input.taxable ? round((subtotal + platformFee) * 0.14, 5) : 0;
  lines.push({ id: "fee", label: "Platform fee", detail: "Escrow, protection and dispute handling (7%)", amount: platformFee, kind: "fee" });
  if (taxes) lines.push({ id: "tax", label: "VAT (14%)", detail: "Applied to your billing country", amount: taxes, kind: "tax" });

  return {
    id: `q_${hash(String(subtotal))}`,
    currency: input.currency,
    lines,
    subtotal,
    platformFee,
    taxes,
    total: subtotal + platformFee + taxes,
    weeks: input.rush ? Math.max(1, input.weeks - 1) : input.weeks,
    teamSize: input.teamSize,
    note: "This quote is generated from your scope. Nothing is charged until you fund the project.",
  };
}

export function contractFromQuote(input: {
  quote: DynamicQuote;
  providerName: string;
  engagement: string;
  blueprint: SolutionBlueprint;
}): ContractSummary {
  const { quote, blueprint } = input;
  return {
    id: `ct_${quote.id}`,
    reference: `CTR-${String(hash(quote.id) % 100000).padStart(5, "0")}`,
    providerName: input.providerName,
    engagement: input.engagement,
    scope: blueprint.scope,
    deliverables: blueprint.deliverables,
    timeline: `${quote.weeks} weeks from funded kickoff`,
    milestones: blueprint.milestones.map((m, index) => ({
      name: m.name,
      amount: round((quote.total * m.payoutPct) / 100, 5),
      due: `Week ${blueprint.milestones.slice(0, index + 1).reduce((sum, x) => sum + x.weeks, 0)}`,
      acceptance: m.acceptance,
    })),
    payment: "Funds are held in escrow and released per milestone after client acceptance.",
    ip: "All deliverables and IP transfer to the client on final payment.",
    confidentiality: "Mutual NDA applies for 3 years from the end of the engagement.",
    cancellation: "Either party may cancel with 7 days notice; unreleased milestone funds are refunded.",
    acceptance: "Each milestone auto-accepts after 5 business days without written feedback.",
    changePolicy: "Scope changes are quoted and approved in writing before work continues.",
    currency: quote.currency,
    total: quote.total,
  };
}

export function checkoutFromContract(contract: ContractSummary, quote: DynamicQuote): CheckoutSummary {
  return {
    id: `co_${contract.id}`,
    providerName: contract.providerName,
    engagement: contract.engagement,
    scopeSummary: contract.scope[0] ?? "Scoped engagement",
    milestones: contract.milestones.map((m) => ({ name: m.name, amount: m.amount, due: m.due })),
    currency: quote.currency,
    subtotal: quote.subtotal,
    platformFee: quote.platformFee,
    taxes: quote.taxes,
    total: quote.total,
    paymentProtection: [
      "Funds stay in escrow until you accept each milestone",
      "Outcome verification before final release",
      "Dispute resolution with a platform mediator",
    ],
    refundPolicy: "Full refund of unreleased funds if the engagement is cancelled before the next milestone starts.",
    fundingMethods: [
      { id: "card", label: "Card", detail: "Visa, Mastercard, Amex — instant" },
      { id: "bank", label: "Bank transfer", detail: "1–3 business days to clear" },
      { id: "invoice", label: "Invoice (business)", detail: "Net 15 with approved credit" },
    ],
  };
}

export function fundProject(payload: { checkoutId: string; method: string; providerName: string; engagement: string; amount: number; currency: string }): FundingResult {
  const seed = hash(payload.checkoutId + payload.method);
  const start = new Date(Date.now() + 1000 * 60 * 60 * 24 * 3);
  return {
    projectId: `PRJ-${String(seed % 1000000).padStart(6, "0")}`,
    reference: `FND-${String(seed % 99999).padStart(5, "0")}`,
    providerName: payload.providerName,
    engagement: payload.engagement,
    fundedAmount: payload.amount,
    currency: payload.currency,
    startDate: start.toISOString(),
    firstMilestone: "Discovery & baseline",
    nextStep: "Confirm kickoff time and grant access in the project workspace.",
  };
}

const pageOf = <T,>(results: T[]) => ({ count: results.length, next: null, previous: null, results });

/** Single entry point used by the mock adapter for /engagement/:action. */
export function engagementHandler(action: string, body: Record<string, never>): unknown {
  const payload = body as unknown as Record<string, unknown>;
  switch (action) {
    case "analyze": {
      const text = String(payload["text"] ?? "");
      const attachments = Number(payload["attachments"] ?? 0);
      return { brief: extractBrief(text, attachments), turn: discoveryReply(text, 0) };
    }
    case "reply":
      return discoveryReply(String(payload["text"] ?? ""), Number(payload["turnIndex"] ?? 0));
    case "route":
      return pageOf(routeBrief(payload["brief"] as ExtractedBrief));
    case "blueprint":
      return buildBlueprint(payload["brief"] as ExtractedBrief, payload["path"] as RoutePathId);
    case "matches":
      return pageOf(matchCandidates(payload["brief"] as ExtractedBrief, payload["path"] as RoutePathId));
    case "interview":
      return interviewKit(payload["candidate"] as MatchCandidate, payload["brief"] as ExtractedBrief);
    case "proposal":
      return draftProposal(
        payload["candidate"] as MatchCandidate,
        payload["brief"] as ExtractedBrief,
        payload["blueprint"] as SolutionBlueprint,
      );
    case "quote":
      return buildQuote(payload as unknown as Parameters<typeof buildQuote>[0]);
    case "contract":
      return contractFromQuote(payload as unknown as Parameters<typeof contractFromQuote>[0]);
    case "checkout":
      return checkoutFromContract(payload["contract"] as ContractSummary, payload["quote"] as DynamicQuote);
    case "fund":
      return fundProject(payload as unknown as Parameters<typeof fundProject>[0]);
    default:
      throw { status: 404, code: "not_found", message: `Unknown engagement action ${action}`, fieldErrors: null };
  }
}
