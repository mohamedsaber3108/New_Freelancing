/**
 * Values offered in the discovery filters. Kept apart from the mock dataset
 * (services/mocks/mock-discovery.ts builds its records from the same lists), so a real-API build
 * does not ship the mock data with the filter panel.
 */
export const skillPool = [
  "React",
  "Next.js",
  "Django",
  "Node.js",
  "Data engineering",
  "dbt",
  "Experimentation",
  "Lifecycle marketing",
  "Brand identity",
  "Design systems",
  "UX research",
  "SEO",
  "Paid media",
  "Shopify",
  "Automation",
  "LLM engineering",
  "Security",
  "Cloud infrastructure",
  "Financial modelling",
  "Copywriting",
];

export const industryPool = [
  "E-commerce",
  "Fintech",
  "Healthcare",
  "Education",
  "Logistics",
  "Real estate",
  "Media",
  "Public sector",
  "SaaS",
];

export const languagePool = ["English", "Arabic", "French", "German", "Spanish"];

export const places = [
  { location: "Cairo, EG", country: "Egypt", timezone: "GMT+3" },
  { location: "Riyadh, SA", country: "Saudi Arabia", timezone: "GMT+3" },
  { location: "Dubai, AE", country: "United Arab Emirates", timezone: "GMT+4" },
  { location: "Amman, JO", country: "Jordan", timezone: "GMT+3" },
  { location: "Berlin, DE", country: "Germany", timezone: "GMT+1" },
  { location: "London, UK", country: "United Kingdom", timezone: "GMT+0" },
  { location: "Lisbon, PT", country: "Portugal", timezone: "GMT+0" },
  { location: "Austin, US", country: "United States", timezone: "GMT-6" },
];

export const discoveryFilterOptions = {
  skills: skillPool,
  industries: industryPool,
  languages: languagePool,
  countries: places.map((p) => p.country),
  timezones: Array.from(new Set(places.map((p) => p.timezone))),
};
