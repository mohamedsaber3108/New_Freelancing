/** Structured interview: AI questions, responses, notes, scorecard, decision. */
import { useNavigate } from "@tanstack/react-router";
import { useMemo, useState } from "react";

import { CardSkeleton, ErrorState } from "@/components/states/state-views";
import { Panel, Text } from "@/design-system/primitives";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Label } from "@/components/ui/label";
import { Slider } from "@/components/ui/slider";
import { Textarea } from "@/components/ui/textarea";
import { useInterviewKit } from "@/hooks/use-platform-data";
import { useEngagementStore } from "@/stores/engagement-store";
import type { InterviewDecision, MatchCandidate } from "@/types/engagement";

import { Bullets, StepGate } from "./journey-kit";

export function InterviewWorkspace({ candidateId }: { candidateId: string }) {
  const navigate = useNavigate();
  const { brief, shortlist, interviews, saveInterview, selectCandidate } = useEngagementStore();
  const candidate: MatchCandidate | undefined = shortlist.find((c) => c.id === candidateId);
  const existing = interviews[candidateId];

  const [responses, setResponses] = useState<Record<string, string>>(existing?.responses ?? {});
  const [scores, setScores] = useState<Record<string, number>>(existing?.scores ?? {});
  const [notes, setNotes] = useState(existing?.notes ?? "");
  const [decision, setDecision] = useState<InterviewDecision | null>(existing?.decision ?? null);
  const [saved, setSaved] = useState(false);

  const query = useInterviewKit(candidate ?? null, brief);

  const weighted = useMemo(() => {
    const kit = query.data;
    if (!kit) return 0;
    const total = kit.scorecard.reduce((sum, item) => sum + item.weight * ((scores[item.id] ?? 0) / 5), 0);
    return Math.round(total);
  }, [query.data, scores]);

  if (!candidate)
    return (
      <StepGate
        title="Shortlist this provider first"
        body="Interviews run against shortlisted candidates so notes and scorecards stay with the engagement."
        to="/discover/matches"
        cta="Back to matches"
      />
    );

  if (query.isPending) return <CardSkeleton rows={6} />;
  if (query.isError)
    return <ErrorState message="We could not prepare the interview." onRetry={() => query.refetch()} />;

  const kit = query.data;
  if (!kit) return null;

  const persist = (nextDecision: InterviewDecision | null) => {
    saveInterview({
      candidateId,
      responses,
      scores,
      notes,
      decision: nextDecision,
      updatedAt: new Date().toISOString(),
    });
    setSaved(true);
  };

  return (
    <div className="grid gap-6 lg:grid-cols-[minmax(0,1fr)_320px]">
      <div className="space-y-4">
        <Panel padding="lg" className="space-y-5">
          <Text token="label">AI-generated questions</Text>
          {kit.questions.map((question, index) => (
            <div key={question.id} className="space-y-2">
              <Label htmlFor={question.id}>
                {index + 1}. {question.question}
              </Label>
              <p className="text-xs text-muted-foreground">
                Intent: {question.intent} · Look for: {question.signal}
              </p>
              <Textarea
                id={question.id}
                rows={3}
                value={responses[question.id] ?? ""}
                placeholder="Capture their answer…"
                onChange={(event) =>
                  setResponses((prev) => ({ ...prev, [question.id]: event.target.value }))
                }
              />
            </div>
          ))}
        </Panel>

        <Panel padding="lg" className="space-y-3">
          <Label htmlFor="notes">Private notes</Label>
          <Textarea
            id="notes"
            rows={4}
            value={notes}
            onChange={(event) => setNotes(event.target.value)}
            placeholder="Impressions, follow-ups, references to check…"
          />
          <div>
            <Text token="label">Evidence to request</Text>
            <Bullets items={kit.suggestedEvidence} />
          </div>
        </Panel>
      </div>

      <div className="space-y-4">
        <Panel padding="lg" className="space-y-4">
          <div className="flex items-center justify-between">
            <Text token="label">Scorecard</Text>
            <Badge variant="secondary">{weighted}/100</Badge>
          </div>
          {kit.scorecard.map((item) => (
            <div key={item.id} className="space-y-2">
              <div className="flex items-center justify-between text-sm">
                <span>{item.criterion}</span>
                <span className="text-muted-foreground">
                  {scores[item.id] ?? 0}/5 · {item.weight}%
                </span>
              </div>
              <Slider
                value={[scores[item.id] ?? 0]}
                min={0}
                max={5}
                step={1}
                aria-label={item.criterion}
                onValueChange={([value]) =>
                  setScores((prev) => ({ ...prev, [item.id]: value ?? 0 }))
                }
              />
            </div>
          ))}
        </Panel>

        <Panel padding="lg" className="space-y-3">
          <Text token="label">Decision</Text>
          <div className="grid gap-2">
            {(["advance", "hold", "decline"] as InterviewDecision[]).map((option) => (
              <Button
                key={option}
                variant={decision === option ? "default" : "outline"}
                onClick={() => setDecision(option)}
                className="justify-start capitalize"
              >
                {option === "advance" ? "Advance to proposal" : option === "hold" ? "Hold" : "Decline"}
              </Button>
            ))}
          </div>
          <Button className="w-full" onClick={() => persist(decision)}>
            Save interview
          </Button>
          {saved ? (
            <p role="status" className="text-xs text-success">
              Interview saved to this engagement.
            </p>
          ) : null}
          {decision === "advance" ? (
            <Button
              variant="secondary"
              className="w-full"
              onClick={() => {
                persist("advance");
                selectCandidate(candidateId);
                void navigate({ to: "/discover/proposal" });
              }}
            >
              Request a proposal from {candidate.name}
            </Button>
          ) : null}
        </Panel>
      </div>
    </div>
  );
}
