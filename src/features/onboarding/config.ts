import type { Intent } from "@/types/auth";

export type QuestionType = "text" | "select" | "multi" | "textarea";

export type OnboardingQuestion = {
  id: string;
  label: string;
  hint?: string;
  type: QuestionType;
  options?: string[];
  optional?: boolean;
};

export type OnboardingStep = {
  id: string;
  title: string;
  body: string;
  questions: OnboardingQuestion[];
};

export const intentOptions: { id: Intent; title: string; body: string }[] = [
  { id: "hire", title: "I want to hire", body: "Get a problem solved by an expert, service or team." },
  { id: "freelance", title: "I want to freelance", body: "Offer talent, services and packaged outcomes." },
  { id: "business", title: "I represent a business", body: "Run recurring delivery with budgets and approvals." },
  { id: "enterprise", title: "I represent an enterprise", body: "Workforce, vendors, procurement and compliance." },
];

const languages = ["English", "Arabic", "French", "German", "Spanish"];
const timezones = ["GMT+2 Cairo", "GMT+3 Riyadh", "GMT+4 Dubai", "GMT+1 London", "GMT-5 New York"];
const industries = [
  "E-commerce",
  "Fintech",
  "Healthcare",
  "Education",
  "Logistics",
  "Real estate",
  "Media",
  "Public sector",
];

export const onboardingFlows: Record<Intent, OnboardingStep[]> = {
  hire: [
    {
      id: "goal",
      title: "What are you trying to achieve?",
      body: "Discovery uses this to route your first problem.",
      questions: [
        { id: "goal", label: "Your main goal right now", type: "textarea", hint: "Plain language is fine." },
        { id: "industry", label: "Industry", type: "select", options: industries },
        { id: "companySize", label: "Company size", type: "select", options: ["Just me", "2-10", "11-50", "51-200", "200+"] },
      ],
    },
    {
      id: "work",
      title: "The kind of work you expect",
      body: "This shapes matching, not a commitment.",
      questions: [
        {
          id: "projectTypes",
          label: "Typical project types",
          type: "multi",
          options: ["Website", "Mobile app", "Branding", "Marketing", "Automation", "Data", "AI"],
        },
        { id: "budget", label: "Budget range", type: "select", options: ["< $1k", "$1k - $5k", "$5k - $20k", "$20k - $100k", "$100k+"] },
        {
          id: "engagement",
          label: "Preferred engagement",
          type: "select",
          options: ["Talent hire", "Service", "Consultation", "Solution", "Team", "Managed outcome", "Retainer"],
        },
      ],
    },
    {
      id: "logistics",
      title: "How you like to work",
      body: "Used for scheduling and communication defaults.",
      questions: [
        { id: "languages", label: "Languages", type: "multi", options: languages },
        { id: "timezone", label: "Timezone", type: "select", options: timezones },
      ],
    },
  ],
  freelance: [
    {
      id: "identity",
      title: "Your professional identity",
      body: "How clients see you before they see your price.",
      questions: [
        { id: "identityType", label: "You work as", type: "select", options: ["Freelancer", "Specialist", "Expert", "Consultant"] },
        { id: "title", label: "Professional title", type: "text", hint: "e.g. Senior Shopify engineer" },
        { id: "experience", label: "Years of experience", type: "select", options: ["< 2", "2-5", "5-10", "10+"] },
      ],
    },
    {
      id: "expertise",
      title: "What you're good at",
      body: "Skills and industries drive the match score.",
      questions: [
        { id: "skills", label: "Core skills", type: "multi", options: ["React", "Shopify", "Django", "Data engineering", "Brand design", "SEO", "Paid media", "Automation"] },
        { id: "industries", label: "Industries", type: "multi", options: industries },
        { id: "location", label: "Location", type: "text" },
        { id: "languages", label: "Languages", type: "multi", options: languages },
      ],
    },
    {
      id: "commercials",
      title: "Availability and rates",
      body: "You can change these any time.",
      questions: [
        { id: "availability", label: "Availability", type: "select", options: ["Available now", "Limited", "Booked", "Not taking work"] },
        { id: "rate", label: "Hourly rate (USD)", type: "text" },
        { id: "engagementTypes", label: "Engagement types you accept", type: "multi", options: ["Talent hire", "Service", "Consultation", "Solution", "Team", "Managed outcome", "Retainer"] },
      ],
    },
    {
      id: "proof",
      title: "Portfolio, services and verification",
      body: "Optional now — but each one raises match quality.",
      questions: [
        { id: "portfolio", label: "Portfolio link", type: "text", optional: true },
        { id: "firstService", label: "First packaged service", type: "text", optional: true, hint: "e.g. Shopify store audit in 5 days" },
        { id: "verification", label: "Start verification", type: "select", options: ["Yes, start now", "Remind me later"], optional: true },
      ],
    },
  ],
  business: [
    {
      id: "company",
      title: "About the company",
      body: "Used for contracts, invoices and vendor records.",
      questions: [
        { id: "company", label: "Company name", type: "text" },
        { id: "industry", label: "Industry", type: "select", options: industries },
        { id: "size", label: "Company size", type: "select", options: ["2-10", "11-50", "51-200", "201-1000", "1000+"] },
      ],
    },
    {
      id: "structure",
      title: "Teams and your role",
      body: "Determines default permissions in your workspace.",
      questions: [
        { id: "departments", label: "Departments that will use this", type: "multi", options: ["Product", "Engineering", "Marketing", "Operations", "Finance", "HR"] },
        { id: "role", label: "Your role", type: "select", options: ["Founder", "Department head", "Manager", "Operations", "Procurement"] },
      ],
    },
    {
      id: "delivery",
      title: "Hiring and approvals",
      body: "Controls budget guardrails and who signs off.",
      questions: [
        { id: "hiringNeeds", label: "What you need most", type: "multi", options: ["Ongoing capacity", "Specialist expertise", "Full solutions", "Teams", "Managed outcomes"] },
        { id: "budget", label: "Annual budget range", type: "select", options: ["< $25k", "$25k - $100k", "$100k - $500k", "$500k+"] },
        { id: "approval", label: "Approval workflow", type: "select", options: ["Single approver", "Two-step approval", "Finance sign-off above a threshold", "No approvals yet"] },
      ],
    },
  ],
  enterprise: [
    {
      id: "organization",
      title: "Organization",
      body: "Sets up your governed workspace.",
      questions: [
        { id: "organization", label: "Organization name", type: "text" },
        { id: "industry", label: "Industry", type: "select", options: industries },
        { id: "size", label: "Employees", type: "select", options: ["1000-5000", "5000-20000", "20000+"] },
        { id: "countries", label: "Countries you operate in", type: "multi", options: ["Egypt", "Saudi Arabia", "UAE", "Jordan", "UK", "Germany", "USA"] },
      ],
    },
    {
      id: "workforce",
      title: "Workforce requirements",
      body: "How external capacity is planned and governed.",
      questions: [
        { id: "workforce", label: "Workforce model", type: "multi", options: ["Contingent talent", "Managed teams", "Vendor delivery", "Outcome contracts"] },
        { id: "procurement", label: "Procurement requirements", type: "multi", options: ["Vendor onboarding", "Master agreements", "PO matching", "Consolidated invoicing", "Spend reporting"] },
      ],
    },
    {
      id: "compliance",
      title: "Compliance and access",
      body: "Frontend is SSO-ready; connection happens at rollout.",
      questions: [
        { id: "compliance", label: "Compliance requirements", type: "multi", options: ["Data residency", "NDA enforcement", "Background screening", "Audit trail export", "Right to audit"] },
        { id: "sso", label: "Identity provider", type: "select", options: ["Microsoft Entra ID", "Okta", "Google Workspace", "Other SAML", "Not yet"] },
      ],
    },
  ],
};
