/**
 * Centralized design tokens.
 * CSS variables live in src/styles.css; this module exposes the same scale to TS
 * so features can reason about spacing/motion/z-index without magic numbers.
 */

export const colorTokens = {
  ink: "var(--ink)",
  deep: "var(--deep)",
  primary: "var(--primary)",
  sage: "var(--sage)",
  mist: "var(--mist)",
  grayNeutral: "var(--gray-neutral)",
  grayLight: "var(--gray-light)",
  offWhite: "var(--off-white)",
  background: "var(--background)",
  surface: "var(--surface)",
  success: "var(--success)",
  warning: "var(--warning)",
  error: "var(--error)",
  info: "var(--info)",
} as const;


export const typography = {
  display: "text-4xl sm:text-5xl lg:text-6xl font-semibold tracking-[-0.03em] leading-[1.05]",
  h1: "text-3xl sm:text-4xl font-semibold tracking-[-0.025em] leading-tight",
  h2: "text-2xl sm:text-3xl font-semibold tracking-[-0.02em] leading-tight",
  h3: "text-xl sm:text-2xl font-semibold tracking-[-0.015em]",
  h4: "text-lg font-semibold tracking-[-0.01em]",
  bodyLg: "text-base sm:text-lg leading-relaxed",
  body: "text-sm sm:text-base leading-relaxed",
  bodySm: "text-sm leading-relaxed",
  caption: "text-xs leading-normal text-muted-foreground",
  label: "text-xs font-medium uppercase tracking-[0.08em] text-muted-foreground",
  button: "text-sm font-medium",
  nav: "text-sm font-medium",
} as const;

export type TypographyToken = keyof typeof typography;

export const spacing = {
  none: 0,
  xs: 4,
  sm: 8,
  md: 12,
  lg: 16,
  xl: 24,
  "2xl": 32,
  "3xl": 48,
  "4xl": 64,
  "5xl": 96,
} as const;

export const radius = {
  sm: "rounded-xs",
  md: "rounded-sm",
  lg: "rounded-md",
  xl: "rounded-lg",
  "2xl": "rounded-xl",
  full: "rounded-full",
} as const;

/** Five intentional card levels. Use these instead of ad-hoc borders/shadows. */
export const cardLevels = {
  flat: "bg-transparent",
  bordered: "rounded-lg border border-border bg-card",
  elevated: "rounded-lg border border-border bg-card shadow-soft",
  interactive:
    "rounded-lg border border-border bg-card transition-colors hover:border-primary/40 hover:bg-accent/40",
  featured: "rounded-lg border border-primary/25 bg-accent/50",
} as const;


export const shadows = {
  xs: "shadow-xs2",
  soft: "shadow-soft",
  elevated: "shadow-elevated",
  glow: "shadow-glow",
} as const;

export const breakpoints = {
  sm: 640,
  md: 768,
  lg: 1024,
  xl: 1280,
  "2xl": 1536,
  "3xl": 1536,
} as const;

export const zIndex = {
  base: 0,
  raised: 10,
  sticky: 20,
  header: 30,
  drawer: 40,
  modal: 50,
  popover: 60,
  toast: 70,
  command: 80,
} as const;

export const containers = {
  sm: "max-w-3xl",
  md: "max-w-5xl",
  lg: "max-w-7xl",
  full: "max-w-[110rem]",
} as const;

export const iconSizes = { xs: 12, sm: 14, md: 16, lg: 20, xl: 24, "2xl": 32 } as const;

export const inputHeights = { sm: "h-8", md: "h-10", lg: "h-12" } as const;

export const buttonSizes = { sm: "sm", md: "default", lg: "lg", icon: "icon" } as const;

export const durations = { instant: 0.12, fast: 0.2, base: 0.32, slow: 0.5, ambient: 0.9 } as const;

export const easings = {
  standard: [0.22, 1, 0.36, 1],
  emphasis: [0.16, 1, 0.3, 1],
  exit: [0.4, 0, 1, 1],
} as const;
