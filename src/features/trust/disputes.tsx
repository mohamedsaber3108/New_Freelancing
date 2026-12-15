/**
 * Disputes for the two parties of a contract (Spec 09 task 7). Open a dispute on a funded
 * milestone, add evidence, offer or answer a split, and follow the timeline. Data comes from the
 * live API only: in demo mode the page says so instead of showing invented disputes.
 */
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";

import { AsyncState, CardSkeleton, EmptyState } from "@/components/states/state-views";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";
import { Panel } from "@/design-system/primitives";
import { OrgShell } from "@/features/org/kit";
import { useI18n } from "@/i18n/provider";
import { IS_MOCK_TRANSPORT, toApiError } from "@/services/api-client";
import { DISPUTE_REASONS, trustService, type PartyDispute } from "@/services/trust";
import type { OrgPersona } from "@/types/org";

const REASON_LABEL: Record<(typeof DISPUTE_REASONS)[number], string> = {
  not_delivered: "Work not delivered",
  quality: "Quality is not what was agreed",
  scope: "Scope disagreement",
  late: "Delivered late",
  unresponsive: "The other side does not respond",
  other: "Something else",
};

const STAGE_LABEL: Record<PartyDispute["stage"], string> = {
  negotiation: "Negotiation",
  mediation: "Mediation",
  decision: "Decision",
  closed: "Closed",
};

function ErrorLine({ error }: { error: unknown }) {
  const { tr } = useI18n();
  if (!error) return null;
  return (
    <p role="alert" className="text-sm text-destructive">
      {toApiError(error).message || tr("Something went wrong. Please try again.")}
    </p>
  );
}

function OpenForm() {
  const { tr } = useI18n();
  const client = useQueryClient();
  const eligible = useQuery({ queryKey: ["trust", "disputable"], queryFn: trustService.disputable });
  const [form, setForm] = useState({ milestoneId: "", reasonCode: "", reason: "" });
  const open = useMutation({
    mutationFn: () => trustService.openDispute(form),
    onSuccess: () => {
      setForm({ milestoneId: "", reasonCode: "", reason: "" });
      void client.invalidateQueries({ queryKey: ["trust", "disputes"] });
      void client.invalidateQueries({ queryKey: ["trust", "disputable"] });
    },
  });
  const ready = form.milestoneId && form.reasonCode && form.reason.trim().length >= 20;
  return (
    <Panel className="space-y-4">
      <h2 className="font-semibold">{tr("Open a dispute")}</h2>
      <p className="text-sm text-muted-foreground">
        {tr(
          "Opening a dispute holds the milestone's money until it is decided. You then have 7 days to agree a split with the other side before a USAM mediator steps in.",
        )}
      </p>
      <AsyncState
        query={eligible}
        skeleton={<CardSkeleton rows={1} />}
        isEmpty={(page) => page.results.length === 0}
        empty={<p className="text-sm text-muted-foreground">{tr("You have no funded milestone to dispute.")}</p>}
      >
        {(page) => (
          <form
            className="space-y-3"
            onSubmit={(e) => {
              e.preventDefault();
              if (ready) open.mutate();
            }}
          >
            <div className="grid gap-1">
              <Label htmlFor="dispute-milestone">{tr("Milestone")}</Label>
              <select
                id="dispute-milestone"
                className="h-9 rounded-md border border-input bg-background px-2 text-sm"
                value={form.milestoneId}
                onChange={(e) => setForm((f) => ({ ...f, milestoneId: e.target.value }))}
                required
              >
                <option value="">{tr("Choose a milestone")}</option>
                {page.results.map((m) => (
                  <option key={m.id} value={m.id}>
                    {m.project} · {m.name} · {m.amount} {m.currency}
                  </option>
                ))}
              </select>
            </div>
            <div className="grid gap-1">
              <Label htmlFor="dispute-reason-code">{tr("Reason")}</Label>
              <select
                id="dispute-reason-code"
                className="h-9 rounded-md border border-input bg-background px-2 text-sm"
                value={form.reasonCode}
                onChange={(e) => setForm((f) => ({ ...f, reasonCode: e.target.value }))}
                required
              >
                <option value="">{tr("Choose a reason")}</option>
                {DISPUTE_REASONS.map((r) => (
                  <option key={r} value={r}>
                    {tr(REASON_LABEL[r])}
                  </option>
                ))}
              </select>
            </div>
            <div className="grid gap-1">
              <Label htmlFor="dispute-reason">{tr("What went wrong")}</Label>
              <Textarea
                id="dispute-reason"
                rows={4}
                maxLength={4000}
                value={form.reason}
                onChange={(e) => setForm((f) => ({ ...f, reason: e.target.value }))}
                aria-describedby="dispute-reason-hint"
                required
              />
              <p id="dispute-reason-hint" className="text-xs text-muted-foreground">
                {tr("At least 20 characters.")}
              </p>
            </div>
            <ErrorLine error={open.error} />
            <Button type="submit" disabled={!ready || open.isPending}>
              {open.isPending ? tr("Sending") : tr("Open dispute")}
            </Button>
          </form>
        )}
      </AsyncState>
    </Panel>
  );
}

function DisputeCard({ d }: { d: PartyDispute }) {
  const { tr, formatDate } = useI18n();
  const client = useQueryClient();
  const [evidence, setEvidence] = useState("");
  const [toClient, setToClient] = useState("");
  const refresh = () => void client.invalidateQueries({ queryKey: ["trust", "disputes"] });
  const addEvidence = useMutation({
    mutationFn: () => trustService.addEvidence(d.id, evidence.trim()),
    onSuccess: () => {
      setEvidence("");
      refresh();
    },
  });
  const propose = useMutation({
    mutationFn: () => trustService.proposeSplit(d.id, toClient.trim(), ""),
    onSuccess: () => {
      setToClient("");
      refresh();
    },
  });
  const respond = useMutation({
    mutationFn: ({ id, accept }: { id: string; accept: boolean }) =>
      trustService.respondToSplit(id, accept),
    onSuccess: refresh,
  });
  const open = d.stage !== "closed";
  const canSplit = d.stage === "negotiation" || d.stage === "mediation";
  return (
    <Panel className="space-y-4" aria-labelledby={`dispute-${d.id}`}>
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h3 id={`dispute-${d.id}`} className="font-medium">
          {d.milestone ? (
            <>
              <bdi dir="auto">{d.milestone.name}</bdi> ·{" "}
              <bdi dir="ltr">
                {d.milestone.amount} {d.milestone.currency}
              </bdi>
            </>
          ) : (
            tr("Dispute")
          )}
        </h3>
        <Badge variant={open ? "secondary" : "outline"}>{tr(STAGE_LABEL[d.stage])}</Badge>
      </div>
      {d.stageDueAt && open ? (
        <p className="text-sm text-muted-foreground">
          {tr("This stage ends on")} <bdi>{formatDate(d.stageDueAt)}</bdi>
        </p>
      ) : null}
      {d.resolution ? (
        <p className="text-sm">
          <bdi dir="auto">{d.resolution}</bdi>
        </p>
      ) : null}

      <section className="space-y-1">
        <h4 className="text-sm font-semibold">{tr("Timeline")}</h4>
        <ol className="space-y-1 text-sm">
          {d.timeline.map((e) => (
            <li key={e.id}>
              <bdi>{e.at ? formatDate(e.at) : ""}</bdi> · <bdi dir="auto">{e.title}</bdi>
            </li>
          ))}
        </ol>
      </section>

      {d.proposals.length ? (
        <section className="space-y-2">
          <h4 className="text-sm font-semibold">{tr("Split offers")}</h4>
          <ul className="space-y-2 text-sm">
            {d.proposals.map((p) => (
              <li key={p.id} className="flex flex-wrap items-center gap-2">
                <span>
                  {tr("To the client")} <bdi dir="ltr">{p.amountToClient}</bdi> · {tr("To the provider")}{" "}
                  <bdi dir="ltr">{p.amountToProvider}</bdi>
                </span>
                <Badge variant="outline">{tr(p.status === "pending" ? "Waiting" : p.status === "accepted" ? "Accepted" : p.status === "rejected" ? "Rejected" : "Replaced")}</Badge>
                {p.status === "pending" && !p.mine && canSplit ? (
                  <>
                    <Button
                      size="sm"
                      disabled={respond.isPending}
                      onClick={() => respond.mutate({ id: p.id, accept: true })}
                    >
                      {tr("Accept split")}
                    </Button>
                    <Button
                      size="sm"
                      variant="outline"
                      disabled={respond.isPending}
                      onClick={() => respond.mutate({ id: p.id, accept: false })}
                    >
                      {tr("Decline")}
                    </Button>
                  </>
                ) : null}
              </li>
            ))}
          </ul>
          <p className="text-xs text-muted-foreground">
            {tr("Accepting a split moves the money at once, so we ask for your password again.")}
          </p>
          <ErrorLine error={respond.error} />
        </section>
      ) : null}

      {open ? (
        <form
          className="space-y-2"
          onSubmit={(e) => {
            e.preventDefault();
            if (evidence.trim()) addEvidence.mutate();
          }}
        >
          <Label htmlFor={`evidence-${d.id}`}>{tr("Add evidence")}</Label>
          <Textarea
            id={`evidence-${d.id}`}
            rows={3}
            maxLength={4000}
            value={evidence}
            onChange={(e) => setEvidence(e.target.value)}
          />
          <ErrorLine error={addEvidence.error} />
          <Button type="submit" size="sm" variant="outline" disabled={!evidence.trim() || addEvidence.isPending}>
            {tr("Add evidence")}
          </Button>
        </form>
      ) : null}

      {canSplit ? (
        <form
          className="space-y-2"
          onSubmit={(e) => {
            e.preventDefault();
            if (toClient.trim()) propose.mutate();
          }}
        >
          <Label htmlFor={`split-${d.id}`}>{tr("Offer a split: amount back to the client")}</Label>
          <Input
            id={`split-${d.id}`}
            inputMode="decimal"
            dir="ltr"
            value={toClient}
            onChange={(e) => setToClient(e.target.value)}
            aria-describedby={`split-hint-${d.id}`}
          />
          <p id={`split-hint-${d.id}`} className="text-xs text-muted-foreground">
            {tr("The rest of the milestone goes to the provider.")}
          </p>
          <ErrorLine error={propose.error} />
          <Button type="submit" size="sm" variant="outline" disabled={!toClient.trim() || propose.isPending}>
            {tr("Send offer")}
          </Button>
        </form>
      ) : null}
    </Panel>
  );
}

function DisputeList() {
  const { tr } = useI18n();
  const query = useQuery({ queryKey: ["trust", "disputes"], queryFn: trustService.disputes });
  return (
    <AsyncState
      query={query}
      skeleton={<CardSkeleton rows={3} />}
      isEmpty={(page) => page.results.length === 0}
      empty={<EmptyState title={tr("No disputes")} body={tr("You have not opened or received a dispute.")} />}
    >
      {(page) => (
        <div className="space-y-4">
          {page.results.map((d) => (
            <DisputeCard key={d.id} d={d} />
          ))}
        </div>
      )}
    </AsyncState>
  );
}

export function PartyDisputesView({ persona }: { persona: OrgPersona }) {
  const { tr } = useI18n();
  return (
    <OrgShell
      persona={persona}
      title={tr("Disputes")}
      description={tr("Raising a dispute pauses payments and brings a neutral reviewer into the project.")}
    >
      {IS_MOCK_TRANSPORT ? (
        <EmptyState
          title={tr("Disputes need the live service")}
          body={tr("This page shows real disputes only. It has no demo data.")}
        />
      ) : (
        <div className="space-y-8">
          <OpenForm />
          <section className="space-y-3">
            <h2 className="font-semibold">{tr("Your disputes")}</h2>
            <DisputeList />
          </section>
        </div>
      )}
    </OrgShell>
  );
}
