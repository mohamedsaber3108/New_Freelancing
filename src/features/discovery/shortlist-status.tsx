import { useEffect, useState } from "react";
import { Clock, Users } from "lucide-react";

import { AsyncState, GridSkeleton } from "@/components/states/state-views";
import { Badge } from "@/components/ui/badge";
import { Panel } from "@/design-system/primitives";
import { useShortlistRequests } from "@/hooks/use-recruiter";
import { useI18n } from "@/i18n/provider";
import type { ShortlistRequest, WidenSuggestion } from "@/services/recruiter";

const MIN_CONFIRMED = 3;

/** Time left until the deadline, formatted for the active locale ("in 5 hr."). */
export function formatTimeLeft(deadline: string | null, now: number, locale: string): string | null {
  if (!deadline) return null;
  const ms = new Date(deadline).getTime() - now;
  if (Number.isNaN(ms)) return null;
  const rtf = new Intl.RelativeTimeFormat(locale, { numeric: "always", style: "short" });
  const minutes = Math.max(0, Math.ceil(ms / 60_000));
  if (minutes >= 60) return rtf.format(Math.floor(minutes / 60), "hour");
  return rtf.format(minutes, "minute");
}

function useNow(everyMs = 30_000) {
  const [now, setNow] = useState(() => Date.now());
  useEffect(() => {
    const id = window.setInterval(() => setNow(Date.now()), everyMs);
    return () => window.clearInterval(id);
  }, [everyMs]);
  return now;
}

function suggestionLabel(code: WidenSuggestion, tr: (s: string) => string) {
  if (code === "raise_budget") return tr("Raise the budget");
  if (code === "fewer_required_skills") return tr("Ask for fewer required skills");
  return tr("Allow more time");
}

function ShortlistCard({ request }: { request: ShortlistRequest }) {
  const { tr, locale } = useI18n();
  const now = useNow();
  const left = formatTimeLeft(request.slaDeadline, now, locale);

  if (request.status !== "published") {
    return (
      <Panel className="space-y-3" aria-live="polite">
        <div className="flex flex-wrap items-center gap-2">
          <h3 className="text-base font-semibold">{tr("Shortlist in progress")}</h3>
          <Badge variant="secondary">{tr("Collecting confirmations")}</Badge>
        </div>
        <p className="text-sm text-muted-foreground">
          {tr("We asked providers to confirm they are available. The shortlist is published at the deadline, or sooner once enough providers confirm.")}
        </p>
        <dl className="flex flex-wrap gap-x-8 gap-y-2 text-sm">
          <div>
            <dt className="text-xs text-muted-foreground">{tr("Providers invited")}</dt>
            <dd className="font-medium">{request.invited}</dd>
          </div>
          <div>
            <dt className="text-xs text-muted-foreground">{tr("Confirmed so far")}</dt>
            <dd className="font-medium">{request.confirmed}</dd>
          </div>
          {left ? (
            <div>
              <dt className="flex items-center gap-1 text-xs text-muted-foreground">
                <Clock className="size-3" aria-hidden />
                {tr("Time left")}
              </dt>
              <dd className="font-medium">{left}</dd>
            </div>
          ) : null}
        </dl>
      </Panel>
    );
  }

  const few = request.shortlist.length < MIN_CONFIRMED;
  return (
    <Panel className="space-y-4">
      <div className="flex flex-wrap items-center gap-2">
        <h3 className="text-base font-semibold">{tr("Shortlist ready")}</h3>
        <Badge variant="secondary">
          <Users className="me-1 size-3" aria-hidden />
          {request.shortlist.length}
        </Badge>
      </div>
      {few ? (
        <div className="space-y-2 rounded-lg border border-border bg-muted/60 p-3 text-sm">
          <p>{tr("Fewer than 3 providers confirmed before the deadline.")}</p>
          {request.widenSuggestions.length > 0 ? (
            <>
              <p className="text-muted-foreground">{tr("To get more confirmations, you can:")}</p>
              <ul className="list-disc ps-5">
                {request.widenSuggestions.map((code) => (
                  <li key={code}>{suggestionLabel(code, tr)}</li>
                ))}
              </ul>
            </>
          ) : null}
        </div>
      ) : null}
      {request.shortlist.length > 0 ? (
        <ol className="space-y-3">
          {request.shortlist.map((entry) => (
            <li key={entry.providerId} className="rounded-lg border border-border p-3">
              <div className="flex items-start justify-between gap-3">
                <p className="font-medium">{entry.name}</p>
                <p className="text-sm text-primary">{Math.round(entry.score)}%</p>
              </div>
              {entry.why ? <p className="mt-1 text-sm text-muted-foreground">{entry.why}</p> : null}
              {entry.earliestStart ? (
                <p className="mt-1 text-xs text-muted-foreground">
                  {tr("Earliest start")}: {entry.earliestStart}
                </p>
              ) : null}
            </li>
          ))}
        </ol>
      ) : null}
    </Panel>
  );
}

/** Client side: shortlist requests the client started, with the deadline countdown. */
export function ShortlistPanel() {
  const query = useShortlistRequests();
  const { tr } = useI18n();
  return (
    <AsyncState
      query={query}
      skeleton={<GridSkeleton count={1} />}
      isEmpty={(data) => data.results.length === 0}
      empty={
        <Panel variant="muted" className="text-sm text-muted-foreground">
          {tr("No shortlist requests yet. When you ask for a shortlist it appears here.")}
        </Panel>
      }
    >
      {(data) => (
        <div className="space-y-4">
          {data.results.map((request) => (
            <ShortlistCard key={request.id} request={request} />
          ))}
        </div>
      )}
    </AsyncState>
  );
}
