/**
 * Floating Dalel launcher. Present on every surface, aware of the page it sits
 * on. It never invents data: it seeds the existing engagement store and hands
 * off to discovery or the full Dalel guide.
 */
import { Link, useLocation, useNavigate } from "@tanstack/react-router";
import { ArrowRight, CornerDownLeft, X } from "lucide-react";
import { useState } from "react";

import { DalelMark } from "@/components/brand/dalel-mark";
import { Button } from "@/components/ui/button";
import { Textarea } from "@/components/ui/textarea";
import { useSession } from "@/hooks/use-session";
import { cn } from "@/lib/utils";
import { useEngagementStore } from "@/stores/engagement-store";
import { useTr } from "@/i18n/provider";

type Context = { title: string; body: string; prompts: string[]; personal?: boolean };

function contextFor(pathname: string): Context {
  const p = pathname;
  if (p.startsWith("/talent/") || p.startsWith("/experts/"))
    return {
      title: "Is this person a fit?",
      body: "Dalel weighs their proof of work against what you're trying to achieve.",
      prompts: [
        "Is this profile a good fit for my problem?",
        "What should I ask in the first call?",
        "Show me two comparable providers.",
      ],
    };
  if (p.startsWith("/services/") || p.startsWith("/solutions/"))
    return {
      title: "What do you actually get?",
      body: "Dalel reads the scope and tells you what is included, and what is not.",
      prompts: [
        "What exactly is delivered here?",
        "What is not included in this scope?",
        "Is this the right package for my case?",
      ],
    };
  if (p.startsWith("/checkout"))
    return {
      title: "Why this price?",
      body: "Dalel explains every line before you fund anything.",
      prompts: [
        "Explain this price line by line.",
        "What happens to my money after funding?",
        "Can this scope be reduced safely?",
      ],
      personal: true,
    };
  if (p.includes("/projects/"))
    return {
      title: "What happens next?",
      body: "Dalel reads the milestones and tells you the next real action.",
      prompts: [
        "What is the next action on this project?",
        "Are we at risk of slipping?",
        "Draft an update for the client.",
      ],
      personal: true,
    };
  if (p.startsWith("/freelancer"))
    return {
      title: "Which work should you chase?",
      body: "Dalel ranks the open opportunities against your profile and capacity.",
      prompts: [
        "Which opportunity should I chase first?",
        "How do I improve my match score?",
        "Help me price this service.",
      ],
      personal: true,
    };
  if (p.startsWith("/business") || p.startsWith("/enterprise"))
    return {
      title: "Route this need",
      body: "Talent, service, team or vendor — Dalel picks the cheapest reliable path.",
      prompts: [
        "Should this be a hire, a service or a team?",
        "Where is our spend concentrated?",
        "Draft a request for this need.",
      ],
      personal: true,
    };
  return {
    title: "Ask Dalel",
    body: "What are you trying to achieve? Dalel finds the right way to get it done.",
    prompts: [
      "I need a mobile app for my startup.",
      "I want to build a marketing team.",
      "I need to automate our customer support.",
    ],
  };
}

export function DalelLauncher() {
  const tr = useTr();
  const pathname = useLocation({ select: (l) => l.pathname });
  const [open, setOpen] = useState(false);
  const [value, setValue] = useState("");
  const navigate = useNavigate();
  const setSeed = useEngagementStore((s) => s.setSeed);
  const { isAuthenticated } = useSession();

  if (pathname.startsWith("/dalel") || pathname.startsWith("/login") || pathname.startsWith("/register")) {
    return null;
  }

  const ctx = contextFor(pathname);
  const locked = Boolean(ctx.personal) && !isAuthenticated;

  const go = (text: string, full = false) => {
    const clean = text.trim();
    if (clean) setSeed(clean);
    setOpen(false);
    setValue("");
    void navigate({ to: full || !clean ? "/dalel" : "/discover" });
  };

  return (
    <div className="pointer-events-none fixed bottom-20 z-40 flex flex-col items-end gap-3 end-4 sm:bottom-6 sm:end-6">
      {open ? (
        <div
          role="dialog"
          aria-label={tr("Ask Dalel")}
          className="pointer-events-auto w-[min(22rem,calc(100vw-2rem))] rounded-xl border border-border bg-background p-4 shadow-xl"
        >
          <div className="flex items-start gap-2">
            <DalelMark className="mt-0.5 size-4 text-primary" tone="brand" />
            <div className="min-w-0 flex-1">
              <p className="text-sm font-semibold">{tr(ctx.title)}</p>
              <p className="mt-1 text-xs text-muted-foreground">{tr(ctx.body)}</p>
            </div>
            <Button
              variant="ghost"
              size="icon"
              className="-me-2 -mt-2 size-8"
              aria-label={tr("Close Dalel")}
              onClick={() => setOpen(false)}
            >
              <X className="size-4" aria-hidden />
            </Button>
          </div>

          {locked ? (
            <div className="mt-3 space-y-2 rounded-lg border border-dashed border-border p-3">
              <p className="text-xs text-muted-foreground">
                {tr("Sign in and Dalel can answer this about your own work. General questions about USAM are always open.")}
              </p>
              <div className="grid gap-2">
                <Button asChild size="sm">
                  <Link to="/login">{tr("Sign in")}</Link>
                </Button>
                <Button variant="outline" size="sm" onClick={() => go("", true)}>
                  {tr("Ask a general question")}
                </Button>
              </div>
            </div>
          ) : (
            <>
              <form
                className="mt-3"
                onSubmit={(e) => {
                  e.preventDefault();
                  go(value);
                }}
              >
                <label htmlFor="dalel-launcher" className="sr-only">
                  {tr("What are you trying to achieve?")}
                </label>
                <Textarea
                  id="dalel-launcher"
                  rows={3}
                  value={value}
                  onChange={(e) => setValue(e.target.value)}
                  placeholder={tr("Describe it in your own words")}
                  className="resize-none text-sm"
                />
                <Button type="submit" size="sm" className="mt-2 w-full" disabled={!value.trim()}>
                  {tr("Ask Dalel")}
                  <CornerDownLeft className="size-4 rtl:-scale-x-100" aria-hidden />
                </Button>
              </form>
              <ul className="mt-3 space-y-1">
                {ctx.prompts.map((prompt) => (
                  <li key={prompt}>
                    <button
                      type="button"
                      onClick={() => go(tr(prompt))}
                      className="focus-ring w-full rounded-md px-2 py-1.5 text-start text-xs text-muted-foreground transition-colors hover:bg-accent hover:text-foreground"
                    >
                      {tr(prompt)}
                    </button>
                  </li>
                ))}
              </ul>
              <Button variant="outline" size="sm" className="mt-3 w-full" onClick={() => go("", true)}>
                {tr("Open full Dalel")}
                <ArrowRight className="size-4 rtl:rotate-180" aria-hidden />
              </Button>
            </>
          )}
        </div>
      ) : null}

      <Button
        type="button"
        onClick={() => setOpen((o) => !o)}
        aria-expanded={open}
        aria-label={open ? tr("Close Dalel") : tr("Ask Dalel")}
        className={cn(
          "pointer-events-auto size-12 rounded-full p-0 shadow-lg",
          "focus-ring transition-transform hover:scale-105",
        )}
      >
        <DalelMark className="size-5" />
      </Button>
    </div>
  );
}
