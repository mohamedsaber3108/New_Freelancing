/** Project continuity: the client ends the contract, then invites a replacement from the
 * shortlist and approves the handover pack. The provider sees none of this. */
import { useState } from "react";

import { Button } from "@/components/ui/button";
import { Textarea } from "@/components/ui/textarea";
import { Panel } from "@/design-system/primitives";
import { useEngagementMutation, useHandover } from "@/hooks/use-engagement";
import { useShortlistRequests } from "@/hooks/use-recruiter";
import { useI18n } from "@/i18n/provider";
import { wsFor, type WsText } from "@/i18n/workspace";
import { engagementService, type HandoverPack } from "@/services/engagement";
import { useTr } from "@/i18n/provider";

function List({ title, items }: { title: string; items: string[] }) {
  const tr = useTr();
  if (!items.length) return null;
  return (
    <div>
      <h5 className="text-sm font-semibold">{tr(title)}</h5>
      <ul className="list-disc ps-5 text-sm">
        {items.map((i, n) => (
          <li key={`${i}-${n}`}>{i}</li>
        ))}
      </ul>
    </div>
  );
}

function Pack({ pack, w }: { pack: HandoverPack; w: WsText }) {
  const requests = useShortlistRequests();
  const match = requests.data?.results.find((r) => r.id === pack.matchRequestId);
  const invite = useEngagementMutation((providerId: string) =>
    engagementService.invite(pack.id, providerId),
  );
  const approve = useEngagementMutation(() => engagementService.approveHandover(pack.id));
  const c = pack.content;
  return (
    <Panel className="space-y-3">
      <h4 className="text-sm font-semibold">{w.handoverTitle}</h4>
      {c ? (
        <div className="space-y-2">
          <List title={w.handoverScope} items={c.scope} />
          <List title={w.handoverAccepted} items={c.acceptedMilestones.map((m) => `${m.name} (${m.amount} ${m.currency})`)} />
          <List title={w.handoverOpen} items={c.openMilestones.map((m) => `${m.name} (${m.state})`)} />
          <List title={w.handoverTasks} items={c.openTasks.map((t) => `${t.title} (${t.column})`)} />
          <List title={w.handoverDecisions} items={c.decisions.map((d) => `${d.title} (${d.status})`)} />
          <List title={w.handoverFiles} items={c.files.map((f) => f.name)} />
        </div>
      ) : null}
      <div className="space-y-2">
        <h5 className="text-sm font-semibold">{w.shortlistTitle}</h5>
        {!match || match.status !== "published" ? (
          <p className="text-sm text-muted-foreground">{w.shortlistWaiting}</p>
        ) : (
          <ul className="space-y-2">
            {match.shortlist.map((e) => (
              <li key={e.providerId} className="flex flex-wrap items-center justify-between gap-2 rounded-md border border-border p-2 text-sm">
                <span>
                  {e.name} <span className="text-xs text-muted-foreground">· {e.why}</span>
                </span>
                {!pack.approvedAt ? (
                  <Button
                    size="sm"
                    variant={pack.toProviderId === e.providerId ? "default" : "outline"}
                    disabled={invite.isPending}
                    onClick={() => invite.mutate(e.providerId)}
                  >
                    {w.inviteReplacement}
                  </Button>
                ) : null}
              </li>
            ))}
          </ul>
        )}
      </div>
      {!pack.approvedAt ? (
        <Button size="sm" disabled={!pack.toProviderId || approve.isPending} onClick={() => approve.mutate(undefined)}>
          {w.approveHandover}
        </Button>
      ) : (
        <p className="text-sm">
          {w.approvedAt}: {pack.approvedAt}
        </p>
      )}
      {invite.isError || approve.isError ? (
        <p role="alert" className="text-sm text-destructive">
          {w.failed}
        </p>
      ) : null}
    </Panel>
  );
}

export function ContinuityTab({
  projectId,
  canEnd,
  handoverId,
}: {
  projectId: string;
  canEnd: boolean;
  handoverId: string | null;
}) {
  const { locale } = useI18n();
  const w = wsFor(locale);
  const [reason, setReason] = useState("");
  const [packId, setPackId] = useState<string | undefined>(handoverId ?? undefined);
  const end = useEngagementMutation((r: string) => engagementService.endContract(projectId, r));
  const pack = useHandover(packId);
  if (!canEnd) return <p className="text-sm text-muted-foreground">{w.empty}</p>;
  return (
    <div className="space-y-4">
      {!packId ? (
        <Panel className="space-y-3">
          <h4 className="text-sm font-semibold">{w.endContract}</h4>
          <p className="text-sm text-muted-foreground">{w.endWarn}</p>
          <label className="block text-sm" htmlFor="end-reason">
            {w.endReason}
          </label>
          <Textarea id="end-reason" value={reason} rows={3} maxLength={500} onChange={(e) => setReason(e.target.value)} />
          <Button
            variant="destructive"
            disabled={reason.trim().length < 5 || end.isPending}
            onClick={() => end.mutate(reason.trim(), { onSuccess: (r) => setPackId(r.handover.id) })}
          >
            {end.isPending ? w.working : w.endContract}
          </Button>
          {end.isError ? (
            <p role="alert" className="text-sm text-destructive">
              {w.failed}
            </p>
          ) : null}
        </Panel>
      ) : null}
      {pack.data ? <Pack pack={pack.data} w={w} /> : null}
    </div>
  );
}
