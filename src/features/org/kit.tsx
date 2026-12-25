/** Shared shell, navigation and block renderer for Client, Business and Enterprise OS. */
import { DataTable as UiDataTable, type DataTableColumn } from "@/components/ui/data-table";
import { Link, useLocation } from "@tanstack/react-router";
import type { LinkProps } from "@tanstack/react-router";
import {
  Banknote,
  Bell,
  Bot,
  Boxes,
  Brain,
  Briefcase,
  Building2,
  CalendarDays,
  CheckSquare,
  ClipboardList,
  Compass,
  Contact,
  FileSignature,
  FileText,
  Fingerprint,
  Gavel,
  LayoutDashboard,
  Layers,
  LifeBuoy,
  Lock,
  type LucideIcon,
  Menu,
  MessagesSquare,
  Plug,
  Receipt,
  Repeat,
  Settings,
  Shield,
  ShieldCheck,
  ShoppingCart,
  Sparkles,
  Star,
  Target,
  TrendingUp,
  UserCog,
  Users,
  UsersRound,
  Wallet,
} from "lucide-react";
import { type ReactNode, useState } from "react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Progress } from "@/components/ui/progress";
import { ScrollArea } from "@/components/ui/scroll-area";
import { Sheet, SheetContent, SheetTitle, SheetTrigger } from "@/components/ui/sheet";
import { Panel, Text } from "@/design-system/primitives";
import { AIPanel, Bullets, ConfirmAction, KeyValue, MetricBar, RiskBadge, Section, StatusPill } from "@/features/freelancer/kit";
import { cn } from "@/lib/utils";
import type { Block, Health, OrgPersona } from "@/types/org";
import { useTr } from "@/i18n/provider";

export { AIPanel, Bullets, ConfirmAction, KeyValue, MetricBar, RiskBadge, Section, StatusPill };

type NavTo = NonNullable<LinkProps["to"]>;
type NavGroup = { group: string; items: { to: NavTo; label: string; icon: LucideIcon }[] };

export const clientNav: NavGroup[] = [
  {
    group: "Work",
    items: [
      { to: "/client", label: "Dashboard", icon: LayoutDashboard },
      { to: "/client/discover", label: "Start a problem", icon: Compass },
      { to: "/client/requests", label: "Requests", icon: ClipboardList },
      { to: "/client/matches", label: "Matches", icon: Target },
      { to: "/client/projects", label: "Projects", icon: Briefcase },
    ],
  },
  {
    group: "Providers",
    items: [
      { to: "/client/talent", label: "Talent", icon: Users },
      { to: "/client/services", label: "Services", icon: Sparkles },
      { to: "/client/solutions", label: "Solutions", icon: Layers },
      { to: "/client/teams", label: "Teams", icon: UsersRound },
      { to: "/client/consultations", label: "Consultations", icon: Brain },
      { to: "/client/private-pool", label: "Private pool", icon: Boxes },
      { to: "/client/retainers", label: "Retainers", icon: Repeat },
    ],
  },
  {
    group: "Coordination",
    items: [
      { to: "/client/messages", label: "Messages", icon: MessagesSquare },
      { to: "/client/calendar", label: "Calendar", icon: CalendarDays },
      { to: "/client/documents", label: "Documents", icon: FileText },
    ],
  },
  {
    group: "Money",
    items: [
      { to: "/client/finance", label: "Finance", icon: Wallet },
      { to: "/client/invoices", label: "Invoices", icon: Receipt },
      { to: "/client/disputes", label: "Disputes", icon: Gavel },
      { to: "/client/settings", label: "Settings", icon: Settings },
    ],
  },
  {
    group: "Platform",
    items: [
      { to: "/notifications", label: "Notifications", icon: Bell },
      { to: "/contracts", label: "Contracts", icon: FileSignature },
      { to: "/data-room", label: "Data room", icon: Lock },
      { to: "/reviews", label: "Reviews", icon: Star },
      { to: "/trust-center", label: "Trust", icon: ShieldCheck },
      { to: "/support", label: "Support", icon: LifeBuoy },
    ],
  },
];

export const businessNav: NavGroup[] = [
  {
    group: "Demand",
    items: [
      { to: "/business", label: "Dashboard", icon: LayoutDashboard },
      { to: "/business/overview", label: "Portfolio", icon: Layers },
      { to: "/business/requests", label: "Requests", icon: ClipboardList },
      { to: "/business/solutions", label: "Solutions", icon: Sparkles },
      { to: "/business/projects", label: "Projects", icon: Briefcase },
    ],
  },
  {
    group: "Supply",
    items: [
      { to: "/business/talent", label: "Talent", icon: Users },
      { to: "/business/teams", label: "Teams", icon: UsersRound },
      { to: "/business/vendors", label: "Vendors", icon: Building2 },
      { to: "/business/private-talent", label: "Private network", icon: Boxes },
    ],
  },
  {
    group: "Control",
    items: [
      { to: "/business/procurement", label: "Procurement", icon: ShoppingCart },
      { to: "/business/approvals", label: "Approvals", icon: CheckSquare },
      { to: "/business/contracts", label: "Contracts", icon: FileSignature },
    ],
  },
  {
    group: "Money & insight",
    items: [
      { to: "/business/finance", label: "Finance", icon: Wallet },
      { to: "/business/spend", label: "Spend", icon: Banknote },
      { to: "/business/analytics", label: "Analytics", icon: TrendingUp },
      { to: "/business/members", label: "Members", icon: UserCog },
      { to: "/business/settings", label: "Settings", icon: Settings },
    ],
  },
  {
    group: "Platform",
    items: [
      { to: "/messages", label: "Messages", icon: MessagesSquare },
      { to: "/notifications", label: "Notifications", icon: Bell },
      { to: "/documents", label: "Documents", icon: FileText },
      { to: "/data-room", label: "Data room", icon: Lock },
      { to: "/support", label: "Support", icon: LifeBuoy },
    ],
  },
];

export const enterpriseNav: NavGroup[] = [
  {
    group: "Workforce",
    items: [
      { to: "/enterprise/workforce", label: "Workforce", icon: Users },
      { to: "/enterprise/talent-pools", label: "Talent pools", icon: Boxes },
      { to: "/enterprise/vendors", label: "Vendors", icon: Building2 },
      { to: "/enterprise/assignments", label: "Assignments", icon: Contact },
      { to: "/enterprise/requests", label: "Requests", icon: ClipboardList },
    ],
  },
  {
    group: "Governance",
    items: [
      { to: "/enterprise/compliance", label: "Compliance", icon: ShieldCheck },
      { to: "/enterprise/procurement", label: "Procurement", icon: ShoppingCart },
      { to: "/enterprise/spend", label: "Spend", icon: Banknote },
      { to: "/enterprise/analytics", label: "Analytics", icon: TrendingUp },
    ],
  },
  {
    group: "Platform",
    items: [
      { to: "/enterprise/integrations", label: "Integrations", icon: Plug },
      { to: "/enterprise/sso", label: "SSO", icon: Shield },
      { to: "/enterprise/scim", label: "SCIM", icon: Fingerprint },
      { to: "/enterprise/members", label: "Organisation", icon: UserCog },
      { to: "/enterprise/settings", label: "Settings", icon: Settings },
    ],
  },
  {
    group: "Shared",
    items: [
      { to: "/messages", label: "Messages", icon: MessagesSquare },
      { to: "/notifications", label: "Notifications", icon: Bell },
      { to: "/calendar", label: "Calendar", icon: CalendarDays },
      { to: "/documents", label: "Documents", icon: FileText },
      { to: "/contracts", label: "Contracts", icon: FileSignature },
      { to: "/finance", label: "Finance", icon: Wallet },
      { to: "/support", label: "Support", icon: LifeBuoy },
    ],
  },
];

const PERSONA = {
  client: { label: "Client OS", nav: clientNav, home: "/client" as NavTo },
  business: { label: "Business OS", nav: businessNav, home: "/business" as NavTo },
  enterprise: { label: "Workforce OS", nav: enterpriseNav, home: "/enterprise/workforce" as NavTo },
} satisfies Record<OrgPersona, { label: string; nav: NavGroup[]; home: NavTo }>;

function NavList({ persona, onNavigate }: { persona: OrgPersona; onNavigate?: () => void }) {
  const tr = useTr();
  const pathname = useLocation({ select: (l) => l.pathname });
  return (
    <nav aria-label={`${PERSONA[persona].label} ${tr("navigation")}`} className="space-y-5 p-3">
      {PERSONA[persona].nav.map((group) => (
        <div key={group.group} className="space-y-1">
          <p className="px-3 pb-1 text-[11px] font-semibold uppercase tracking-[0.1em] text-muted-foreground">
            {tr(group.group)}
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
                <span className="flex-1 text-start">{tr(item.label)}</span>
              </Link>
            );
          })}
        </div>
      ))}
      <div className="border-t border-border pt-3">
        <p className="px-3 pb-1 text-[11px] font-semibold uppercase tracking-[0.1em] text-muted-foreground">
          {tr("Switch workspace")}
        </p>
        {(Object.keys(PERSONA) as OrgPersona[])
          .filter((key) => key !== persona)
          .map((key) => (
            <Link
              key={key}
              to={PERSONA[key].home}
              onClick={onNavigate}
              className="flex items-center gap-3 rounded-lg px-3 py-2 text-sm text-muted-foreground transition-colors hover:bg-muted hover:text-foreground"
            >
              <Building2 className="size-4 shrink-0" aria-hidden />
              {tr(PERSONA[key].label)}
            </Link>
          ))}
      </div>
    </nav>
  );
}

export function OrgShell({
  persona,
  title,
  description,
  actions,
  children,
}: {
  persona: OrgPersona;
  title: string;
  description?: string | undefined;
  actions?: ReactNode | undefined;
  children: ReactNode;
}) {
  const tr = useTr();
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
            {tr(PERSONA[persona].label)}
          </Badge>
        </Link>
        <ScrollArea className="h-[calc(100vh-4rem)]">
          <NavList persona={persona} />
        </ScrollArea>
      </aside>

      <div className="flex min-w-0 flex-1 flex-col">
        <header className="sticky top-0 z-30 border-b border-border bg-background/85 backdrop-blur-xl">
          <div className="flex h-16 items-center gap-3 px-4 sm:px-6">
            <Sheet open={open} onOpenChange={setOpen}>
              <SheetTrigger asChild>
                <Button variant="ghost" size="icon" aria-label={tr("Open navigation")} className="min-h-11 min-w-11 lg:hidden">
                  <Menu className="size-5" aria-hidden />
                </Button>
              </SheetTrigger>
              <SheetContent side="left" className="w-72 p-0">
                <SheetTitle className="px-5 py-4">{tr(PERSONA[persona].label)}</SheetTitle>
                <ScrollArea className="h-[calc(100vh-4rem)]">
                  <NavList persona={persona} onNavigate={() => setOpen(false)} />
                </ScrollArea>
              </SheetContent>
            </Sheet>
            <div className="min-w-0 flex-1">
              <h1 className="truncate text-base font-semibold">{tr(title)}</h1>
              {description ? <p className="truncate text-xs text-muted-foreground">{tr(description)}</p> : null}
            </div>
            {actions}
          </div>
        </header>
        <main className="flex-1 space-y-8 p-4 sm:p-6">{children}</main>
      </div>
    </div>
  );
}

/* --------------------------------- health --------------------------------- */

const HEALTH_LABEL: Record<Health, string> = {
  healthy: "Healthy",
  at_risk: "At risk",
  blocked: "Blocked",
  critical: "Critical",
};

export function HealthBadge({ health }: { health: Health }) {
  const tr = useTr();
  return (
    <Badge
      variant="outline"
      className={cn(
        health === "healthy" && "border-success/40 text-success",
        health === "at_risk" && "border-warning/40 text-warning",
        health === "blocked" && "border-error/40 text-error",
        health === "critical" && "border-error/60 bg-error/10 text-error",
      )}
    >
      {tr(HEALTH_LABEL[health])}
    </Badge>
  );
}

export function MetricGrid({ items }: { items: { label: string; value: ReactNode; hint?: string; trend?: string }[] }) {
  const tr = useTr();
  return (
    <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
      {items.map((item) => (
        <Panel key={item.label} className="space-y-1">
          <Text token="label" className="text-muted-foreground">
            {tr(item.label)}
          </Text>
          <p className="text-2xl font-semibold tracking-[-0.02em]">{typeof item.value === "string" ? tr(item.value) : item.value}</p>
          {item.hint ? <p className="text-xs text-muted-foreground">{tr(item.hint)}</p> : null}
          {item.trend ? <p className="text-xs font-medium text-primary">{item.trend}</p> : null}
        </Panel>
      ))}
    </div>
  );
}

/**
 * Positional-cells table used by the org and platform pages. It renders the shared
 * `@/components/ui/data-table` (search, sort, paging, stacked cards on small screens) and adds a
 * status column; there is no second table implementation.
 */
type OrgRow = { id: string; cells: ReactNode[]; status?: string };

export function DataTable({
  columns,
  rows,
  emptyLabel = "Nothing here yet.",
}: {
  columns: string[];
  rows: OrgRow[];
  emptyLabel?: string | undefined;
}) {
  const tr = useTr();
  const cols: DataTableColumn<OrgRow>[] = [
    ...columns.map((header, index) => ({
      id: `c${index}`,
      header,
      // Tables mix names with fixed words such as "approved": only known words change.
      cell: (row: OrgRow) => {
        const cell = row.cells[index] ?? null;
        return typeof cell === "string" ? tr(cell) : cell;
      },
      value: (row: OrgRow) => {
        const cell = row.cells[index];
        return typeof cell === "string" || typeof cell === "number" ? cell : "";
      },
    })),
    {
      id: "status",
      header: "Status",
      cell: (row: OrgRow) => (row.status ? <StatusPill status={row.status} /> : "—"),
      value: (row: OrgRow) => row.status ?? "",
    },
  ];
  return (
    <UiDataTable
      rows={rows}
      columns={cols}
      rowId={(row) => row.id}
      caption={columns.join(", ")}
      emptyTitle={tr(emptyLabel)}
    />
  );
}

/* ------------------------------ block renderer ----------------------------- */

export function BlockView({ block, onAction }: { block: Block; onAction?: (id: string) => void }) {
  const tr = useTr();
  switch (block.kind) {
    case "metrics":
      return block.title ? (
        <Section title={tr(block.title)}>
          <MetricGrid items={block.items} />
        </Section>
      ) : (
        <MetricGrid items={block.items} />
      );

    case "keyvalues":
      return (
        <Section title={tr(block.title)} description={tr(block.description)}>
          <Panel>
            <KeyValue items={block.items} />
          </Panel>
        </Section>
      );

    case "list":
      return (
        <Section title={tr(block.title)} description={tr(block.description)}>
          {block.items.length ? (
            <div className="grid gap-3">
              {block.items.map((item) => {
                const body = (
                  <Panel className="space-y-2 transition-colors hover:border-primary/40">
                    <div className="flex flex-wrap items-start justify-between gap-2">
                      <div className="min-w-0">
                        <p className="font-medium">{tr(item.title)}</p>
                        {item.subtitle ? <p className="text-sm text-muted-foreground">{tr(item.subtitle)}</p> : null}
                      </div>
                      <div className="flex items-center gap-2">
                        {item.risk ? <RiskBadge risk={item.risk} /> : null}
                        {item.status ? <StatusPill status={item.status} /> : null}
                      </div>
                    </div>
                    {item.meta?.length ? (
                      <p className="text-xs text-muted-foreground">{item.meta.map(tr).join(" · ")}</p>
                    ) : null}
                    {typeof item.progress === "number" ? <Progress value={item.progress} /> : null}
                  </Panel>
                );
                return item.to ? (
                  <Link key={item.id} to={item.to} className="block rounded-xl focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring">
                    {body}
                  </Link>
                ) : (
                  <div key={item.id}>{body}</div>
                );
              })}
            </div>
          ) : (
            <Panel variant="muted" className="text-sm text-muted-foreground">
              {tr(block.emptyLabel) ?? tr("Nothing here yet.")}
            </Panel>
          )}
        </Section>
      );

    case "table":
      return (
        <Section title={tr(block.title)} description={tr(block.description)}>
          <DataTable columns={block.columns} rows={block.rows} emptyLabel={tr(block.emptyLabel) ?? tr("Nothing here yet.")} />
        </Section>
      );

    case "bars":
      return (
        <Section title={tr(block.title)} description={tr(block.description)}>
          <Panel className="space-y-4">
            {block.items.map((item) => (
              <MetricBar key={item.label} label={tr(item.label)} value={item.value} max={item.max} hint={tr(item.hint)} />
            ))}
          </Panel>
        </Section>
      );

    case "timeline":
      return (
        <Section title={tr(block.title)}>
          <Panel>
            <ol className="relative space-y-4 ps-5">
              {block.items.map((item) => (
                <li key={item.id} className="relative">
                  <span className="absolute -start-5 top-1.5 size-2 rounded-full bg-primary" aria-hidden />
                  <p className="text-sm font-medium">{tr(item.title)}</p>
                  <p className="text-xs text-muted-foreground">
                    {item.at} — {item.detail}
                  </p>
                </li>
              ))}
            </ol>
          </Panel>
        </Section>
      );

    case "ai":
      return (
        <AIPanel title={tr(block.title)}>
          <p className="text-sm">{block.summary}</p>
          <Bullets items={block.points} />
        </AIPanel>
      );

    case "notes":
      return (
        <Section title={tr(block.title)}>
          <Panel>
            <Bullets items={block.items} />
          </Panel>
        </Section>
      );

    case "actions":
      // Without a handler that calls the server, a button here could only pretend to work.
      if (!onAction) return null;
      return (
        <Section title={tr(block.title)} description={tr(block.description)}>
          <Panel className="flex flex-wrap gap-3">
            {block.items.map((action) => (
              <ConfirmAction
                key={action.id}
                trigger={<Button variant="outline">{tr(action.label)}</Button>}
                title={tr(action.title)}
                description={tr(action.description)}
                details={action.details}
                acknowledgement={tr(action.acknowledgement)}
                confirmLabel={tr(action.confirmLabel)}
                onConfirm={() => onAction(action.id)}
              />
            ))}
          </Panel>
        </Section>
      );

    case "kanban":
      return (
        <Section title={tr(block.title)}>
          <div className="grid gap-3 md:grid-cols-2 xl:grid-cols-4">
            {block.columns.map((column) => (
              <Panel key={column.name} className="space-y-3">
                <div className="flex items-center justify-between">
                  <Text token="label">{column.name}</Text>
                  <Badge variant="secondary">{column.cards.length}</Badge>
                </div>
                {column.cards.map((card) => (
                  <div key={card.id} className="space-y-1 rounded-lg border border-border bg-background p-3">
                    <p className="text-sm font-medium">{tr(card.title)}</p>
                    <p className="text-xs text-muted-foreground">
                      {card.assignee}{" · "}{tr("due")}{" "}{card.due}
                    </p>
                    <div className="flex flex-wrap gap-1.5">
                      <StatusPill status={card.priority} />
                      {card.dependsOn ? (
                        <Badge variant="outline" className="text-[10px]">
                          {tr("depends on")}{" "}{card.dependsOn}
                        </Badge>
                      ) : null}
                    </div>
                  </div>
                ))}
              </Panel>
            ))}
          </div>
        </Section>
      );

    case "integrations":
      return (
        <Section title={tr(block.title)} description={tr(block.description)}>
          <div className="grid gap-3 md:grid-cols-2 xl:grid-cols-3">
            {block.items.map((integration) => (
              <Panel key={integration.id} className="space-y-2">
                <p className="font-medium">{integration.name}</p>
                <p className="text-sm text-muted-foreground">{tr(integration.description)}</p>
                <StatusPill status={integration.status} />
              </Panel>
            ))}
          </div>
        </Section>
      );

    default:
      return null;
  }
}
