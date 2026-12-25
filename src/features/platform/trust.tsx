/** Trust score, verification tracks and outcome reviews. */
import { Link } from "@tanstack/react-router";
import { BadgeCheck, ShieldCheck } from "lucide-react";
import { useState } from "react";

import { AsyncState, CardSkeleton, EmptyState } from "@/components/states/state-views";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";
import { Switch } from "@/components/ui/switch";
import { Panel, Text } from "@/design-system/primitives";
import { ConfirmAction, MetricBar, Section, StatusPill } from "@/features/org/kit";
import { PlatformSurface, type SurfacePersona } from "@/features/platform/surface";
import { useReviewSubjects, useSubmitReview, useTrustProfile } from "@/hooks/use-platform";
import { useI18n } from "@/i18n/provider";
import type { ReviewCriteria, TrustProfile } from "@/types/platform";
import { useTr } from "@/i18n/provider";

const BADGE_LABEL: Record<string, string> = {
  identity_verified: "Identity verified",
  business_verified: "Business verified",
  skill_tested: "Skill-tested",
  usam_verified_pro: "USAM Verified Pro",
  fast_responder: "Fast responder",
};

/** Spec 09: DSS shown only from the minimum sample ("New talent" before), plus badges. */
function TrustChips({ data }: { data: TrustProfile }) {
  const { tr } = useI18n();
  return (
    <div className="flex flex-wrap items-center gap-2 text-sm">
      {data.dss && !data.dss.visible ? <Badge variant="outline">{tr("New talent")}</Badge> : null}
      {(data.badges ?? []).map((b) => (
        <Badge key={`${b.kind}-${b.skill ?? ""}`} variant="secondary" className="gap-1">
          <BadgeCheck className="size-3.5" aria-hidden />
          {tr(BADGE_LABEL[b.kind] ?? b.kind)}
          {b.skill ? <bdi dir="auto">· {b.skill}</bdi> : null}
        </Badge>
      ))}
      <Link to="/help/delivery-success-score" className="text-primary underline-offset-4 hover:underline">
        {tr("How the score works")}
      </Link>
    </div>
  );
}

export function TrustCenterView({ persona }: { persona?: SurfacePersona }) {
  const tr = useTr();
  const trust = useTrustProfile();

  return (
    <PlatformSurface
      persona={persona}
      title={tr("Trust & verification")}
      description={tr("Your verification tracks, what they unlock and how your trust score is calculated.")}
    >
      <AsyncState query={trust} skeleton={<CardSkeleton rows={5} />}>
        {(data) => (
          <div className="space-y-8">
            <Panel className="space-y-3">
              <div className="flex flex-wrap items-center justify-between gap-3">
                <div>
                  <Text token="label">{tr("Trust score")}</Text>
                  <p className="text-4xl font-semibold tracking-[-0.02em]">{data.score}</p>
                </div>
                <Badge variant="secondary" className="gap-1">
                  <ShieldCheck className="size-3.5" aria-hidden />
                  {data.tier}
                </Badge>
              </div>
              <p className="text-sm text-muted-foreground">{data.explanation}</p>
              <TrustChips data={data} />
              <div className="grid gap-3 sm:grid-cols-2">
                {data.factors.map((factor) => (
                  <MetricBar
                    key={factor.label}
                    label={tr(factor.label)}
                    value={Number(factor.value.replace(/[^\d.]/g, "")) || 0}
                    hint={`${factor.value} · ${tr("weight")} ${factor.weight}`}
                  />
                ))}
              </div>
            </Panel>

            <Section title={tr("Verification tracks")}>
              <div className="grid gap-3 md:grid-cols-2">
                {data.tracks.map((track) => (
                  <Panel key={track.id} className="space-y-3">
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <p className="font-medium">{track.name}</p>
                      <StatusPill status={track.status} />
                    </div>
                    <p className="text-sm text-muted-foreground">{tr(track.description)}</p>
                    <ul className="space-y-1 text-sm">
                      {track.requirements.map((requirement) => (
                        <li key={requirement.label} className="flex items-center gap-2">
                          <BadgeCheck
                            className={
                              requirement.done ? "size-4 text-success" : "size-4 text-muted-foreground"
                            }
                            aria-hidden
                          />
                          <span className={requirement.done ? "" : "text-muted-foreground"}>
                            {tr(requirement.label)}
                          </span>
                        </li>
                      ))}
                    </ul>
                    {track.completedAt ? (
                      <p className="text-xs text-muted-foreground">{tr("Verified")}{" "}{track.completedAt}</p>
                    ) : (
                      <Button size="sm" variant="outline">
                        {track.status === "action_required" ? tr("Fix and resubmit") : tr("Start verification")}
                      </Button>
                    )}
                  </Panel>
                ))}
              </div>
            </Section>
          </div>
        )}
      </AsyncState>
    </PlatformSurface>
  );
}

// Spec 09: the five criteria the server accepts (apps/trust/reviews.py CRITERIA).
const CRITERIA: { id: ReviewCriteria; label: string }[] = [
  { id: "quality", label: "Quality of work" },
  { id: "communication", label: "Communication" },
  { id: "timeliness", label: "Timeliness" },
  { id: "value", label: "Value for money" },
  { id: "would_rehire", label: "Would work together again" },
];

export function ReviewsView({ persona }: { persona?: SurfacePersona }) {
  const { tr } = useI18n();
  const subjects = useReviewSubjects();
  const submit = useSubmitReview();
  const [activeId, setActiveId] = useState<string | null>(null);
  const [scores, setScores] = useState<Record<string, number>>({});
  const [publicNote, setPublicNote] = useState("");
  const [privateNote, setPrivateNote] = useState("");
  const [privateOn, setPrivateOn] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const overall =
    CRITERIA.reduce((total, criterion) => total + (scores[criterion.id] ?? 0), 0) / CRITERIA.length;

  return (
    <PlatformSurface
      persona={persona}
      title={tr("Reviews")}
      description={tr("Rate completed work on the things that actually predict a good rehire.")}
    >
      <AsyncState query={subjects} skeleton={<CardSkeleton rows={4} />}>
        {(data) =>
          data.results.length ? (
            <div className="space-y-6">
              <div className="grid gap-3 md:grid-cols-2">
                {data.results.map((subject) => (
                  <Panel key={subject.id} className="space-y-2">
                    <p className="font-medium">{subject.project}</p>
                    <p className="text-sm text-muted-foreground">
                      {subject.counterparty} · {tr(subject.role)}
                    </p>
                    <p className="text-xs text-muted-foreground">
                      {tr("Completed")}{" "}{subject.completedAt} · {subject.outcome}
                    </p>
                    <Button
                      size="sm"
                      variant={activeId === subject.id ? "default" : "outline"}
                      onClick={() => setActiveId(subject.id)}
                    >
                      {tr("Write review")}
                    </Button>
                  </Panel>
                ))}
              </div>

              {activeId ? (
                <Section title={tr("Your review")} description={tr("Scores are 1 to 5. Private feedback is never published.")}>
                  <Panel className="space-y-4">
                    {CRITERIA.map((criterion) => (
                      <div key={criterion.id} className="space-y-1">
                        <Label>{tr(criterion.label)}</Label>
                        <div className="flex gap-2">
                          {[1, 2, 3, 4, 5].map((value) => (
                            <Button
                              key={value}
                              type="button"
                              size="sm"
                              variant={scores[criterion.id] === value ? "default" : "outline"}
                              aria-pressed={scores[criterion.id] === value}
                              onClick={() => setScores((prev) => ({ ...prev, [criterion.id]: value }))}
                            >
                              {value}
                            </Button>
                          ))}
                        </div>
                      </div>
                    ))}

                    <div className="space-y-1">
                      <Label htmlFor="public-review">{tr("Public review")}</Label>
                      <Textarea
                        id="public-review"
                        rows={3}
                        value={publicNote}
                        onChange={(event) => setPublicNote(event.target.value)}
                        placeholder={tr("What went well, and what someone hiring next should know.")}
                      />
                    </div>

                    <label className="flex items-center justify-between gap-3 text-sm">
                      <span className="text-muted-foreground">{tr("Add private feedback for the platform only")}</span>
                      <Switch checked={privateOn} onCheckedChange={setPrivateOn} aria-label={tr("Private feedback")} />
                    </label>
                    {privateOn ? (
                      <Textarea
                        rows={3}
                        value={privateNote}
                        onChange={(event) => setPrivateNote(event.target.value)}
                        placeholder={tr("Only our trust team reads this.")}
                        aria-label={tr("Private feedback")}
                      />
                    ) : null}

                    <Panel variant="muted" padding="sm" className="text-sm">
                      {tr("Overall score")}{": "}<strong>{overall ? overall.toFixed(1) : "—"}</strong>
                    </Panel>

                    {error ? <p className="text-sm text-destructive">{error}</p> : null}
                    {submit.isSuccess ? (
                      <p className="text-sm font-medium text-success">
                        {submit.data?.status === "held"
                          ? tr("Review saved. The USAM team checks it before it can be shown.")
                          : tr(
                              "Review saved. It becomes public when the other side submits theirs, or 14 days after yours.",
                            )}
                      </p>
                    ) : null}
                    {submit.isError ? (
                      <div className="space-y-2">
                        <p className="text-sm text-destructive">{tr("We could not publish your review.")}</p>
                        <Button size="sm" variant="outline" onClick={() => submit.reset()}>
                          {tr("Try again")}
                        </Button>
                      </div>
                    ) : null}

                    <ConfirmAction
                      trigger={<Button disabled={submit.isPending}>{tr("Publish review")}</Button>}
                      title={tr("Publish this review")}
                      description={tr(
                        "Reviews are double-blind: neither side sees the other's review until both are in, or 14 days pass. Then it is public and cannot be edited.",
                      )}
                      details={[
                        { label: "Overall", value: overall ? overall.toFixed(1) : "—" },
                        { label: tr("Private feedback"), value: privateOn ? "Included" : "None" },
                      ]}
                      acknowledgement={tr("I confirm this review is honest and based on real work.")}
                      confirmLabel={tr("Publish")}
                      pending={submit.isPending}
                      onConfirm={() => {
                        if (CRITERIA.some((criterion) => !scores[criterion.id])) {
                          setError(tr("Score every criterion before publishing."));
                          return;
                        }
                        setError(null);
                        submit.mutate({
                          projectId: activeId,
                          criteria: scores,
                          body: publicNote,
                          privateFeedback: privateOn ? privateNote : "",
                        });
                      }}
                    />
                  </Panel>
                </Section>
              ) : null}
            </div>
          ) : (
            <EmptyState title={tr("Nothing to review yet")} body={tr("Reviews open once work is accepted.")} />
          )
        }
      </AsyncState>
    </PlatformSurface>
  );
}
