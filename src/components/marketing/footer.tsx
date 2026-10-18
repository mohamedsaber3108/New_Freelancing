import { Link } from "@tanstack/react-router";
import { Github, Linkedin, Twitter } from "lucide-react";

import { BrandMark } from "@/components/marketing/navbar";
import { CookieSettingsTrigger } from "@/components/consent/cookie-consent";
import { LocaleToggle } from "@/components/navigation/controls";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { useI18n } from "@/i18n/provider";
import type { PublicPath } from "@/navigation/nav-config";

const columns: { heading: string; links: { label: string; to: PublicPath }[] }[] = [
  {
    heading: "Marketplace",
    links: [
      { label: "Talent", to: "/talent" },
      { label: "Services", to: "/services" },
      { label: "Solutions", to: "/solutions" },
      { label: "Teams", to: "/teams" },
      { label: "Experts", to: "/experts" },
      { label: "Categories", to: "/categories" },
    ],
  },
  {
    heading: "Who it's for",
    links: [
      { label: "For clients", to: "/how-it-works" },
      { label: "For freelancers", to: "/for-freelancers" },
      { label: "For business", to: "/for-business" },
      { label: "Enterprise", to: "/enterprise" },
      { label: "Pricing", to: "/pricing" },
    ],
  },
  {
    heading: "Resources",
    links: [
      { label: "All features", to: "/features" },
      { label: "Blog", to: "/blog" },
      { label: "Case studies", to: "/case-studies" },
      { label: "Help centre", to: "/help" },
      { label: "Trust", to: "/trust" },
      { label: "Status", to: "/status" },
    ],
  },
  {
    heading: "Company",
    links: [
      { label: "About", to: "/about" },
      { label: "Contact", to: "/contact" },
      { label: "Consultation", to: "/consultation" },
    ],
  },
  {
    heading: "Legal & Privacy",
    links: [
      { label: "Legal Center", to: "/legal" },
      { label: "Terms of Service", to: "/legal/terms" },
      { label: "Privacy Notice", to: "/legal/privacy" },
      { label: "Cookie Policy", to: "/legal/cookies" },
      { label: "AI & Data Use", to: "/legal/ai-data-use" },
      { label: "Payment & Refund Terms", to: "/legal/payments-refunds" },
      { label: "Security", to: "/legal/security" },
      { label: "Data Rights", to: "/legal/data-rights" },
    ],
  },
];

export function MarketingFooter() {
  const { tr } = useI18n();
  return (
    <footer className="border-t border-border bg-surface-2">
      <div className="mx-auto w-full max-w-7xl px-4 py-14 sm:px-6">
        <div className="grid gap-10 lg:grid-cols-[1.2fr_repeat(5,minmax(0,1fr))]">
          <div>
            <BrandMark />
            <p className="mt-3 max-w-xs text-sm text-muted-foreground">
              {tr(
                "Problem-first work. Describe the outcome you need — we route it to the right way to solve it, and prove it was delivered.",
              )}
            </p>
            <div className="mt-4 flex items-center gap-2">
              {[
                { Icon: Twitter, label: "Twitter" },
                { Icon: Linkedin, label: "LinkedIn" },
                { Icon: Github, label: "GitHub" },
              ].map(({ Icon, label }) => (
                <a
                  key={label}
                  href="#"
                  aria-label={label}
                  className="focus-ring grid size-9 place-items-center rounded-lg border border-border text-muted-foreground transition-colors hover:text-foreground"
                >
                  <Icon className="size-4" aria-hidden />
                </a>
              ))}
            </div>
          </div>

          {columns.map((column) => (
            <nav key={column.heading} aria-label={tr(column.heading)}>
              <p className="mb-3 text-xs font-medium uppercase tracking-[0.14em] text-muted-foreground">
                {tr(column.heading)}
              </p>
              <ul className="space-y-2">
                {column.links.map((link) => (
                  <li key={link.label}>
                    <Link
                      to={link.to}
                      className="focus-ring rounded text-sm text-muted-foreground transition-colors hover:text-foreground"
                    >
                      {tr(link.label)}
                    </Link>
                  </li>
                ))}
                {column.heading === "Legal & Privacy" ? (
                  <li>
                    <CookieSettingsTrigger className="focus-ring rounded text-start text-sm text-muted-foreground transition-colors hover:text-foreground" />
                  </li>
                ) : null}
              </ul>
            </nav>
          ))}
        </div>

        <div className="mt-12 flex flex-col gap-4 border-t border-border pt-6 sm:flex-row sm:items-center sm:justify-between">
          <p className="text-xs text-muted-foreground">
            © {new Date().getFullYear()} USAM. {tr("All rights reserved.")}
          </p>
          <div className="flex items-center gap-2">
            <LocaleToggle />
            <Select defaultValue="EGP">
              <SelectTrigger className="h-9 w-[6.5rem]" aria-label={tr("Currency")}>
                <SelectValue />
              </SelectTrigger>
              <SelectContent>
                {["EGP", "SAR", "AED", "USD"].map((c) => (
                  <SelectItem key={c} value={c}>
                    {c}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
          </div>
        </div>
      </div>
    </footer>
  );
}
