/** Activity log, risk flags with the progress digest, and money. Read-only views. */
import { useState } from "react";

import { AsyncState, CardSkeleton, EmptyState } from "@/components/states/state-views";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Panel } from "@/design-system/primitives";
import { useProjectActivity, useDigest, useRisks } from "@/hooks/use-engagement";
import { useI18n } from "@/i18n/provider";
import { wsFor, type WsText } from "@/i18n/workspace";
import type { Workspace } from "@/services/engagement";
import { useTr } from "@/i18n/provider";

export function ActivityTab({ projectId }: { projectId: string }) {
  const { locale, formatDate } = useI18n();
  const w = wsFor(locale);
  const q = useProjectActivity(projectId);
  const actor = (a: "client" | "provider" | "system") =>
    a === "client" ? w.actorClient : a === "provider" ? w.actorProvider : w.actorSystem;
  return (
    <AsyncState
      query={q}
      skeleton={<CardSkeleton rows={4} />}
      isEmpty={(d) => d.results.length === 0}
      empty={<EmptyState title={w.tabActivity} body={w.empty} />}
    >
      {(d) => (
        <ol className="space-y-2">
          {d.results.map((r) => (
            <li key={r.id} className="flex flex-wrap items-baseline justify-between gap-2 rounded-md border border-border p-3 text-sm">
              <span>{locale === "ar" ? r.textAr : r.textEn}</span>
              <span className="text-xs text-muted-foreground">
                {actor(r.actor)} · {formatDate(r.at)}
              </span>
            </li>
          ))}
        </ol>
      )}
    </AsyncState>
  );
}

function DigestList({ title, items }: { title: string; items: string[] }) {
  const tr = useTr();
  if (!items.length) return null;
  return (
    <div>
      <h5 className="text-sm font-semibold">{tr(title)}</h5>
      <ul className="list-disc ps-5 text-sm">
        {items.map((i) => (
          <li key={i}>{i}</li>
        ))}
      </ul>
    </div>
  );
}

function Digest({ projectId, w }: { projectId: string; w: WsText }) {
  const [days, setDays] = useState<1 | 7>(7);
  const q = useDigest(projectId, days);
  return (
    <Panel className="space-y-3">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h4 className="text-sm font-semibold">{w.digest}</h4>
        <div className="flex gap-2">
          <Button size="sm" variant={days === 7 ? "default" : "outline"} aria-pressed={days === 7} onClick={() => setDays(7)}>
            {w.digestWeek}
          </Button>
          <Button size="sm" variant={days === 1 ? "default" : "outline"} aria-pressed={days === 1} onClick={() => setDays(1)}>
            {w.digestDay}
          </Button>
        </div>
      </div>
      <AsyncState query={q} skeleton={<CardSkeleton rows={2} />}>
        {(d) =>
          d.events === 0 ? (
            <p className="text-sm text-muted-foreground">{w.digestEmpty}</p>
          ) : (
            <div className="space-y-3">
              <p className="text-sm font-medium">{d.headline}</p>
              <DigestList title={w.digestNeedsAction} items={d.needs_your_action} />
              <DigestList title={w.digestRisks} items={d.risks} />
              <DigestList title={w.digestDone} items={d.done} />
              <DigestList title={w.digestInProgress} items={d.in_progress} />
            </div>
          )
        }
      </AsyncState>
    </Panel>
  );
}

export function RisksTab({ projectId }: { projectId: string }) {
  const { tr, locale } = useI18n();
  const w = wsFor(locale);
  const q = useRisks(projectId);
  return (
    <div className="space-y-4">
      <section aria-labelledby="risks-heading" className="space-y-2">
        <h4 id="risks-heading" className="text-sm font-semibold">
          {w.risks}
        </h4>
        <AsyncState
          query={q}
          skeleton={<CardSkeleton rows={2} />}
          isEmpty={(d) => d.results.length === 0}
          empty={<p className="text-sm text-muted-foreground">{w.noRisks}</p>}
        >
          {(d) => (
            <ul className="space-y-2">
              {d.results.map((r) => (
                <li key={r.id} className="rounded-md border border-border p-3 text-sm">
                  <div className="flex flex-wrap items-center gap-2">
                    <Badge variant={r.severity === "high" ? "destructive" : "outline"}>{tr(r.severity)}</Badge>
                    <span className="font-medium">{tr(r.title)}</span>
                  </div>
                  <p className="text-xs text-muted-foreground">{r.impact}</p>
                </li>
              ))}
            </ul>
          )}
        </AsyncState>
      </section>
      <Digest projectId={projectId} w={w} />
    </div>
  );
}

export function MoneyTab({ ws }: { ws: Workspace }) {
  const { tr, locale } = useI18n();
  const w = wsFor(locale);
  return (
    <div className="space-y-3">
      <Panel className="grid gap-3 sm:grid-cols-2">
        <p className="text-sm">
          {w.budget}: <strong>{ws.money.budget} {ws.money.currency}</strong>
        </p>
        <p className="text-sm">
          {w.paid}: <strong>{ws.money.paid} {ws.money.currency}</strong>
        </p>
      </Panel>
      <Panel>
        <ul className="divide-y divide-border text-sm">
          {ws.finance.milestones.map((m) => (
            <li key={m.label} className="flex justify-between py-2">
              <span>{tr(m.label)}</span>
              <span className="text-muted-foreground">
                {m.amount} · {m.status}
              </span>
            </li>
          ))}
        </ul>
      </Panel>
    </div>
  );
}
