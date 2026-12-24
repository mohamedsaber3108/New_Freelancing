import { Link, useRouter } from "@tanstack/react-router";
import {
  Ban,
  CloudOff,
  Clock,
  Hammer,
  Lock,
  SearchX,
  ServerCrash,
  TimerReset,
} from "lucide-react";
import type { ReactNode } from "react";

import { Button } from "@/components/ui/button";
import type { AppPath } from "@/navigation/nav-config";
import { useTr } from "@/i18n/provider";

export type ErrorKind =
  | "not-found"
  | "forbidden"
  | "server"
  | "network"
  | "session-expired"
  | "maintenance"
  | "rate-limit"
  | "permission";

const config: Record<
  ErrorKind,
  { code: string; icon: typeof Ban; title: string; body: string; primary?: { label: string; to: AppPath } }
> = {
  "not-found": {
    code: "404",
    icon: SearchX,
    title: "We couldn't find that page",
    body: "The link may be outdated, or the item was moved. Try search, or start from a hub page.",
    primary: { label: "Search the platform", to: "/search" },
  },
  forbidden: {
    code: "403",
    icon: Lock,
    title: "You don't have access to this area",
    body: "Your current role can't open this surface. Ask a workspace owner to grant access, or switch workspace.",
    primary: { label: "Go to your workspace", to: "/workspace" },
  },
  permission: {
    code: "403",
    icon: Ban,
    title: "Permission denied",
    body: "This action needs a permission your role doesn't have yet. An admin can enable it in members settings.",
    primary: { label: "Contact support", to: "/support" },
  },
  server: {
    code: "500",
    icon: ServerCrash,
    title: "Something broke on our side",
    body: "The request didn't complete. Nothing was charged or changed. Retry, or contact support if it repeats.",
    primary: { label: "Contact support", to: "/support" },
  },
  network: {
    code: "Offline",
    icon: CloudOff,
    title: "You appear to be offline",
    body: "We couldn't reach the platform. Check your connection — your unsent work is kept on this device.",
  },
  "session-expired": {
    code: "Signed out",
    icon: TimerReset,
    title: "Your session expired",
    body: "For your security we ended the session after inactivity. Sign in again to pick up where you left off.",
    primary: { label: "Sign in", to: "/login" },
  },
  maintenance: {
    code: "Maintenance",
    icon: Hammer,
    title: "Scheduled maintenance in progress",
    body: "We're upgrading part of the platform. Live projects keep running; some screens are read-only for a few minutes.",
    primary: { label: "View system status", to: "/status" },
  },
  "rate-limit": {
    code: "429",
    icon: Clock,
    title: "Too many attempts",
    body: "You've hit the safety limit for this action. Wait a minute before trying again — repeated attempts extend the wait.",
  },
};

/** Full-page error surface with recovery actions. Used by routes and boundaries. */
export function ErrorPage({
  kind,
  detail,
  onRetry,
  action,
}: {
  kind: ErrorKind;
  detail?: string;
  onRetry?: () => void;
  action?: ReactNode;
}) {
  const tr = useTr();
  const router = useRouter();
  const entry = config[kind];
  const Icon = entry.icon;

  return (
    <div className="flex min-h-[70vh] items-center justify-center px-4 py-16">
      <div className="w-full max-w-lg text-center">
        <span className="mx-auto grid size-14 place-items-center rounded-lg bg-primary/10 text-primary">
          <Icon className="size-6" aria-hidden />
        </span>
        <p className="mt-6 text-xs font-semibold uppercase tracking-[0.2em] text-muted-foreground">
          {entry.code}
        </p>
        <h1 className="mt-2 text-balance text-2xl font-semibold tracking-[-0.02em]">{tr(entry.title)}</h1>
        <p className="mt-3 text-sm leading-relaxed text-muted-foreground">{detail ?? tr(entry.body)}</p>
        <div className="mt-7 flex flex-wrap items-center justify-center gap-2">
          {entry.primary ? (
            <Button asChild>
              <Link to={entry.primary.to}>{tr(entry.primary.label)}</Link>
            </Button>
          ) : null}
          <Button
            variant="outline"
            onClick={() => {
              onRetry?.();
              void router.invalidate();
            }}
          >
            {tr("Try again")}
          </Button>
          <Button variant="ghost" asChild>
            <Link to="/">{tr("Back to home")}</Link>
          </Button>
          {action}
        </div>
      </div>
    </div>
  );
}
