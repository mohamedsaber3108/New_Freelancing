import { Check, X } from "lucide-react";

import { AsyncState, GridSkeleton } from "@/components/states/state-views";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Panel } from "@/design-system/primitives";
import { useProviderInvites, useRespondToInvite } from "@/hooks/use-recruiter";
import { useI18n } from "@/i18n/provider";
import type { ProviderInvite } from "@/services/recruiter";

import { formatTimeLeft } from "../discovery/shortlist-status";

function InviteRow({ invite }: { invite: ProviderInvite }) {
  const { tr, locale } = useI18n();
  const respond = useRespondToInvite();
  const open = invite.status === "invited" && invite.requestStatus === "collecting";
  const left = formatTimeLeft(invite.slaDeadline, Date.now(), locale);
  const answer = (interested: boolean) =>
    respond.mutate({ requestId: invite.requestId, interested });

  return (
    <li className="space-y-2 rounded-lg border border-border p-3">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <p className="font-medium">{invite.providerName}</p>
        {invite.status === "interested" ? <Badge>{tr("You confirmed")}</Badge> : null}
        {invite.status === "declined" ? <Badge variant="outline">{tr("You declined")}</Badge> : null}
        {invite.status === "expired" ? <Badge variant="outline">{tr("Closed")}</Badge> : null}
      </div>
      <div className="flex flex-wrap gap-1.5">
        {invite.skills.map((skill) => (
          <Badge key={skill} variant="outline">
            {skill}
          </Badge>
        ))}
      </div>
      {open && left ? (
        <p className="text-xs text-muted-foreground">
          {tr("Time left")}: {left}
        </p>
      ) : null}
      {open ? (
        <div className="flex flex-wrap gap-2">
          <Button size="sm" disabled={respond.isPending} onClick={() => answer(true)}>
            <Check className="size-4" aria-hidden />
            {tr("I am interested")}
          </Button>
          <Button size="sm" variant="outline" disabled={respond.isPending} onClick={() => answer(false)}>
            <X className="size-4" aria-hidden />
            {tr("Not available")}
          </Button>
        </div>
      ) : null}
      {respond.isError ? (
        <p role="alert" className="text-sm text-error">
          {tr("Your answer could not be saved. This request may have closed.")}
        </p>
      ) : null}
    </li>
  );
}

/** Provider side: invitations to confirm availability for a client's shortlist. */
export function ProviderInvitesPanel() {
  const query = useProviderInvites();
  const { tr } = useI18n();
  return (
    <section className="space-y-3" aria-labelledby="provider-invites-title">
      <h2 id="provider-invites-title" className="text-sm font-semibold">
        {tr("Invitations to confirm")}
      </h2>
      <AsyncState
        query={query}
        skeleton={<GridSkeleton count={1} />}
        isEmpty={(data) => data.results.length === 0}
        empty={
          <Panel variant="muted" className="text-sm text-muted-foreground">
            {tr("No invitations right now. When a client asks for a shortlist and you fit, it shows here.")}
          </Panel>
        }
      >
        {(data) => (
          <Panel className="p-4">
            <ul className="space-y-3">
              {data.results.map((invite) => (
                <InviteRow key={`${invite.requestId}-${invite.providerId}`} invite={invite} />
              ))}
            </ul>
          </Panel>
        )}
      </AsyncState>
    </section>
  );
}
