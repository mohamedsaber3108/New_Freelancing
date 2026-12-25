import { MoneyAmount } from "@/design-system/money-amount";
import { createFileRoute } from "@tanstack/react-router";
import { useState } from "react";
import { Send, Sparkles } from "lucide-react";

import { meta } from "@/components/marketing/page-kit";
import { AsyncState, GridSkeleton } from "@/components/states/state-views";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";
import { Panel } from "@/design-system/primitives";
import {
  AIPanel,
  Bullets,
  ConfirmAction,
  FreelancerShell,
  KeyValue,
  Section,
  StatusPill,
  money,
} from "@/features/freelancer/kit";
import { useI18n } from "@/i18n/provider";
import { proposalActionText, proposalStatusText } from "@/i18n/proposals";
import { useGenerateProposal, useProposals, useSendProposal, useWithdrawProposal } from "@/hooks/use-freelancer";
import type { ProposalDoc } from "@/types/freelancer";
import { useTr } from "@/i18n/provider";

export const Route = createFileRoute("/freelancer/proposals")({
  head: () =>
    meta(
      "Proposals — USAM freelancer",
      "Build proposals with scope, approach, timeline, price, evidence and terms, with an AI assistant drafting the first version.",
    ),
  component: ProposalsPage,
});

function ProposalsPage() {
  const { tr, locale } = useI18n();
  const proposals = useProposals();
  const generate = useGenerateProposal();
  const [brief, setBrief] = useState("");
  const [tone, setTone] = useState("Direct and outcome-led");
  const [selected, setSelected] = useState<ProposalDoc | null>(null);
  const send = useSendProposal();
  const withdraw = useWithdrawProposal();

  const picked = generate.data ?? selected;
  // Status always comes from the server list, never from local state.
  const draft = (picked && proposals.data?.results.find((item) => item.id === picked.id)) || picked;

  return (
    <FreelancerShell title={tr("Proposals")} description={tr("Every proposal is scope, evidence and price — not a cover letter.")}>
      <div className="grid gap-6 xl:grid-cols-[22rem_minmax(0,1fr)]">
        <div className="space-y-4">
          <Section title={tr("Your proposals")}>
            <AsyncState
              query={proposals}
              skeleton={<GridSkeleton count={3} />}
              isEmpty={(data) => data.results.length === 0}
            >
              {(data) => (
                <div className="space-y-3">
                  {data.results.map((proposal) => (
                    <button
                      key={proposal.id}
                      type="button"
                      onClick={() => {
                        generate.reset();
                        send.reset();
                        withdraw.reset();
                        setSelected(proposal);
                      }}
                      className="w-full rounded-xl border border-border bg-card p-4 text-start transition hover:border-primary/50"
                    >
                      <div className="flex items-start justify-between gap-2">
                        <p className="text-sm font-medium">{proposal.opportunityTitle}</p>
                        <StatusPill status={proposal.status} />
                      </div>
                      <p className="mt-1 text-xs text-muted-foreground">
                        {proposal.client}
                        {proposal.currency ? (
                          <>
                            {" · "}
                            <bdi><MoneyAmount amount={proposal.value} currency={proposal.currency} maximumFractionDigits={0} /></bdi>
                          </>
                        ) : null}
                      </p>
                      <p className="mt-1 text-xs">{tr(proposalStatusText(locale, proposal.status))}</p>
                    </button>
                  ))}
                </div>
              )}
            </AsyncState>
          </Section>

          <AIPanel title={tr("AI proposal assistant")}>
            <form
              className="space-y-3"
              onSubmit={(event) => {
                event.preventDefault();
                setSelected(null);
                generate.mutate({ opportunityId: brief.slice(0, 40), tone });
              }}
            >
              <div className="space-y-1.5">
                <Label htmlFor="brief">{tr("What is the client trying to achieve?")}</Label>
                <Textarea
                  id="brief"
                  rows={4}
                  value={brief}
                  onChange={(event) => setBrief(event.target.value)}
                  placeholder={tr("They need a checkout redesign that lifts conversion before Q4.")}
                />
              </div>
              <div className="space-y-1.5">
                <Label htmlFor="tone">{tr("Tone")}</Label>
                <Input id="tone" value={tone} onChange={(event) => setTone(event.target.value)} />
              </div>
              <Button type="submit" size="sm" disabled={generate.isPending || brief.trim().length < 8}>
                <Sparkles className="size-4" aria-hidden />
                {generate.isPending ? tr("Drafting…") : tr("Draft proposal")}
              </Button>
              {brief.trim().length > 0 && brief.trim().length < 8 ? (
                <p className="text-sm text-error">{tr("Tell the assistant a little more — at least a sentence.")}</p>
              ) : null}
              {generate.isError ? (
                <p className="text-sm text-error">
                  {tr("Drafting failed.")}{" "}
                  <Button type="button" variant="link" className="h-auto p-0 align-baseline text-inherit underline" onClick={() => generate.reset()}>
                    {tr("Try again")}
                  </Button>
                </p>
              ) : null}
            </form>
          </AIPanel>
        </div>

        <div>
          {draft ? (
            <ProposalBuilder
              proposal={draft}
              locale={locale}
              sendPending={send.isPending}
              withdrawPending={withdraw.isPending}
              sendError={send.isError}
              withdrawError={withdraw.isError}
              justSent={send.isSuccess && send.data?.id === draft.id}
              justWithdrawn={withdraw.isSuccess && withdraw.data?.id === draft.id}
              onSend={() => {
                withdraw.reset();
                send.mutate(draft.id);
              }}
              onWithdraw={() => {
                send.reset();
                withdraw.mutate(draft.id);
              }}
            />
          ) : (
            <Panel className="grid min-h-64 place-items-center text-center text-sm text-muted-foreground">
              {tr("Choose a proposal on the left, or let the assistant draft a new one.")}
            </Panel>
          )}
        </div>
      </div>
    </FreelancerShell>
  );
}

function ProposalBuilder({
  proposal,
  locale,
  sendPending,
  withdrawPending,
  sendError,
  withdrawError,
  justSent,
  justWithdrawn,
  onSend,
  onWithdraw,
}: {
  proposal: ProposalDoc;
  locale: "en" | "ar";
  sendPending: boolean;
  withdrawPending: boolean;
  sendError: boolean;
  withdrawError: boolean;
  justSent: boolean;
  justWithdrawn: boolean;
  onSend: () => void;
  onWithdraw: () => void;
}) {
  const tr = useTr();
  const text = proposalActionText[locale];
  const isDraft = proposal.status === "draft";
  const canWithdraw =
    proposal.status === "draft" || proposal.status === "sent" || proposal.status === "shortlisted";
  const sent = proposal.status !== "draft";
  const total = proposal.price.reduce((sum, line) => sum + line.amount, 0);
  return (
    <div className="space-y-5">
      <Panel className="space-y-2">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h2 className="text-lg font-semibold">{proposal.opportunityTitle}</h2>
          <StatusPill status={proposal.status} />
        </div>
        <KeyValue
          items={[
            { label: "Client", value: proposal.client },
            { label: "Value", value: <MoneyAmount amount={total || proposal.value} currency={proposal.currency} maximumFractionDigits={0} /> },
            { label: "Sent", value: proposal.sentAt ?? "Not sent yet" },
            { label: "Proposal", value: proposal.id },
          ]}
        />
      </Panel>

      <div className="grid gap-5 lg:grid-cols-2">
        <Panel className="space-y-3">
          <h3 className="text-sm font-semibold">{tr("Scope")}</h3>
          <Bullets items={proposal.scope} />
        </Panel>
        <Panel className="space-y-3">
          <h3 className="text-sm font-semibold">{tr("Approach")}</h3>
          <Bullets items={proposal.approach} />
        </Panel>
      </div>

      <Panel className="space-y-3">
        <h3 className="text-sm font-semibold">{tr("Timeline")}</h3>
        <div className="grid gap-3 sm:grid-cols-3">
          {proposal.timeline.map((phase) => (
            <div key={phase.phase} className="rounded-lg border border-border p-3">
              <p className="text-sm font-medium">{phase.phase}</p>
              <p className="text-xs text-muted-foreground">{phase.duration}</p>
              <p className="mt-1 text-sm">{phase.output}</p>
            </div>
          ))}
        </div>
      </Panel>

      <Panel className="space-y-3">
        <h3 className="text-sm font-semibold">{tr("Price")}</h3>
        <ul className="divide-y divide-border text-sm">
          {proposal.price.map((line) => (
            <li key={line.line} className="flex justify-between py-2">
              <span>{line.line}</span>
              <span className="font-medium"><MoneyAmount amount={line.amount} currency={proposal.currency} maximumFractionDigits={0} /></span>
            </li>
          ))}
          <li className="flex justify-between py-2 text-base font-semibold">
            <span>{tr("Total")}</span>
            <span><MoneyAmount amount={total} currency={proposal.currency} maximumFractionDigits={0} /></span>
          </li>
        </ul>
      </Panel>

      <div className="grid gap-5 lg:grid-cols-3">
        <Panel className="space-y-3">
          <h3 className="text-sm font-semibold">{tr("Evidence")}</h3>
          <Bullets items={proposal.evidence} />
        </Panel>
        <Panel className="space-y-3">
          <h3 className="text-sm font-semibold">{tr("Case studies")}</h3>
          <Bullets items={proposal.caseStudies} />
        </Panel>
        <Panel className="space-y-3">
          <h3 className="text-sm font-semibold">{tr("Terms")}</h3>
          <Bullets items={proposal.terms} />
        </Panel>
      </div>

      {proposal.aiNotes.length ? (
        <AIPanel title={tr("Assistant notes")}>
          <Bullets items={proposal.aiNotes} />
        </AIPanel>
      ) : null}

      <div className="flex flex-wrap items-center gap-3">
        <ConfirmAction
          trigger={
            <Button disabled={!isDraft || sendPending || withdrawPending}>
              <Send className="size-4" aria-hidden />
              {sendPending ? text.sending : sent ? tr("Sent to client") : tr("Send to client")}
            </Button>
          }
          title={tr("Send this proposal")}
          description={tr("The client sees this document exactly as written, including price and terms. It cannot be unsent.")}
          details={[
            { label: "Client", value: proposal.client },
            { label: "Total", value: <MoneyAmount amount={total} currency={proposal.currency} maximumFractionDigits={0} /> },
            { label: "Phases", value: `${proposal.timeline.length}` },
          ]}
          acknowledgement={tr("I have reviewed the scope, price and terms and want the client to receive this proposal.")}
          confirmLabel={tr("Send proposal")}
          onConfirm={onSend}
          pending={sendPending}
        />
        {canWithdraw ? (
          <Button variant="outline" disabled={sendPending || withdrawPending} onClick={onWithdraw}>
            {withdrawPending ? text.withdrawing : text.withdraw}
          </Button>
        ) : null}
        {justSent && proposal.status === "sent" ? <p className="text-sm text-success">{text.sent}</p> : null}
        {justWithdrawn && proposal.status === "withdrawn" ? (
          <p className="text-sm text-success">{text.withdrawn}</p>
        ) : null}
        {sendError ? (
          <p role="alert" className="text-sm text-error">
            {text.sendFailed}
          </p>
        ) : null}
        {withdrawError ? (
          <p role="alert" className="text-sm text-error">
            {text.withdrawFailed}
          </p>
        ) : null}
      </div>
    </div>
  );
}
