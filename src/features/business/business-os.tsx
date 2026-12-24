/** Business OS pages (Spec 11 req 4): approvals, budgets + spend + consolidated invoice, private pool. */
import { useState, type ReactNode } from "react";

import { AsyncState, CardSkeleton, EmptyState } from "@/components/states/state-views";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Panel, Text } from "@/design-system/primitives";
import { OrgShell } from "@/features/org/kit";
import {
  useApprovalPolicies,
  useApprovalRequests,
  useBudgets,
  useBusinessOrg,
  useConsolidatedInvoice,
  useCreateBudget,
  useCreatePolicy,
  useDecideApproval,
  useDisablePolicy,
  usePoolChange,
  usePoolSearch,
  usePrivatePool,
  useSpendAnalytics,
} from "@/hooks/use-business";
import { useI18n } from "@/i18n/provider";
import { businessDownloads } from "@/services";
import type { SpendGroup } from "@/types/business";
import type { OrgPersona } from "@/types/org";
import { useTr } from "@/i18n/provider";

/** Resolves the organization, then renders the page body for it. */
function WithOrg({
  persona,
  title,
  description,
  children,
}: {
  persona: OrgPersona;
  title: string;
  description: string;
  children: (org: string) => ReactNode;
}) {
  const { tr } = useI18n();
  const org = useBusinessOrg();
  return (
    <OrgShell persona={persona} title={tr(title)} description={tr(description)}>
      <AsyncState
        query={org}
        skeleton={<CardSkeleton rows={3} />}
        empty={
          <EmptyState
            title={tr("No organization yet")}
            body={tr("Create an organization or accept an invitation to use this page.")}
          />
        }
      >
        {(o) => (o ? <>{children(o.id)}</> : null)}
      </AsyncState>
    </OrgShell>
  );
}

type Tr = (s: string) => string;

const roleLabel = (tr: Tr, key: string) =>
  ({ finance: tr("Finance"), owner: tr("Owner"), admin: tr("Admin") })[key] ?? key;

const statusLabel = (tr: Tr, key: string) =>
  ({
    pending: tr("Waiting for a decision"),
    approved: tr("Approved"),
    rejected: tr("Rejected"),
    cancelled: tr("Cancelled"),
  })[key] ?? key;

const budgetLabel = (tr: Tr, key: string) =>
  ({ ok: tr("Within budget"), alert: tr("Near the limit"), stopped: tr("Limit reached") })[key] ??
  key;

async function download(path: string, filename: string, onFail: () => void) {
  const { downloadAuthed } = await import("@/services/http-transport");
  if (!(await downloadAuthed(path, filename))) onFail();
}

// ── Approvals ─────────────────────────────────────────────────────────────────────────────
export function ApprovalsPage({ persona }: { persona: OrgPersona }) {
  const tr = useTr();
  return (
    <WithOrg
      persona={persona}
      title={tr("Approvals")}
      description={tr("Payments above a limit wait here until a person with the right role decides.")}
    >
      {(org) => (
        <div className="space-y-8">
          <ApprovalQueue org={org} />
          <PolicyEditor org={org} />
        </div>
      )}
    </WithOrg>
  );
}

function ApprovalQueue({ org }: { org: string }) {
  const { tr } = useI18n();
  const requests = useApprovalRequests(org);
  const decide = useDecideApproval(org);
  const [note, setNote] = useState("");
  return (
    <section className="space-y-3" aria-labelledby="approval-queue">
      <h2 id="approval-queue" className="text-lg font-semibold">
        {tr("Requests")}
      </h2>
      <AsyncState
        query={requests}
        skeleton={<CardSkeleton rows={2} />}
        isEmpty={(d) => d.results.length === 0}
        empty={
          <EmptyState title={tr("No requests")} body={tr("Nothing is waiting for a decision.")} />
        }
      >
        {(data) => (
          <ul className="space-y-3">
            {data.results.map((r) => (
              <li key={r.id}>
                <Panel className="space-y-2">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <p className="font-medium tabular-nums">
                      <bdi>
                        {r.amount} {r.currency}
                      </bdi>
                    </p>
                    <Badge variant={r.status === "pending" ? "default" : "secondary"}>
                      {statusLabel(tr, r.status)}
                    </Badge>
                  </div>
                  <p className="text-sm text-muted-foreground">
                    {tr("Requested by")}: <bdi>{r.requestedBy ?? "—"}</bdi> · {tr("Decided by")}:{" "}
                    <bdi>{r.decidedBy ?? "—"}</bdi>
                  </p>
                  {r.status === "pending" ? (
                    <div className="flex flex-wrap items-end gap-2">
                      <div className="min-w-48 flex-1">
                        <Label htmlFor={`note-${r.id}`}>{tr("Note")}</Label>
                        <Input
                          id={`note-${r.id}`}
                          value={note}
                          onChange={(e) => setNote(e.target.value)}
                        />
                      </div>
                      <Button
                        disabled={decide.isPending}
                        onClick={() => decide.mutate({ id: r.id, approve: true, note })}
                      >
                        {tr("Approve")}
                      </Button>
                      <Button
                        variant="outline"
                        disabled={decide.isPending}
                        onClick={() => decide.mutate({ id: r.id, approve: false, note })}
                      >
                        {tr("Reject")}
                      </Button>
                    </div>
                  ) : null}
                </Panel>
              </li>
            ))}
          </ul>
        )}
      </AsyncState>
      {decide.isError ? (
        <p role="alert" className="text-sm text-destructive">
          {tr("Your role cannot decide this request, or it was already decided.")}
        </p>
      ) : null}
    </section>
  );
}

const APPROVER_ROLES = ["finance", "owner", "admin"] as const;

function PolicyEditor({ org }: { org: string }) {
  const { tr } = useI18n();
  const policies = useApprovalPolicies(org);
  const create = useCreatePolicy(org);
  const disable = useDisablePolicy(org);
  const [threshold, setThreshold] = useState("");
  const [currency, setCurrency] = useState("EGP");
  const [roles, setRoles] = useState<string[]>(["finance"]);
  return (
    <section className="space-y-3" aria-labelledby="approval-policies">
      <h2 id="approval-policies" className="text-lg font-semibold">
        {tr("Approval rules")}
      </h2>
      <AsyncState
        query={policies}
        skeleton={<CardSkeleton rows={1} />}
        isEmpty={(d) => d.results.filter((p) => p.isActive).length === 0}
        empty={
          <EmptyState
            title={tr("No rules")}
            body={tr("Every payment goes ahead without approval.")}
          />
        }
      >
        {(data) => (
          <ul className="space-y-2">
            {data.results
              .filter((p) => p.isActive)
              .map((p) => (
                <li key={p.id}>
                  <Panel className="flex flex-wrap items-center justify-between gap-2 text-sm">
                    <span>
                      {tr("From")}{" "}
                      <bdi className="tabular-nums">
                        {p.threshold} {p.currency}
                      </bdi>{" "}
                      · {tr("Approved by")}:{" "}
                      {p.approverRoles.map((r) => roleLabel(tr, r)).join(", ")}
                    </span>
                    <Button size="sm" variant="ghost" onClick={() => disable.mutate(p.id)}>
                      {tr("Turn off")}
                    </Button>
                  </Panel>
                </li>
              ))}
          </ul>
        )}
      </AsyncState>
      <form
        className="flex flex-wrap items-end gap-3"
        onSubmit={(e) => {
          e.preventDefault();
          if (threshold.trim())
            create.mutate({ threshold: threshold.trim(), currency, approverRoles: roles });
        }}
      >
        <div>
          <Label htmlFor="policy-threshold">{tr("Amount from")}</Label>
          <Input
            id="policy-threshold"
            inputMode="decimal"
            value={threshold}
            onChange={(e) => setThreshold(e.target.value)}
          />
        </div>
        <div>
          <Label htmlFor="policy-currency">{tr("Currency")}</Label>
          <Input
            id="policy-currency"
            maxLength={3}
            value={currency}
            onChange={(e) => setCurrency(e.target.value.toUpperCase())}
          />
        </div>
        <fieldset className="flex gap-3">
          <legend className="text-sm">{tr("Approved by")}</legend>
          {APPROVER_ROLES.map((r) => (
            <label key={r} className="flex items-center gap-1 text-sm">
              <input
                type="checkbox"
                checked={roles.includes(r)}
                onChange={() =>
                  setRoles((prev) =>
                    prev.includes(r) ? prev.filter((x) => x !== r) : [...prev, r],
                  )
                }
              />
              {roleLabel(tr, r)}
            </label>
          ))}
        </fieldset>
        <Button type="submit" disabled={create.isPending || roles.length === 0}>
          {tr("Add rule")}
        </Button>
      </form>
      {create.isError ? (
        <p role="alert" className="text-sm text-destructive">
          {tr("Could not save the change. Try again.")}
        </p>
      ) : null}
    </section>
  );
}

// ── Spend: budgets, analytics, consolidated invoice ───────────────────────────────────────
export function SpendPage({ persona }: { persona: OrgPersona }) {
  const tr = useTr();
  return (
    <WithOrg
      persona={persona}
      title={tr("Spend")}
      description={tr("Budgets, money spent and the monthly invoice summary, from funded milestones.")}
    >
      {(org) => (
        <div className="space-y-8">
          <Budgets org={org} />
          <SpendBreakdown org={org} />
          <MonthlyInvoice org={org} />
        </div>
      )}
    </WithOrg>
  );
}

function Budgets({ org }: { org: string }) {
  const { tr, formatNumber } = useI18n();
  const budgets = useBudgets(org);
  const create = useCreateBudget(org);
  const [name, setName] = useState("");
  const [amount, setAmount] = useState("");
  const [currency, setCurrency] = useState("EGP");
  return (
    <section className="space-y-3" aria-labelledby="budgets">
      <h2 id="budgets" className="text-lg font-semibold">
        {tr("Budgets")}
      </h2>
      <AsyncState
        query={budgets}
        skeleton={<CardSkeleton rows={1} />}
        isEmpty={(d) => d.results.length === 0}
        empty={
          <EmptyState
            title={tr("No budgets")}
            body={tr("Add a budget to get an alert at 80% and a stop at 100%.")}
          />
        }
      >
        {(data) => (
          <ul className="grid gap-3 sm:grid-cols-2">
            {data.results.map((b) => (
              <li key={b.id}>
                <Panel className="space-y-1">
                  <div className="flex items-center justify-between gap-2">
                    <p className="font-medium">{b.name}</p>
                    <Badge variant={b.state === "ok" ? "secondary" : "default"}>
                      {budgetLabel(tr, b.state)}
                    </Badge>
                  </div>
                  <p className="text-sm tabular-nums">
                    <bdi>
                      {b.spent} / {b.amount} {b.currency}
                    </bdi>{" "}
                    ({formatNumber(b.percent)}%)
                  </p>
                  <p className="text-xs text-muted-foreground">
                    {tr("Alert at")} {formatNumber(b.alertPct)}% ·{" "}
                    {b.hardStop
                      ? `${tr("Stops at")} ${formatNumber(b.hardStopPct)}%`
                      : tr("No hard stop")}{" "}
                    · <bdi>{b.periodLabel}</bdi>
                  </p>
                </Panel>
              </li>
            ))}
          </ul>
        )}
      </AsyncState>
      <form
        className="flex flex-wrap items-end gap-3"
        onSubmit={(e) => {
          e.preventDefault();
          if (name.trim() && amount.trim())
            create.mutate({
              name: name.trim(),
              amount: amount.trim(),
              currency,
              period: "monthly",
              alertPct: 80,
              hardStop: true,
            });
        }}
      >
        <div>
          <Label htmlFor="budget-name">{tr("Name")}</Label>
          <Input id="budget-name" value={name} onChange={(e) => setName(e.target.value)} />
        </div>
        <div>
          <Label htmlFor="budget-amount">{tr("Monthly amount")}</Label>
          <Input
            id="budget-amount"
            inputMode="decimal"
            value={amount}
            onChange={(e) => setAmount(e.target.value)}
          />
        </div>
        <div>
          <Label htmlFor="budget-currency">{tr("Currency")}</Label>
          <Input
            id="budget-currency"
            maxLength={3}
            value={currency}
            onChange={(e) => setCurrency(e.target.value.toUpperCase())}
          />
        </div>
        <Button type="submit" disabled={create.isPending}>
          {tr("Add budget")}
        </Button>
      </form>
      {create.isError ? (
        <p role="alert" className="text-sm text-destructive">
          {tr("Could not save the change. Try again.")}
        </p>
      ) : null}
    </section>
  );
}

function Groups({ title, rows }: { title: string; rows: SpendGroup[] }) {
  const { tr } = useI18n();
  return (
    <Panel className="space-y-2">
      <Text as="h3" token="label">
        {tr(title)}
      </Text>
      {rows.length ? (
        <ul className="space-y-1 text-sm">
          {rows.map((g) => (
            <li key={`${g.key}-${g.currency}`} className="flex justify-between gap-2">
              <bdi>{g.key}</bdi>
              <bdi className="tabular-nums">
                {g.amount} {g.currency}
              </bdi>
            </li>
          ))}
        </ul>
      ) : (
        <p className="text-sm text-muted-foreground">{tr("Nothing spent yet.")}</p>
      )}
    </Panel>
  );
}

function SpendBreakdown({ org }: { org: string }) {
  const { tr } = useI18n();
  const spend = useSpendAnalytics(org);
  const [failed, setFailed] = useState(false);
  return (
    <section className="space-y-3" aria-labelledby="spend">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h2 id="spend" className="text-lg font-semibold">
          {tr("Money spent")}
        </h2>
        <Button
          variant="outline"
          size="sm"
          onClick={() =>
            void download(businessDownloads.spendCsv(org), "spend.csv", () => setFailed(true))
          }
        >
          {tr("Export CSV")}
        </Button>
      </div>
      {failed ? (
        <p role="alert" className="text-sm text-destructive">
          {tr("Could not open the file.")}
        </p>
      ) : null}
      <AsyncState query={spend} skeleton={<CardSkeleton rows={2} />}>
        {(data) => (
          <div className="grid gap-3 md:grid-cols-2">
            <Groups title={tr("By month")} rows={data.byMonth} />
            <Groups title={tr("By provider")} rows={data.byProvider} />
            <Groups title={tr("By category")} rows={data.byCategory} />
            <Groups title={tr("By project")} rows={data.byProject} />
            <p className="text-xs text-muted-foreground md:col-span-2">
              {tr("Spend by team is not shown: projects are not linked to teams yet.")}
            </p>
          </div>
        )}
      </AsyncState>
    </section>
  );
}

function MonthlyInvoice({ org }: { org: string }) {
  const { tr } = useI18n();
  const now = new Date();
  const [year, month] = [now.getFullYear(), now.getMonth() + 1];
  const invoice = useConsolidatedInvoice(org, year, month);
  const [failed, setFailed] = useState(false);
  return (
    <section className="space-y-3" aria-labelledby="monthly-invoice">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h2 id="monthly-invoice" className="text-lg font-semibold">
          {tr("Monthly invoice summary")}
        </h2>
        <Button
          variant="outline"
          size="sm"
          onClick={() =>
            void download(
              businessDownloads.invoiceCsv(org, year, month),
              `invoices-${year}-${month}.csv`,
              () => setFailed(true),
            )
          }
        >
          {tr("Export CSV")}
        </Button>
      </div>
      <p className="text-xs text-muted-foreground">
        {tr(
          "A summary of the invoices already issued this month. Each invoice keeps its own number.",
        )}
      </p>
      {failed ? (
        <p role="alert" className="text-sm text-destructive">
          {tr("Could not open the file.")}
        </p>
      ) : null}
      <AsyncState
        query={invoice}
        skeleton={<CardSkeleton rows={2} />}
        isEmpty={(d) => d.lines.length === 0}
        empty={<EmptyState title={tr("No invoices this month")} />}
      >
        {(data) => (
          <Panel className="space-y-2 text-sm">
            <ul className="space-y-1">
              {data.lines.map((ln) => (
                <li key={ln.number} className="flex justify-between gap-2">
                  <bdi>
                    {ln.number} · {ln.project}
                  </bdi>
                  <bdi className="tabular-nums">
                    {ln.amount} {ln.currency}
                  </bdi>
                </li>
              ))}
            </ul>
            {data.totals.map((t) => (
              <p
                key={t.currency}
                className="flex justify-between border-t border-border pt-2 font-medium"
              >
                {tr("Total")}
                <bdi className="tabular-nums">
                  {t.amount} {t.currency}
                </bdi>
              </p>
            ))}
          </Panel>
        )}
      </AsyncState>
    </section>
  );
}

// ── Private talent pool ───────────────────────────────────────────────────────────────────
export function PrivatePoolPage({ persona }: { persona: OrgPersona }) {
  const tr = useTr();
  return (
    <WithOrg
      persona={persona}
      title={tr("Private talent pool")}
      description={tr("Providers your organization prefers. Search shows them first.")}
    >
      {(org) => <PoolBody org={org} />}
    </WithOrg>
  );
}

function PoolBody({ org }: { org: string }) {
  const { tr } = useI18n();
  const [q, setQ] = useState("");
  const [submitted, setSubmitted] = useState("");
  const pool = usePrivatePool(org);
  const search = usePoolSearch(org, submitted);
  const change = usePoolChange(org);
  const entryFor = (providerId: string) =>
    pool.data?.results.find((e) => e.providerId === providerId);
  return (
    <div className="space-y-5">
      <form
        role="search"
        className="flex gap-2"
        onSubmit={(e) => {
          e.preventDefault();
          setSubmitted(q.trim());
        }}
      >
        <Label htmlFor="pool-q" className="sr-only">
          {tr("Search providers")}
        </Label>
        <Input
          id="pool-q"
          value={q}
          onChange={(e) => setQ(e.target.value)}
          placeholder={tr("Search providers")}
        />
        <Button type="submit">{tr("Search")}</Button>
      </form>
      <AsyncState
        query={search}
        skeleton={<CardSkeleton rows={3} />}
        isEmpty={(d) => d.results.length === 0}
        empty={<EmptyState title={tr("No providers found")} />}
      >
        {(data) => (
          <ul className="space-y-2">
            {data.results.map((p) => {
              const entry = entryFor(p.providerId);
              return (
                <li key={p.providerId}>
                  <Panel className="flex flex-wrap items-center justify-between gap-2">
                    <div>
                      <p className="font-medium">
                        <bdi>{p.name}</bdi> {p.inPool ? <Badge>{tr("In your pool")}</Badge> : null}
                      </p>
                      <p className="text-sm text-muted-foreground">
                        <bdi>{p.headline}</bdi>
                      </p>
                    </div>
                    {entry ? (
                      <Button
                        variant="outline"
                        size="sm"
                        onClick={() => change.mutate({ remove: entry.id })}
                      >
                        {tr("Remove from pool")}
                      </Button>
                    ) : (
                      <Button size="sm" onClick={() => change.mutate({ add: p.providerId })}>
                        {tr("Add to pool")}
                      </Button>
                    )}
                  </Panel>
                </li>
              );
            })}
          </ul>
        )}
      </AsyncState>
    </div>
  );
}
