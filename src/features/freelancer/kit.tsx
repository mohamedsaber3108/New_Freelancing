/** Shared shell, navigation and building blocks for the freelancer operating system. */
import { MoneyAmount } from "@/design-system/money-amount";
import { formatMoney } from "@/design-system/money-format";
import { usePreferencesStore } from "@/stores/preferences-store";
import { Link, useLocation } from "@tanstack/react-router";
import type { LinkProps } from "@tanstack/react-router";
import {
  AlertTriangle,
  BarChart3,
  Bot,
  BriefcaseBusiness,
  CalendarClock,
  ChevronRight,
  CircleDollarSign,
  Clock,
  Compass,
  EyeOff,
  FileText,
  GaugeCircle,
  GraduationCap,
  Images,
  LayoutDashboard,
  LineChart,
  type LucideIcon,
  Medal,
  Menu,
  Receipt,
  Repeat,
  Rocket,
  Settings,
  Sparkles,
  Star,
  Target,
  TrendingUp,
  Users,
  Wallet,
} from "lucide-react";
import { type ReactNode, useState } from "react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from "@/components/ui/dialog";
import { Checkbox } from "@/components/ui/checkbox";
import { Progress } from "@/components/ui/progress";
import { ScrollArea } from "@/components/ui/scroll-area";
import { Sheet, SheetContent, SheetTitle, SheetTrigger } from "@/components/ui/sheet";
import { Panel, Text } from "@/design-system/primitives";
import { cn } from "@/lib/utils";

type NavTo = NonNullable<LinkProps["to"]>;

export const freelancerNav: { group: string; items: { to: NavTo; label: string; icon: LucideIcon }[] }[] = [
  {
    group: "Run the business",
    items: [
      { to: "/freelancer", label: "Dashboard", icon: LayoutDashboard },
      { to: "/freelancer/opportunities", label: "Opportunities", icon: Compass },
      { to: "/freelancer/matches", label: "Get matched", icon: Target },
      { to: "/freelancer/proposals", label: "Proposals", icon: FileText },
      { to: "/freelancer/projects", label: "Projects", icon: BriefcaseBusiness },
    ],
  },
  {
    group: "Offerings",
    items: [
      { to: "/freelancer/services", label: "Services", icon: Sparkles },
      { to: "/freelancer/portfolio", label: "Portfolio", icon: Images },
      { to: "/freelancer/case-studies", label: "Case studies", icon: FileText },
      { to: "/freelancer/retainers", label: "Retainers", icon: Repeat },
    ],
  },
  {
    group: "Clients & money",
    items: [
      { to: "/freelancer/clients", label: "Clients", icon: Users },
      { to: "/freelancer/crm", label: "CRM", icon: LineChart },
      { to: "/freelancer/invoices", label: "Invoices", icon: Receipt },
      { to: "/freelancer/earnings", label: "Earnings", icon: Wallet },
      { to: "/freelancer/analytics", label: "Analytics", icon: BarChart3 },
    ],
  },
  {
    group: "Time & capacity",
    items: [
      { to: "/freelancer/availability", label: "Availability", icon: CalendarClock },
      { to: "/freelancer/capacity", label: "Capacity", icon: GaugeCircle },
    ],
  },
  {
    group: "Career",
    items: [
      { to: "/freelancer/skills", label: "Skills", icon: Star },
      { to: "/freelancer/reputation", label: "Reputation", icon: Medal },
      { to: "/freelancer/growth", label: "Growth", icon: TrendingUp },
      { to: "/freelancer/learning", label: "Learning", icon: GraduationCap },
      { to: "/freelancer/junior-launchpad", label: "Junior Launchpad", icon: Rocket },
    ],
  },
  {
    group: "Assist",
    items: [
      { to: "/freelancer/ai-agent", label: "AI agent", icon: Bot },
      { to: "/freelancer/settings", label: "Settings", icon: Settings },
    ],
  },
];

function NavList({ onNavigate }: { onNavigate?: () => void }) {
  const pathname = useLocation({ select: (l) => l.pathname });
  return (
    <nav aria-label="Freelancer workspace" className="space-y-5 p-3">
      {freelancerNav.map((group) => (
        <div key={group.group} className="space-y-1">
          <p className="px-3 pb-1 text-[11px] font-semibold uppercase tracking-[0.1em] text-muted-foreground">
            {group.group}
          </p>
          {group.items.map((item) => {
            const Icon = item.icon;
            const active = pathname === item.to;
            return (
              <Link
                key={item.to}
                to={item.to}
                onClick={onNavigate}
                className={cn(
                  "flex items-center gap-3 rounded-lg px-3 py-2 text-sm transition-colors",
                  active
                    ? "bg-primary/10 font-medium text-primary"
                    : "text-muted-foreground hover:bg-muted hover:text-foreground",
                )}
              >
                <Icon className="size-4 shrink-0" aria-hidden />
                <span className="flex-1 text-start">{item.label}</span>
              </Link>
            );
          })}
        </div>
      ))}
    </nav>
  );
}

/** Shell used by every /freelancer surface so the OS feels like one product. */
export function FreelancerShell({
  title,
  description,
  actions,
  children,
}: {
  title: string;
  description?: string | undefined;
  actions?: ReactNode | undefined;
  children: ReactNode;
}) {
  const [open, setOpen] = useState(false);
  return (
    <div className="flex min-h-screen bg-muted/30">
      <aside className="sticky top-0 hidden h-screen w-64 shrink-0 border-e border-border bg-background lg:block">
        <Link to="/" className="flex h-16 items-center gap-2 border-b border-border px-5 font-semibold">
          <span className="grid size-8 place-items-center rounded-lg bg-primary text-primary-foreground">
            <Sparkles className="size-4" aria-hidden />
          </span>
          USAM
          <Badge variant="secondary" className="ms-auto text-[10px]">
            Freelancer
          </Badge>
        </Link>
        <ScrollArea className="h-[calc(100vh-4rem)]">
          <NavList />
        </ScrollArea>
      </aside>

      <div className="flex min-w-0 flex-1 flex-col">
        <header className="sticky top-0 z-30 border-b border-border bg-background/85 backdrop-blur-xl">
          <div className="flex h-16 items-center gap-3 px-4 sm:px-6">
            <Sheet open={open} onOpenChange={setOpen}>
              <SheetTrigger asChild>
                <Button variant="ghost" size="icon" aria-label="Open navigation" className="min-h-11 min-w-11 lg:hidden">
                  <Menu className="size-5" aria-hidden />
                </Button>
              </SheetTrigger>
              <SheetContent side="left" className="w-72 p-0">
                <SheetTitle className="px-5 py-4">Freelancer workspace</SheetTitle>
                <ScrollArea className="h-[calc(100vh-4rem)]">
                  <NavList onNavigate={() => setOpen(false)} />
                </ScrollArea>
              </SheetContent>
            </Sheet>
            <div className="min-w-0 flex-1">
              <h1 className="truncate text-base font-semibold">{title}</h1>
              {description ? (
                <p className="truncate text-xs text-muted-foreground">{description}</p>
              ) : null}
            </div>
            {actions}
          </div>
        </header>
        <main className="flex-1 space-y-6 p-4 sm:p-6">{children}</main>
      </div>
    </div>
  );
}

/* --------------------------------- helpers -------------------------------- */

export const money = (value: number, currency = "USD") =>
  formatMoney(value, currency, usePreferencesStore.getState().locale, 0);

export function Section({
  title,
  description,
  action,
  children,
}: {
  title: string;
  description?: string | undefined;
  action?: ReactNode | undefined;
  children: ReactNode;
}) {
  return (
    <section className="space-y-3">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h2 className="text-lg font-semibold tracking-[-0.01em]">{title}</h2>
          {description ? <p className="text-sm text-muted-foreground">{description}</p> : null}
        </div>
        {action}
      </div>
      {children}
    </section>
  );
}

export function KeyValue({ items }: { items: { label: string; value: ReactNode }[] }) {
  return (
    <dl className="grid gap-3 sm:grid-cols-2">
      {items.map((item) => (
        <div key={item.label} className="space-y-0.5">
          <dt className="text-xs uppercase tracking-[0.08em] text-muted-foreground">{item.label}</dt>
          <dd className="text-sm font-medium">{item.value}</dd>
        </div>
      ))}
    </dl>
  );
}

export function Bullets({ items, icon: Icon = ChevronRight }: { items: string[]; icon?: LucideIcon }) {
  return (
    <ul className="space-y-1.5 text-sm text-muted-foreground">
      {items.map((item) => (
        <li key={item} className="flex gap-2">
          <Icon className="mt-0.5 size-4 shrink-0 text-primary rtl:rotate-180" aria-hidden />
          <span>{item}</span>
        </li>
      ))}
    </ul>
  );
}

export function MetricBar({ label, value, max = 100, hint }: { label: string; value: number; max?: number | undefined; hint?: string | undefined }) {
  const pct = Math.min(100, Math.round((value / max) * 100));
  return (
    <div className="space-y-1.5">
      <div className="flex items-center justify-between text-sm">
        <span className="font-medium">{label}</span>
        <span className="text-muted-foreground">{hint ?? `${pct}%`}</span>
      </div>
      <Progress value={pct} />
    </div>
  );
}

export function RiskBadge({ risk }: { risk: "low" | "medium" | "high" }) {
  return (
    <Badge
      variant="outline"
      className={cn(
        "gap-1 capitalize",
        risk === "low" && "border-success/40 text-success",
        risk === "medium" && "border-warning/40 text-warning",
        risk === "high" && "border-error/40 text-error",
      )}
    >
      {risk !== "low" ? <AlertTriangle className="size-3" aria-hidden /> : null}
      {risk} risk
    </Badge>
  );
}

/** Service moderation states (PR 8): own tone, icon and an English + Arabic label, so colour is not the only cue. */
const MODERATION_PILLS: Record<string, { en: string; ar: string; tone: string; icon: LucideIcon }> = {
  review: { en: "In review", ar: "قيد المراجعة", tone: "border-info/40 text-info", icon: Clock },
  rejected: { en: "Rejected", ar: "مرفوض", tone: "border-error/40 text-error", icon: AlertTriangle },
  hidden: { en: "Hidden", ar: "مخفي", tone: "border-border text-muted-foreground", icon: EyeOff },
};

export function StatusPill({ status }: { status: string }) {
  const mod = MODERATION_PILLS[status];
  if (mod) {
    const Icon = mod.icon;
    return (
      <Badge variant="outline" className={cn("gap-1", mod.tone)}>
        <Icon className="size-3" aria-hidden />
        <span lang="en" dir="ltr">
          {mod.en}
        </span>
        <span aria-hidden>·</span>
        <span lang="ar" dir="rtl">
          {mod.ar}
        </span>
      </Badge>
    );
  }
  const tone =
    /paid|won|accepted|active|published|approved|current|done/i.test(status)
      ? "border-success/40 text-success"
      : /overdue|lost|blocked|ignored|ending/i.test(status)
        ? "border-error/40 text-error"
        : /review|pending|draft|paused|at_risk|in_review|watch/i.test(status)
          ? "border-warning/40 text-warning"
          : "border-border text-muted-foreground";
  return (
    <Badge variant="outline" className={cn("capitalize", tone)}>
      {status.replace(/_/g, " ")}
    </Badge>
  );
}

/**
 * Every money-moving, contractual or client-visible action goes through an
 * explicit review dialog with an acknowledgement — never a bare click.
 */
export function ConfirmAction({
  trigger,
  title,
  description,
  details,
  acknowledgement,
  confirmLabel,
  onConfirm,
  pending,
}: {
  trigger: ReactNode;
  title: string;
  description: string;
  details?: { label: string; value: ReactNode }[] | undefined;
  acknowledgement: string;
  confirmLabel: string;
  onConfirm: () => void;
  pending?: boolean | undefined;
}) {
  const [open, setOpen] = useState(false);
  const [ack, setAck] = useState(false);
  return (
    <Dialog
      open={open}
      onOpenChange={(next) => {
        setOpen(next);
        if (!next) setAck(false);
      }}
    >
      <DialogTrigger asChild>{trigger}</DialogTrigger>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>{title}</DialogTitle>
          <DialogDescription>{description}</DialogDescription>
        </DialogHeader>
        {details?.length ? (
          <Panel variant="muted" padding="sm">
            <KeyValue items={details} />
          </Panel>
        ) : null}
        <label className="flex items-start gap-3 text-sm">
          <Checkbox checked={ack} onCheckedChange={(v) => setAck(v === true)} aria-label="Acknowledge" />
          <span className="text-muted-foreground">{acknowledgement}</span>
        </label>
        <DialogFooter>
          <Button variant="outline" onClick={() => setOpen(false)}>
            Cancel
          </Button>
          <Button
            disabled={!ack || pending}
            onClick={() => {
              onConfirm();
              setOpen(false);
              setAck(false);
            }}
          >
            {pending ? "Working…" : confirmLabel}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}

export function AIPanel({
  title = "AI recommendation",
  children,
}: {
  title?: string;
  children: ReactNode;
}) {
  return (
    <Panel variant="brand" className="space-y-3">
      <div className="flex items-center gap-2">
        <span className="grid size-7 place-items-center rounded-md bg-primary/15 text-primary">
          <Bot className="size-4" aria-hidden />
        </span>
        <Text token="label">{title}</Text>
      </div>
      {children}
    </Panel>
  );
}

export function EarningsPill({ amount, currency = "USD" }: { amount: number; currency?: string }) {
  return (
    <span className="inline-flex items-center gap-1 text-sm font-semibold">
      <CircleDollarSign className="size-4 text-muted-foreground" aria-hidden />
      <MoneyAmount amount={amount} currency={currency} maximumFractionDigits={0} />
    </span>
  );
}
