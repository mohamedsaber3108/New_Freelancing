import { Link } from "@tanstack/react-router";
import { motion } from "motion/react";
import { Check } from "lucide-react";

import { UsamLogo } from "@/components/brand/usam-logo";
import type { ReactNode } from "react";

import { LocaleToggle, ThemeToggle } from "@/components/navigation/controls";
import { useI18n } from "@/i18n/provider";
import { cn } from "@/lib/utils";
import { IS_MOCK_TRANSPORT } from "@/services/api-client";

const assurances = [
  "Protected funding released only against accepted work",
  "Verified identities, skills and companies",
  "Every outcome ends with a proof-of-work record",
];

/**
 * Split-screen shell shared by every auth surface so sign-in feels like the
 * product, not a bolted-on template.
 */
export function AuthShell({
  title,
  subtitle,
  children,
  footer,
  width = "md",
}: {
  title: string;
  subtitle?: string;
  children: ReactNode;
  footer?: ReactNode;
  width?: "md" | "lg";
}) {
  const { tr } = useI18n();
  return (
    <div className="grid min-h-screen bg-background lg:grid-cols-[1fr_1.05fr]">
      <aside className="relative hidden overflow-hidden border-e border-border bg-muted/40 lg:flex lg:flex-col lg:justify-between lg:p-12">
        <div
          aria-hidden
          className="pointer-events-none absolute inset-0 bg-blueprint"
        />
        <Link to="/" aria-label="USAM" className="focus-ring relative inline-flex items-center">
          <UsamLogo className="h-8" />
        </Link>
        <div className="relative max-w-md">
          <h2 className="text-balance text-3xl font-semibold tracking-[-0.03em]">
            {tr("Problems in. Verified outcomes out.")}
          </h2>
          <p className="mt-4 text-muted-foreground">
            {tr(
              "One account covers hiring talent, buying services, assembling teams and running managed outcomes — with the same protection behind each of them.",
            )}
          </p>
          <ul className="mt-8 space-y-3">
            {assurances.map((item) => (
              <li key={item} className="flex items-start gap-3 text-sm">
                <span className="mt-0.5 grid size-5 shrink-0 place-items-center rounded-full bg-primary/10 text-primary">
                  <Check className="size-3" aria-hidden />
                </span>
                {tr(item)}
              </li>
            ))}
          </ul>
        </div>
        {/* Only claim "demo" when the mock adapter is actually serving data (audit FRL-002). */}
        {IS_MOCK_TRANSPORT ? (
          <p className="relative text-xs text-muted-foreground">
            {tr("Demo environment — all data is mocked.")}
          </p>
        ) : null}
      </aside>

      <main className="flex flex-col">
        <div className="flex items-center justify-between p-4 sm:p-6">
          <Link to="/" aria-label="USAM" className="focus-ring inline-flex items-center lg:hidden">
            <UsamLogo className="h-7" />
          </Link>
          <div className="ms-auto flex items-center gap-1">
            <LocaleToggle />
            <ThemeToggle />
          </div>
        </div>

        <div className="flex flex-1 items-center justify-center px-4 pb-16 sm:px-8">
          <motion.div
            initial={{ opacity: 0, y: 12 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.4, ease: [0.22, 1, 0.36, 1] }}
            className={cn("w-full", width === "lg" ? "max-w-2xl" : "max-w-md")}
          >
            <h1 className="text-3xl font-semibold tracking-[-0.03em]">{tr(title)}</h1>
            {subtitle ? <p className="mt-3 text-muted-foreground">{tr(subtitle)}</p> : null}
            <div className="mt-8">{children}</div>
            {footer ? <div className="mt-8 text-sm text-muted-foreground">{footer}</div> : null}
          </motion.div>
        </div>
      </main>
    </div>
  );
}
