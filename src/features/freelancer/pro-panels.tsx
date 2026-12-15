/**
 * Freelancer Pro purchase, the custom profile address and the first-proposal peer review
 * (Spec 10 tasks 10 and 11). Pro buttons appear only for prices the owner has saved; with the
 * feature off nothing here renders. The server checks every rule again.
 */
import { useState } from "react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";
import { Panel } from "@/design-system/primitives";
import {
  useAnswerReview,
  useProCancel,
  useProProfileUrl,
  useProSubscribe,
  useRequestReview,
  useReviewQueue,
} from "@/hooks/use-freelancer";
import { growthFor } from "@/i18n/growth";
import { useI18n } from "@/i18n/provider";
import { toApiError } from "@/services/api-client";
import type { Entitlements, MentorState } from "@/types/freelancer";

import { Section } from "./kit";
import { checkSlug, planActions, validReviewComment } from "./growth-logic";

export function ProActions({ pro }: { pro: Entitlements["pro"] }) {
  const { locale, formatMoney } = useI18n();
  const g = growthFor(locale);
  const subscribe = useProSubscribe();
  const cancel = useProCancel();
  const actions = planActions(pro);
  if (actions.subscribe.length === 0 && !actions.cancel) return null;
  const error = subscribe.error ?? cancel.error;
  return (
    <div className="space-y-2">
      <div className="flex flex-wrap gap-2">
        {pro.prices
          .filter((p) => actions.subscribe.includes(p.interval))
          .map((p) => (
            <Button
              key={p.interval}
              size="sm"
              disabled={subscribe.isPending}
              onClick={() => subscribe.mutate(p.interval)}
            >
              {subscribe.isPending ? g.subscribing : g.subscribe}:{" "}
              {p.interval === "annual" ? g.perYear : g.perMonth}{" "}
              <bdi>{formatMoney(Number(p.amount), p.currency)}</bdi>
            </Button>
          ))}
        {actions.cancel ? (
          <Button size="sm" variant="outline" disabled={cancel.isPending} onClick={() => cancel.mutate()}>
            {g.cancelPro}
          </Button>
        ) : null}
      </div>
      {actions.cancel ? <p className="text-xs text-muted-foreground">{g.cancelNote}</p> : null}
      {subscribe.isSuccess ? <p role="status" className="text-sm text-success">{g.subscribed}</p> : null}
      {cancel.isSuccess ? <p role="status" className="text-sm text-success">{g.cancelled}</p> : null}
      {error ? (
        <p role="alert" className="text-sm text-error">
          {toApiError(error).message || g.failed}
        </p>
      ) : null}
    </div>
  );
}

export function ProfileUrlForm() {
  const { locale } = useI18n();
  const g = growthFor(locale);
  const save = useProProfileUrl();
  const [slug, setSlug] = useState("");
  const verdict = slug ? checkSlug(slug) : "format";
  return (
    <form
      className="space-y-2"
      onSubmit={(e) => {
        e.preventDefault();
        if (verdict === "ok") save.mutate(slug.trim().toLowerCase());
      }}
    >
      <h4 className="text-sm font-semibold">{g.profileUrlTitle}</h4>
      <p className="text-xs text-muted-foreground">{g.profileUrlLead}</p>
      <div className="flex flex-wrap items-end gap-2">
        <div className="space-y-1.5">
          <Label htmlFor="pro-slug">{g.profileUrlLabel}</Label>
          <Input id="pro-slug" dir="ltr" value={slug} maxLength={40} onChange={(e) => setSlug(e.target.value)} />
        </div>
        <Button type="submit" size="sm" disabled={verdict !== "ok" || save.isPending}>
          {g.profileUrlSave}
        </Button>
      </div>
      {slug && verdict !== "ok" ? (
        <p className="text-xs text-destructive">{verdict === "reserved" ? g.slugReserved : g.slugFormat}</p>
      ) : null}
      {save.isSuccess ? (
        <p role="status" className="text-sm text-success">
          {g.slugSaved} <bdi dir="ltr">{save.data.slug}</bdi>
        </p>
      ) : null}
      {save.isError ? (
        <p role="alert" className="text-sm text-error">
          {toApiError(save.error).message || g.failed}
        </p>
      ) : null}
    </form>
  );
}

function Reviewer() {
  const { locale } = useI18n();
  const g = growthFor(locale);
  const queue = useReviewQueue(true);
  const answer = useAnswerReview();
  const [text, setText] = useState<Record<string, string>>({});
  const rows = queue.data?.results ?? [];
  return (
    <Section title={g.reviewerTitle}>
      {rows.length === 0 ? (
        <Panel className="text-sm text-muted-foreground">{g.reviewerNone}</Panel>
      ) : (
        rows.map((r) => (
          <Panel key={r.id} className="space-y-3">
            <p className="text-xs uppercase tracking-[0.08em] text-muted-foreground">{g.reviewerLetter}</p>
            <p className="whitespace-pre-line text-sm">
              <bdi dir="auto">{r.coverLetter}</bdi>
            </p>
            <Label htmlFor={`rev-${r.id}`}>{g.reviewerComment}</Label>
            <Textarea
              id={`rev-${r.id}`}
              rows={4}
              value={text[r.id] ?? ""}
              onChange={(e) => setText({ ...text, [r.id]: e.target.value })}
            />
            <Button
              size="sm"
              disabled={!validReviewComment(text[r.id] ?? "") || answer.isPending}
              onClick={() => answer.mutate({ id: r.id, comment: text[r.id] ?? "" })}
            >
              {g.reviewerSend}
            </Button>
          </Panel>
        ))
      )}
      {answer.isSuccess ? <p role="status" className="text-sm text-success">{g.reviewerSent}</p> : null}
      {answer.isError ? (
        <p role="alert" className="text-sm text-error">
          {toApiError(answer.error).message || g.failed}
        </p>
      ) : null}
    </Section>
  );
}

/** The launchpad block: my request and its comment, a way to ask, and the reviewer queue. */
export function MentorReview({
  mentor,
  firstProposalId,
}: {
  mentor: MentorState;
  firstProposalId: string | null;
}) {
  const { locale } = useI18n();
  const g = growthFor(locale);
  const ask = useRequestReview();
  return (
    <div className="space-y-6">
      <Section title={g.reviewTitle} description={g.reviewLead}>
        <Panel className="space-y-3 text-sm">
          {mentor.request ? (
            mentor.request.status === "done" ? (
              <>
                <Badge variant="secondary">{g.reviewDone}</Badge>
                <p className="whitespace-pre-line">
                  <bdi dir="auto">{mentor.request.comment}</bdi>
                </p>
              </>
            ) : (
              <p className="text-muted-foreground">{g.reviewOpen}</p>
            )
          ) : mentor.canRequest && firstProposalId ? (
            <Button size="sm" disabled={ask.isPending} onClick={() => ask.mutate(firstProposalId)}>
              {g.reviewAsk}
            </Button>
          ) : (
            <p className="text-muted-foreground">{g.reviewNone}</p>
          )}
          {ask.isSuccess ? <p role="status" className="text-success">{g.reviewSent}</p> : null}
          {ask.isError ? (
            <p role="alert" className="text-error">
              {toApiError(ask.error).message || g.failed}
            </p>
          ) : null}
        </Panel>
      </Section>
      {mentor.canReview ? <Reviewer /> : null}
    </div>
  );
}
