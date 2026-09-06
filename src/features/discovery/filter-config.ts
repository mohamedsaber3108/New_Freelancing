/** Declarative filter definitions — presentation reads these, never business rules. */
import type { DiscoveryFilters, SearchMode } from "@/types/discovery";
import { discoveryFilterOptions } from "@/services/mocks/mock-discovery";

export type MultiFilterKey =
  | "skills"
  | "industries"
  | "experience"
  | "verification"
  | "availability"
  | "country"
  | "timezone"
  | "languages"
  | "engagementTypes"
  | "deliverySpeed"
  | "projectSize"
  | "workMode"
  | "aiPreference";

export type FilterGroup = {
  key: MultiFilterKey;
  label: string;
  options: { value: string; label: string }[];
  modes?: SearchMode[];
};

const opt = (values: readonly string[], labels?: Record<string, string>) =>
  values.map((value) => ({ value, label: labels?.[value] ?? value }));

export const filterGroups: FilterGroup[] = [
  { key: "skills", label: "Skills", options: opt(discoveryFilterOptions.skills) },
  { key: "industries", label: "Industry", options: opt(discoveryFilterOptions.industries) },
  {
    key: "experience",
    label: "Experience",
    options: opt(["junior", "mid", "senior", "principal"], {
      junior: "0–3 years",
      mid: "3–7 years",
      senior: "7–12 years",
      principal: "12+ years",
    }),
  },
  {
    key: "verification",
    label: "Verification",
    options: opt(["email", "identity", "business", "enterprise"], {
      email: "Basic",
      identity: "Identity verified",
      business: "Business verified",
      enterprise: "Enterprise verified",
    }),
  },
  {
    key: "availability",
    label: "Availability",
    options: opt(["available", "limited", "booked"], {
      available: "Available now",
      limited: "Limited capacity",
      booked: "Booked",
    }),
  },
  { key: "country", label: "Location", options: opt([...new Set(discoveryFilterOptions.countries)]) },
  { key: "timezone", label: "Timezone", options: opt(discoveryFilterOptions.timezones) },
  { key: "languages", label: "Language", options: opt(discoveryFilterOptions.languages) },
  {
    key: "engagementTypes",
    label: "Engagement type",
    options: opt(
      [
        "talent_hire",
        "service",
        "consultation",
        "solution",
        "team",
        "managed_outcome",
        "retainer",
      ],
      {
        talent_hire: "Talent hire",
        service: "Service",
        consultation: "Consultation",
        solution: "Solution",
        team: "Team",
        managed_outcome: "Managed outcome",
        retainer: "Retainer",
      },
    ),
  },
  {
    key: "deliverySpeed",
    label: "Delivery speed",
    options: opt(["express", "standard", "extended"], {
      express: "Under 10 days",
      standard: "10–30 days",
      extended: "30 days +",
    }),
  },
  {
    key: "projectSize",
    label: "Project size",
    options: opt(["small", "medium", "large", "enterprise"], {
      small: "Small",
      medium: "Medium",
      large: "Large",
      enterprise: "Enterprise",
    }),
  },
  {
    key: "workMode",
    label: "Remote / on-site",
    options: opt(["remote", "hybrid", "onsite"], {
      remote: "Remote",
      hybrid: "Hybrid",
      onsite: "On-site",
    }),
  },
  {
    key: "aiPreference",
    label: "AI / human preference",
    options: opt(["human", "ai_assisted", "ai_led"], {
      human: "Human-led",
      ai_assisted: "AI-assisted",
      ai_led: "AI-led with human review",
    }),
  },
];

export const sortOptions: { value: NonNullable<DiscoveryFilters["sort"]>; label: string }[] = [
  { value: "match", label: "Best AI match" },
  { value: "rating", label: "Highest rated" },
  { value: "price_asc", label: "Price: low to high" },
  { value: "price_desc", label: "Price: high to low" },
  { value: "fastest", label: "Fastest delivery" },
];

export const searchModes: { value: SearchMode; label: string; placeholder: string }[] = [
  { value: "talent", label: "Talent", placeholder: "What are you trying to accomplish?" },
  { value: "services", label: "Services", placeholder: "What are you trying to accomplish?" },
  { value: "solutions", label: "Solutions", placeholder: "What problem should disappear?" },
  { value: "teams", label: "Teams", placeholder: "What should the team deliver?" },
  { value: "experts", label: "Experts", placeholder: "What decision needs a second opinion?" },
];

export function countActiveFilters(filters: DiscoveryFilters) {
  let count = 0;
  for (const group of filterGroups) {
    const value = filters[group.key];
    if (Array.isArray(value)) count += value.length;
  }
  if (filters.minRating) count += 1;
  if (typeof filters.maxPrice === "number") count += 1;
  if (typeof filters.maxTeamSize === "number") count += 1;
  return count;
}
