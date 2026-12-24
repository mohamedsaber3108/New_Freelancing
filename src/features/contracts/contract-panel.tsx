/**
 * The legal contract of Spec 08: clauses, signatures, click-to-sign, printable pages, version
 * changes and the step to funding. Sits beside the older contract summary on the same page.
 */
import { useNavigate } from "@tanstack/react-router";
import { useState } from "react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Panel } from "@/design-system/primitives";
import { RehirePanel } from "@/features/buying/rehire-panel";
import { useContractDiff, useEngagementMutation, useLegalContract } from "@/hooks/use-engagement";
import { useI18n } from "@/i18n/provider";
import { wsFor, type WsText } from "@/i18n/workspace";
import { engagementService, type ContractStatus, type LegalContract } from "@/services/engagement";
import { useEngagementStore } from "@/stores/engagement-store";
import type { ApiError } from "@/types";

const STATUS_KEY: Record<ContractStatus, keyof WsText> = {
  draft: "statusDraft2",
  pending_signatures: "statusPending",
  active: "statusActive",
  completed: "statusCompleted",
  terminated: "statusTerminated",
  superseded: "statusSuperseded",
};

function VersionDiff({ id, w }: { id: string; w: WsText }) {
  const { locale } = useI18n();
  const diff = useContractDiff(id, true);
  if (!diff.data) return null;
  const d = diff.data;
  return (
    <Panel className="space-y-2">
      <h4 className="text-sm font-semibold">
        {w.diff} (v{d.from} → v{d.to})
      </h4>
      <p className="text-sm">
        {w.price}: {w.diffBefore} {d.value.before} → {w.diffAfter} {d.value.after}
      </p>
      <ul className="space-y-1 text-sm">
        {d.clauses.map((c) => {
          const after = c.after ?? c.before;
          return (
            <li key={c.code}>
              <span className="font-medium">{locale === "ar" ? after?.title_ar : after?.title_en}</span>
            </li>
          );
        })}
      </ul>
    </Panel>
  );
}

function SignedList({ c, w }: { c: LegalContract; w: WsText }) {
  const { tr, formatDate } = useI18n();
  const roles = ["client", "provider"] as const;
  return (
    <ul className="space-y-1 text-sm">
      {roles.map((role) => {
        const sig = c.signatures.find((s) => s.role === role);
        const label = role === "client" ? w.assigneeClient : w.assigneeProvider;
        return (
          <li key={role}>
            {tr(label)}: {sig ? `${w.signed} · ${formatDate(sig.signedAt)}` : w.notSigned}
          </li>
        );
      })}
    </ul>
  );
}

function ContractBody({ c }: { c: LegalContract }) {
  const { tr, locale } = useI18n();
  const w = wsFor(locale);
  const navigate = useNavigate();
  const setCheckout = useEngagementStore((s) => s.setCheckout);
  const send = useEngagementMutation(() => engagementService.sendForSignature(c.id));
  const sign = useEngagementMutation(() => engagementService.sign(c.id));
  const [fundFailed, setFundFailed] = useState(false);
  const signed = c.signatures.some((s) => s.role === c.myRole);
  const refused = (sign.error as ApiError | null)?.code === "conflict" && c.legalReviewRequired;

  const fund = async () => {
    setFundFailed(false);
    try {
      const r = await engagementService.fund(c.id);
      setCheckout(r.checkout);
      void navigate({ to: "/checkout" });
    } catch {
      setFundFailed(true);
    }
  };

  return (
    <section aria-labelledby="legal-contract-heading" className="space-y-4">
      <div className="flex flex-wrap items-center gap-2">
        <h3 id="legal-contract-heading" className="text-base font-semibold">
          {w.contractTitle}: {tr(c.title)}
        </h3>
        <Badge variant="outline">
          {w.version} {c.version}
        </Badge>
        <Badge>{w[STATUS_KEY[c.status]]}</Badge>
      </div>

      {c.legalReviewRequired ? (
        <p role="alert" className="rounded-md border border-warning/50 bg-warning/10 p-3 text-sm">
          {w.legalBanner}
        </p>
      ) : null}

      <Panel className="space-y-3">
        <h4 className="text-sm font-semibold">{w.clauses}</h4>
        <ol className="space-y-3">
          {c.clauses.map((cl) => (
            <li key={cl.code}>
              <p className="text-sm font-medium">{locale === "ar" ? cl.title_ar : cl.title_en}</p>
              <p className="text-sm text-muted-foreground" dir={locale === "ar" ? "rtl" : "ltr"}>
                {locale === "ar" ? cl.body_ar : cl.body_en}
              </p>
            </li>
          ))}
        </ol>
      </Panel>

      {c.parentId ? <VersionDiff id={c.id} w={w} /> : null}

      <Panel className="space-y-3">
        <SignedList c={c} w={w} />
        {c.sha256 ? (
          <p className="text-xs text-muted-foreground">
            {w.contentHash}: <code className="break-all">{c.sha256}</code>
          </p>
        ) : null}
        <div className="flex flex-wrap gap-2">
          {c.status === "draft" && c.myRole ? (
            <Button disabled={send.isPending} onClick={() => send.mutate(undefined)}>
              {send.isPending ? w.working : w.sendForSignature}
            </Button>
          ) : null}
          {c.status === "pending_signatures" && c.myRole && !signed ? (
            <Button disabled={sign.isPending} onClick={() => sign.mutate(undefined)}>
              {sign.isPending ? w.working : w.sign}
            </Button>
          ) : null}
          {c.status === "active" && c.myRole === "client" && c.billingMode === "fixed" ? (
            <Button onClick={() => void fund()}>{w.fund}</Button>
          ) : null}
          <Button asChild variant="outline">
            <a href={engagementService.documentPath(c.id, "en")} target="_blank" rel="noopener noreferrer">
              {w.printEn}
            </a>
          </Button>
          <Button asChild variant="outline">
            <a href={engagementService.documentPath(c.id, "ar")} target="_blank" rel="noopener noreferrer">
              {w.printAr}
            </a>
          </Button>
        </div>
        {c.status === "pending_signatures" && !signed ? (
          <p className="text-xs text-muted-foreground">{w.signHint}</p>
        ) : null}
        {c.status === "active" && c.billingMode === "fixed" ? (
          <p className="text-xs text-muted-foreground">{w.fundHint}</p>
        ) : null}
        <p className="text-xs text-muted-foreground">{w.pdfNotice}</p>
        {refused ? (
          <p role="alert" className="text-sm text-destructive">
            {w.signRefusedClauses}
          </p>
        ) : null}
        {send.isError || (sign.isError && !refused) || fundFailed ? (
          <p role="alert" className="text-sm text-destructive">
            {w.failed}
          </p>
        ) : null}
      </Panel>
    </section>
  );
}

/** Renders nothing when this contract has no legal record (older mock data): no empty box. */
export function ContractPanel({ contractId }: { contractId: string }) {
  const { locale } = useI18n();
  const w = wsFor(locale);
  const query = useLegalContract(contractId);
  if (query.isPending) return <p className="text-sm text-muted-foreground">{w.loading}</p>;
  if (query.isError) {
    const code = (query.error as unknown as ApiError).code;
    if (code === "not_found" || code === "forbidden") return null;
    return (
      <p role="alert" className="text-sm text-destructive">
        {w.loadFailed}{" "}
        <Button size="sm" variant="outline" onClick={() => void query.refetch()}>
          {w.retry}
        </Button>
      </p>
    );
  }
  return (
    <div className="space-y-4">
      <ContractBody c={query.data} />
      <RehirePanel
        contractId={contractId}
        myRole={query.data.myRole}
        completedProject={query.data.completedProject}
      />
    </div>
  );
}
