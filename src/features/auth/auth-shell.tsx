import { Link } from "@tanstack/react-router";
import { motion } from "motion/react";
import { Check, Sparkles } from "lucide-react";
import type { ReactNode } from "react";

import { LocaleToggle, ThemeToggle } from "@/components/navigation/controls";
import { cn } from "@/lib/utils";

const assurances = [
  "Escrowed funding released only against accepted work",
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
  return (
    <div className="grid min-h-screen bg-background lg:grid-cols-[1fr_1.05fr]">
      <aside className="relative hidden overflow-hidden border-e border-border/70 bg-muted/40 lg:flex lg:flex-col lg:justify-between lg:p-12">
        <div
          aria-hidden
          className="pointer-events-none absolute -top-40 -start-24 size-[34rem] rounded-full bg-gradient-brand opacity-20 blur-3xl"
        />
        <Link to="/" className="focus-ring relative inline-flex items-center gap-2 font-semibold">
          <span className="grid size-8 place-items-center rounded-lg bg-gradient-brand text-primary-foreground">
            <Sparkles className="size-4" aria-hidden />
          </span>
          Ovria
        </Link>
        <div className="relative max-w-md">
          <h2 className="text-balance text-3xl font-semibold tracking-[-0.03em]">
            Problems in. Verified outcomes out.
          </h2>
          <p className="mt-4 text-muted-foreground">
            One account covers hiring talent, buying services, assembling teams and running managed
            outcomes — with the same protection behind each of them.
          </p>
          <ul className="mt-8 space-y-3">
            {assurances.map((item) => (
              <li key={item} className="flex items-start gap-3 text-sm">
                <span className="mt-0.5 grid size-5 shrink-0 place-items-center rounded-full bg-primary/10 text-primary">
                  <Check className="size-3" aria-hidden />
                </span>
                {item}
              </li>
            ))}
          </ul>
        </div>
        <p className="relative text-xs text-muted-foreground">
          Demo environment — all data is mocked.
        </p>
      </aside>

      <main className="flex flex-col">
        <div className="flex items-center justify-between p-4 sm:p-6">
          <Link to="/" className="focus-ring inline-flex items-center gap-2 font-semibold lg:hidden">
            <span className="grid size-8 place-items-center rounded-lg bg-gradient-brand text-primary-foreground">
              <Sparkles className="size-4" aria-hidden />
            </span>
            Ovria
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
            <h1 className="text-3xl font-semibold tracking-[-0.03em]">{title}</h1>
            {subtitle ? <p className="mt-3 text-muted-foreground">{subtitle}</p> : null}
            <div className="mt-8">{children}</div>
            {footer ? <div className="mt-8 text-sm text-muted-foreground">{footer}</div> : null}
          </motion.div>
        </div>
      </main>
    </div>
  );
}
