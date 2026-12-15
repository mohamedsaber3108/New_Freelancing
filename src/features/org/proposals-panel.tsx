/** Proposals a client received on one request: compare, shortlist, accept, decline (Spec 08). */
import { Link } from "@tanstack/react-router";
import { useState } from "react";

import { AsyncState, CardSkeleton, EmptyState } from "@/components/states/state-views";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Textarea } from "@/components/ui/textarea";
import { Panel } from "@/design-system/primitives";
import { useClientProposals, useEngagementMutation } from "@/hooks/use-engagement";
import { useI18n } from "@/i18n/provider";
import { wsFor, type WsText } from "@/i18n/workspace";
import { engagementService, type ClientProposal, type ProposalStatus } from "@/services/engagement";

const STATUS_KEY: Record<ProposalStatus, keyof WsText> = {
  draft: "statusDraft",
  sent: "statusSent",
  shortlisted: "statusShortlisted",
  accepted: "statusAccepted",
  rejected: "statusRejected",
  not_selected: "statusNotSelected",
  expired: "statusExpired",
  withdrawn: "statusWithdrawn",
};

const LIVE: ProposalStatus[] = ["sent", "shortlisted"];

/** What the decline button sends: the proposal id and the client's reason (may be empty). */
export const declineProposal = (a: { id: string; reason: string }) => engagementService.decline(a.id, a.reason);

function ProposalCard({ p, w }: { p: ClientProposal; w: WsText }) {
  const { formatDate } = useI18n();
  const [mode, setMode] = useState<"idle" | "accept" | "decline">("idle");
  const [reason, setReason] = useState("");
  const [contractId, setContractId] = useState<string | null>(null);
  const shortlist = useEngagementMutation(engagementService.shortlist);
  const decline = useEngagementMutation(declineProposal);
  const accept = useEngagementMutation(engagementService.accept);
  const busy = shortlist.isPending || decline.isPending || accept.isPending;
  const failed = shortlist.isError || decline.isError || accept.isError;

  return (
    <Panel className="space-y-3">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <p className="text-sm font-semibold">{p.freelancerName || "—"}</p>
          <p className="text-xs text-muted-foreground">
            {p.price ? `${p.price} ${p.currency}` : "—"} · {p.timeline || "—"}
          </p>
        </div>
        <Badge variant={p.status === "accepted" ? "default" : "outline"}>{w[STATUS_KEY[p.status]]}</Badge>
      </div>
      <p className="whitespace-pre-line text-sm text-muted-foreground">{p.coverLetter}</p>
      {p.expiresAt && LIVE.includes(p.status) ? (
        <p className="text-xs text-muted-foreground">
          {w.expires}: {formatDate(p.expiresAt)}
        </p>
      ) : null}
      {p.decisionReason ? <p className="text-xs text-muted-foreground">{p.decisionReason}</p> : null}

      {contractId ? (
        <p role="status" className="text-sm">
          {w.acceptedDone}{" "}
          <Link to="/contracts/$contractId" params={{ contractId }} className="underline">
            {w.openContract}
          </Link>
        </p>
      ) : null}

      {LIVE.includes(p.status) && !contractId ? (
        <div className="space-y-2">
          <div className="flex flex-wrap gap-2">
            {p.status === "sent" ? (
              <Button size="sm" variant="outline" disabled={busy} onClick={() => shortlist.mutate(p.id)}>
                {w.shortlist}
              </Button>
            ) : null}
            <Button size="sm" disabled={busy} onClick={() => setMode(mode === "accept" ? "idle" : "accept")}>
              {w.accept}
            </Button>
            <Button size="sm" variant="outline" disabled={busy} onClick={() => setMode(mode === "decline" ? "idle" : "decline")}>
              {w.decline}
            </Button>
          </div>
          {mode === "accept" ? (
            <div className="space-y-2 rounded-md border border-border p-3">
              <p className="text-sm">{w.confirmAccept}</p>
              <Button
                size="sm"
                disabled={busy}
                onClick={() =>
                  accept.mutate(p.id, {
                    onSuccess: (r) => {
                      setContractId(r.contract.id);
                      setMode("idle");
                    },
                  })
                }
              >
                {busy ? w.working : w.accept}
              </Button>
            </div>
          ) : null}
          {mode === "decline" ? (
            <div className="space-y-2 rounded-md border border-border p-3">
              <label className="block text-sm" htmlFor={`reason-${p.id}`}>
                {w.declineReason}
              </label>
              <Textarea id={`reason-${p.id}`} value={reason} maxLength={500} onChange={(e) => setReason(e.target.value)} />
              <Button
                size="sm"
                variant="destructive"
                disabled={busy}
                onClick={() =>
                  decline.mutate({ id: p.id, reason }, { onSuccess: () => setMode("idle") })
                }
              >
                {busy ? w.working : w.confirmDecline}
              </Button>
            </div>
          ) : null}
          {failed ? (
            <p role="alert" className="text-xs text-destructive">
              {w.failed}
            </p>
          ) : null}
        </div>
      ) : null}
    </Panel>
  );
}

function CompareTable({ rows, w }: { rows: ClientProposal[]; w: WsText }) {
  return (
    <div className="overflow-x-auto">
      <table className="w-full text-start text-sm">
        <caption className="sr-only">{w.compare}</caption>
        <thead>
          <tr className="border-b border-border text-xs text-muted-foreground">
            <th scope="col" className="py-2 text-start font-medium">{w.from}</th>
            <th scope="col" className="py-2 text-start font-medium">{w.price}</th>
            <th scope="col" className="py-2 text-start font-medium">{w.timeline}</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((p) => (
            <tr key={p.id} className="border-b border-border last:border-0">
              <th scope="row" className="py-2 text-start font-medium">{p.freelancerName || "—"}</th>
              <td className="py-2">{p.price ? `${p.price} ${p.currency}` : "—"}</td>
              <td className="py-2">{p.timeline || "—"}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

export function ProposalsPanel({ requestId }: { requestId: string }) {
  const { locale } = useI18n();
  const w = wsFor(locale);
  const query = useClientProposals();
  return (
    <section aria-labelledby="proposals-heading" className="space-y-3">
      <h3 id="proposals-heading" className="text-base font-semibold">
        {w.proposalsTitle}
      </h3>
      <AsyncState
        query={query}
        skeleton={<CardSkeleton rows={2} />}
        isEmpty={(d) => !d.results.some((p) => p.requestId === requestId)}
        empty={<EmptyState title={w.proposalsTitle} body={w.proposalsEmpty} />}
      >
        {(data) => {
          const rows = data.results.filter((p) => p.requestId === requestId);
          const live = rows.filter((p) => LIVE.includes(p.status));
          return (
            <div className="space-y-3">
              {live.length > 1 ? (
                <Panel>
                  <CompareTable rows={live} w={w} />
                </Panel>
              ) : null}
              {rows.map((p) => (
                <ProposalCard key={p.id} p={p} w={w} />
              ))}
            </div>
          );
        }}
      </AsyncState>
    </section>
  );
}
