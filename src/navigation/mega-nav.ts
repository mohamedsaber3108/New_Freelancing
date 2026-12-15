/**
 * Public mega navigation. High information density, low cognitive load:
 * grouped columns with one-line descriptions plus a featured panel.
 * Every destination is a real route — nothing here is decorative.
 */
import {
  Blocks,
  BookOpen,
  Boxes,
  Brain,
  Briefcase,
  Building2,
  Compass,
  FileSearch,
  Gauge,
  HelpCircle,
  LayoutGrid,
  LineChart,
  type LucideIcon,
  Newspaper,
  Palette,
  Rocket,
  Search,
  Settings2,
  ShieldCheck,
  Sparkles,
  Store,
  Target,
  Users,
  UserRound,
  Wrench,
} from "lucide-react";

import type { AppPath } from "./nav-config";
import { isLinkable } from "./visibility";

export interface MegaLink {
  label: string;
  description?: string;
  icon?: LucideIcon;
  to: AppPath;
  /** Search params for routes that accept them (currently /search). */
  search?: { q: string; mode: string };
}

export interface MegaColumn {
  heading: string;
  links: MegaLink[];
}

export interface MegaFeature {
  eyebrow: string;
  title: string;
  body: string;
  cta: string;
  to: AppPath;
}

export interface MegaSection {
  id: string;
  label: string;
  /** Direct link, no panel. */
  to?: AppPath;
  columns?: MegaColumn[];
  feature?: MegaFeature;
}

const need = (label: string, description: string, icon: LucideIcon, q: string): MegaLink => ({
  label,
  description,
  icon,
  to: "/search",
  search: { q, mode: "solutions" },
});

const allMegaNav: MegaSection[] = [
  {
    id: "explore",
    label: "Explore",
    columns: [
      {
        heading: "By need",
        links: [
          need("Build something", "New product, site or platform", Blocks, "I need to build"),
          need("Fix something", "Broken, slow or unreliable systems", Wrench, "I need to fix"),
          need("Grow something", "More customers, revenue or reach", LineChart, "I need to grow"),
          need("Automate something", "Cut manual work out of operations", Settings2, "I need to automate"),
          need("Design something", "Brand, product and interface work", Palette, "I need design work"),
          need("Launch something", "Go to market with a working plan", Rocket, "I need to launch"),
        ],
      },
      {
        heading: "By type",
        links: [
          { label: "Talent", description: "Individual specialists you hire directly", icon: UserRound, to: "/talent" },
          { label: "Services", description: "Packaged work with a fixed scope and price", icon: Store, to: "/services" },
          { label: "Solutions", description: "Multi-part outcomes with a delivery plan", icon: Target, to: "/solutions" },
          { label: "Teams", description: "Assembled squads ready to start", icon: Users, to: "/teams" },
          { label: "Experts", description: "Short advisory sessions with senior people", icon: Brain, to: "/experts" },
          { label: "Categories", description: "Browse the full catalogue", icon: Boxes, to: "/categories" },
        ],
      },
    ],
    feature: {
      eyebrow: "Start from the problem",
      title: "Describe the outcome, not the job title",
      body: "One sentence is enough. We route it to the delivery shape that actually fits.",
      cta: "Open discovery",
      to: "/explore",
    },
  },
  {
    id: "solutions",
    label: "Solutions",
    columns: [
      {
        heading: "By problem",
        links: [
          need("Build", "Ship something new end to end", Blocks, "build a new product"),
          need("Transform", "Modernise how the business runs", Sparkles, "transform our operations"),
          need("Scale", "Handle more demand without breaking", Gauge, "scale our platform"),
          need("Optimise", "Improve what already exists", LineChart, "optimise performance"),
          need("Research", "Understand before committing", FileSearch, "research and validate"),
          need("Develop", "Engineering delivery with accountability", Wrench, "development work"),
        ],
      },
      {
        heading: "By business stage",
        links: [
          { label: "Startup", description: "Move fast with a small trusted squad", icon: Rocket, to: "/solutions" },
          { label: "SME", description: "Delivery capacity without permanent headcount", icon: Briefcase, to: "/for-business" },
          { label: "Growing business", description: "Repeatable delivery and vendor control", icon: LineChart, to: "/for-business" },
          { label: "Enterprise", description: "Workforce, procurement and compliance", icon: Building2, to: "/enterprise" },
        ],
      },
    ],
    feature: {
      eyebrow: "Outcome work",
      title: "A solution is more than a service",
      body: "Scope, team, timeline, price and the outcome it is accountable for — visible before you commit.",
      cta: "Browse solutions",
      to: "/solutions",
    },
  },
  { id: "talent", label: "Talent", to: "/talent" },
  { id: "services", label: "Services", to: "/services" },
  { id: "teams", label: "Teams", to: "/teams" },
  {
    id: "dalel",
    label: "Dalel",
    columns: [
      {
        heading: "Ask Dalel",
        links: [
          { label: "Ask Dalel", description: "Describe a goal and get a route to it", icon: Compass, to: "/dalel" },
          { label: "Find talent", description: "The right person for the work", icon: UserRound, to: "/talent" },
          { label: "Find a service", description: "Packaged work that matches the goal", icon: Store, to: "/services" },
        ],
      },
      {
        heading: "Go deeper",
        links: [
          { label: "Build a solution", description: "Compose a multi-part delivery plan", icon: Target, to: "/solutions" },
          { label: "Understand USAM", description: "How the platform actually works", icon: BookOpen, to: "/how-it-works" },
          { label: "Get help", description: "Answers, guides and support", icon: HelpCircle, to: "/help" },
        ],
      },
    ],
    feature: {
      eyebrow: "Your AI guide",
      title: "Dalel turns a sentence into a plan",
      body: "Understanding, scope, options, price, timeline and the next step — with its reasoning shown.",
      cta: "Open Dalel",
      to: "/dalel",
    },
  },
  {
    id: "resources",
    label: "Resources",
    columns: [
      {
        heading: "Learn",
        links: [
          { label: "All features", description: "Every capability, by goal", icon: LayoutGrid, to: "/features" },
          { label: "How USAM works", description: "Problem to verified outcome", icon: Compass, to: "/how-it-works" },
          { label: "Case studies", description: "Real delivery, real numbers", icon: FileSearch, to: "/case-studies" },
          { label: "Blog", description: "Notes on work and AI", icon: Newspaper, to: "/blog" },
        ],
      },
      {
        heading: "Support",
        links: [
          { label: "Help centre", description: "Guides and answers", icon: HelpCircle, to: "/help" },
          { label: "Trust & safety", description: "Verification, escrow and disputes", icon: ShieldCheck, to: "/trust" },
          { label: "Search everything", description: "One search across the platform", icon: Search, to: "/search" },
        ],
      },
    ],
  },
  { id: "for-business", label: "For Business", to: "/for-business" },
];

/** Mock routes (docs/route-matrix.md) are not linked when the app uses the real API. */
export const megaNav: MegaSection[] = allMegaNav
  .filter((section) => !section.to || isLinkable(section.to))
  .map(({ columns, feature, ...rest }) => {
    const cols = columns
      ?.map((col) => ({ ...col, links: col.links.filter((l) => isLinkable(l.to)) }))
      .filter((col) => col.links.length > 0);
    return {
      ...rest,
      ...(cols ? { columns: cols } : {}),
      ...(feature && isLinkable(feature.to) ? { feature } : {}),
    };
  });
