/** AI discovery intake, extraction confirmation, solution router, architect. */
import { Link } from "@tanstack/react-router";
import {
  ArrowRight,
  Bot,
  FileText,
  Image as ImageIcon,
  Link2,
  Mic,
  Paperclip,
  Send,
  Sparkles,
  Trash2,
  User,
} from "lucide-react";
import { useEffect, useRef, useState } from "react";

import { AiRefined } from "@/components/ai/ai-refined";
import { CardSkeleton, ErrorState } from "@/components/states/state-views";
import { Panel, SectionHeading, Text } from "@/design-system/primitives";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Progress } from "@/components/ui/progress";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { Tabs, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { Textarea } from "@/components/ui/textarea";
import { useI18n } from "@/i18n/provider";
import { useAnalyzeBrief, useBlueprint, useRoutingOptions } from "@/hooks/use-platform-data";
import { useEngagementStore } from "@/stores/engagement-store";
import {
  briefConfidenceLabel,
  budgetText,
  confidenceLabel,
  type BriefPriority,
  type ExtractedBrief,
  type IntakeChannel,
  type RoutePathId,
  type RoutingOption,
} from "@/types/engagement";

import { Bullets, KeyValue, money } from "./journey-kit";
import { useTr } from "@/i18n/provider";

const CHANNELS: { id: IntakeChannel; label: string; icon: typeof Bot; hint: string }[] = [
  { id: "text", label: "Describe", icon: Sparkles, hint: "Tell us what you need to get done." },
  { id: "brief", label: "Paste brief", icon: FileText, hint: "Paste an existing brief, RFP or ticket." },
  { id: "url", label: "Paste URL", icon: Link2, hint: "Link a site, doc or repo we should read." },
  { id: "file", label: "Upload file", icon: Paperclip, hint: "Attach requirements, specs or contracts." },
  { id: "image", label: "Upload image", icon: ImageIcon, hint: "Screenshots, whiteboards or designs." },
  { id: "voice", label: "Voice", icon: Mic, hint: "Speak it out — we transcribe and summarise." },
];

/** The follow-up questions and assumptions of a model-refined brief. Nothing when it has none. */
function RefinedQuestions({ brief }: { brief: ExtractedBrief }) {
  const { tr } = useI18n();
  const questions = brief.clarifications ?? [];
  const assumptions = brief.aiAssumptions ?? [];
  if (!questions.length && !assumptions.length) return null;
  return (
    <div className="space-y-2 rounded-xl border border-border bg-muted/40 px-4 py-3 text-sm">
      {questions.length ? (
        <div>
          <Text as="h3" token="label">
            {tr("Questions that would sharpen your brief")}
          </Text>
          <ul className="mt-1 list-disc space-y-1 ps-5">
            {questions.map((q) => (
              <li key={q}>{q}</li>
            ))}
          </ul>
        </div>
      ) : null}
      {assumptions.length ? (
        <div>
          <Text as="h3" token="label">
            {tr("What we assumed")}
          </Text>
          <ul className="mt-1 list-disc space-y-1 ps-5 text-muted-foreground">
            {assumptions.map((a) => (
              <li key={a}>{a}</li>
            ))}
          </ul>
        </div>
      ) : null}
    </div>
  );
}

/* ------------------------------- intake ---------------------------------- */

export function DiscoveryIntake() {
  const tr = useTr();
  const [channel, setChannel] = useState<IntakeChannel>("text");
  const seed = useEngagementStore((state) => state.seed);
  const [value, setValue] = useState(seed);
  const [recording, setRecording] = useState(false);
  const fileRef = useRef<HTMLInputElement>(null);
  const imageRef = useRef<HTMLInputElement>(null);

  const { turns, attachments, addTurn, addAttachment, removeAttachment, setBrief, brief } =
    useEngagementStore();
  const analyze = useAnalyzeBrief();
  // A model refinement of the brief, when one was queued. The brief above stays the baseline.
  const [aiRun, setAiRun] = useState<{ id: string; baseline: ExtractedBrief } | null>(null);

  const active = CHANNELS.find((c) => c.id === channel) ?? CHANNELS[0]!;

  const setSeed = useEngagementStore((state) => state.setSeed);
  const setClaimKey = useEngagementStore((state) => state.setClaimKey);

  const submit = (raw: string = value) => {
    const text = raw.trim();
    if (!text) return;
    addTurn({ id: `u_${Date.now()}`, role: "user", content: text, at: new Date().toISOString() });
    setValue("");
    analyze.mutate(
      { text, attachments: attachments.length },
      {
        onSuccess: (result) => {
          addTurn(result.turn);
          setBrief(result.brief);
          setAiRun(result.ai?.runId ? { id: result.ai.runId, baseline: result.brief } : null);
          // Logged out: the server kept the session; keep its key so sign-up can claim it.
          if (result.session?.claimKey) setClaimKey(result.session.claimKey);
        },
      },
    );
  };

  // Text typed in the home hero starts the session right away (Spec 11 req 1.1).
  const started = useRef(false);
  useEffect(() => {
    if (started.current || !seed.trim() || turns.length) return;
    started.current = true;
    setSeed("");
    submit(seed);
    // eslint-disable-next-line react-hooks/exhaustive-deps -- run once, on arrival with a seed
  }, []);

  const attach = (kind: IntakeChannel, file: File | null) => {
    if (!file) return;
    addAttachment({
      id: `att_${Date.now()}`,
      channel: kind,
      label: file.name,
      detail: `${Math.max(1, Math.round(file.size / 1024))} KB — queued for AI reading`,
    });
  };

  const toggleVoice = () => {
    if (recording) {
      setRecording(false);
      setValue(
        (prev) =>
          `${prev} ${"We need to reduce churn in our subscription product within the next quarter."}`.trim(),
      );
      return;
    }
    setRecording(true);
  };

  return (
    <Panel padding="lg" className="space-y-5">
      <div className="flex items-start gap-3">
        <span className="grid size-9 shrink-0 place-items-center rounded-full bg-primary/10 text-primary">
          <Bot className="size-4" aria-hidden />
        </span>
        <div>
          <Text as="h2" token="h4">
            {tr("What are you trying to get done?")}
          </Text>
          <Text className="text-sm text-muted-foreground">
            {tr("Describe the problem or the outcome. We handle the rest — no job post required.")}
          </Text>
        </div>
      </div>

      {turns.length ? (
        <ol className="space-y-3" aria-label={tr("Discovery conversation")}>
          {turns.map((turn) => (
            <li
              key={turn.id}
              className={
                turn.role === "user"
                  ? "flex justify-end gap-2"
                  : "flex justify-start gap-2"
              }
            >
              <div
                className={
                  turn.role === "user"
                    ? "max-w-[80%] rounded-xl bg-primary px-4 py-2.5 text-sm text-primary-foreground"
                    : "max-w-[80%] rounded-xl border border-border bg-muted/40 px-4 py-2.5 text-sm"
                }
              >
                <span className="sr-only">{turn.role === "user" ? tr("You") : tr("AI assistant")}: </span>
                {turn.content}
                {turn.suggestions?.length ? (
                  <div className="mt-2 flex flex-wrap gap-2">
                    {turn.suggestions.map((suggestion) => (
                      <Button
                        key={suggestion}
                        size="sm"
                        variant="outline"
                        onClick={() => setValue(suggestion)}
                      >
                        {suggestion}
                      </Button>
                    ))}
                  </div>
                ) : null}
              </div>
              <span className="mt-1 text-muted-foreground">
                {turn.role === "user" ? (
                  <User className="size-4" aria-hidden />
                ) : (
                  <Bot className="size-4" aria-hidden />
                )}
              </span>
            </li>
          ))}
        </ol>
      ) : null}

      {aiRun ? (
        <AiRefined<ExtractedBrief>
          runId={aiRun.id}
          baseline={null}
          render={(refined) => <RefinedQuestions brief={refined} />}
          onChoose={(choice, refined) =>
            setBrief(choice === "ai" && refined ? refined : aiRun.baseline)
          }
        />
      ) : null}

      {analyze.isPending ? <CardSkeleton rows={2} /> : null}
      {analyze.isError ? (
        <ErrorState
          message="We could not read that yet."
          onRetry={() => analyze.reset()}
        />
      ) : null}

      <Tabs value={channel} onValueChange={(next) => setChannel(next as IntakeChannel)}>
        <TabsList className="flex w-full flex-wrap justify-start">
          {CHANNELS.map((item) => (
            // No TabsContent exists for these tabs (the form below changes with the channel), so Radix's
            // aria-controls would point at an element that is not in the page.
            <TabsTrigger key={item.id} value={item.id} aria-controls={undefined} className="gap-1.5">
              <item.icon className="size-3.5" aria-hidden />
              {tr(item.label)}
            </TabsTrigger>
          ))}
        </TabsList>
      </Tabs>

      <div className="space-y-3">
        <Label htmlFor="intake">{tr(active.hint)}</Label>
        {channel === "url" ? (
          <Input
            id="intake"
            value={value}
            onChange={(event) => setValue(event.target.value)}
            placeholder="https://…"
            inputMode="url"
          />
        ) : (
          <Textarea
            id="intake"
            value={value}
            onChange={(event) => setValue(event.target.value)}
            rows={channel === "brief" ? 8 : 4}
            placeholder={
              channel === "voice"
                ? tr("Press record and speak — the transcript lands here.")
                : tr("e.g. Our activation rate dropped after the new onboarding shipped and we need it back above 40% this quarter.")
            }
          />
        )}

        <div className="flex flex-wrap items-center gap-2">
          {channel === "file" ? (
            <>
              <input
                ref={fileRef}
                type="file"
                className="sr-only"
                onChange={(event) => attach("file", event.target.files?.[0] ?? null)}
              />
              <Button variant="outline" onClick={() => fileRef.current?.click()}>
                <Paperclip className="size-4" aria-hidden />{" "}{tr("Choose file")}
              </Button>
            </>
          ) : null}
          {channel === "image" ? (
            <>
              <input
                ref={imageRef}
                type="file"
                accept="image/*"
                className="sr-only"
                onChange={(event) => attach("image", event.target.files?.[0] ?? null)}
              />
              <Button variant="outline" onClick={() => imageRef.current?.click()}>
                <ImageIcon className="size-4" aria-hidden />{" "}{tr("Choose image")}
              </Button>
            </>
          ) : null}
          {channel === "voice" ? (
            <Button variant={recording ? "destructive" : "outline"} onClick={toggleVoice}>
              <Mic className="size-4" aria-hidden />
              {recording ? tr("Stop and transcribe") : tr("Record")}
            </Button>
          ) : null}
          <Button onClick={() => submit()} disabled={!value.trim() || analyze.isPending} className="ms-auto">
            <Send className="size-4 rtl:-scale-x-100" aria-hidden />
            {brief ? tr("Re-analyse") : tr("Analyse with AI")}
          </Button>
        </div>

        {attachments.length ? (
          <ul className="space-y-2">
            {attachments.map((attachment) => (
              <li
                key={attachment.id}
                className="flex items-center justify-between gap-3 rounded-lg border border-border px-3 py-2 text-sm"
              >
                <span>
                  <span className="font-medium">{tr(attachment.label)}</span>{" "}
                  <span className="text-muted-foreground">— {attachment.detail}</span>
                </span>
                <Button
                  size="icon"
                  variant="ghost"
                  aria-label={`${tr("Remove")} ${attachment.label}`}
                  onClick={() => removeAttachment(attachment.id)}
                >
                  <Trash2 className="size-4" aria-hidden />
                </Button>
              </li>
            ))}
          </ul>
        ) : null}
      </div>
    </Panel>
  );
}

/* --------------------------- extraction confirm --------------------------- */

const PRIORITIES: { value: BriefPriority; label: string }[] = [
  { value: "speed", label: "Speed" },
  { value: "cost", label: "Cost" },
  { value: "quality", label: "Quality" },
  { value: "risk", label: "Risk control" },
];

export function BriefConfirmation() {
  const { tr, formatNumber } = useI18n();
  const { brief, setBrief, confirmBrief, briefConfirmed } = useEngagementStore();
  const [editing, setEditing] = useState(false);
  const [draft, setDraft] = useState<ExtractedBrief | null>(null);

  if (!brief) return null;
  const current = editing && draft ? draft : brief;

  const update = <K extends keyof ExtractedBrief>(key: K, value: ExtractedBrief[K]) =>
    setDraft({ ...current, [key]: value });

  const list = (value: string) =>
    value
      .split("\n")
      .map((line) => line.trim())
      .filter(Boolean);

  return (
    <Panel padding="lg" className="space-y-6">
      <SectionHeading
        eyebrow={tr("Confirmation")}
        title={tr("Here's what we understood.")}
        description={tr("Everything below is editable. We only route once you confirm it's right.")}
        action={
          editing ? (
            <div className="flex gap-2">
              <Button
                variant="ghost"
                onClick={() => {
                  setEditing(false);
                  setDraft(null);
                }}
              >
                {tr("Cancel")}
              </Button>
              <Button
                onClick={() => {
                  if (draft) setBrief(draft);
                  setEditing(false);
                  setDraft(null);
                }}
              >
                {tr("Save changes")}
              </Button>
            </div>
          ) : (
            <Button
              variant="outline"
              onClick={() => {
                setDraft(brief);
                setEditing(true);
              }}
            >
              {tr("Edit understanding")}
            </Button>
          )
        }
      />

      <div className="space-y-1">
        <div className="flex items-center justify-between text-xs text-muted-foreground">
          <span>{tr("AI confidence")}</span>
          <span>{tr(briefConfidenceLabel(brief.confidence))}</span>
        </div>
        <Progress
          value={brief.confidence}
          aria-label={`${tr("AI confidence")}: ${tr(briefConfidenceLabel(brief.confidence))}`}
        />
      </div>

      {editing ? (
        <div className="grid gap-4 md:grid-cols-2">
          <div className="space-y-1.5 md:col-span-2">
            <Label htmlFor="goal">{tr("Goal")}</Label>
            <Textarea id="goal" value={current.goal} rows={2} onChange={(e) => update("goal", e.target.value)} />
          </div>
          <div className="space-y-1.5 md:col-span-2">
            <Label htmlFor="scope">{tr("Scope")}</Label>
            <Textarea id="scope" value={current.scope} rows={3} onChange={(e) => update("scope", e.target.value)} />
          </div>
          <div className="space-y-1.5">
            <Label htmlFor="industry">{tr("Industry")}</Label>
            <Input id="industry" value={current.industry} onChange={(e) => update("industry", e.target.value)} />
          </div>
          <div className="space-y-1.5">
            <Label htmlFor="timeline">{tr("Timeline")}</Label>
            <Input id="timeline" value={current.timeline} onChange={(e) => update("timeline", e.target.value)} />
          </div>
          <div className="space-y-1.5">
            <Label htmlFor="skills">{tr("Skills (one per line")}{")"}</Label>
            <Textarea
              id="skills"
              rows={4}
              value={current.skills.join("\n")}
              onChange={(e) => update("skills", list(e.target.value))}
            />
          </div>
          <div className="space-y-1.5">
            <Label htmlFor="constraints">{tr("Constraints (one per line")}{")"}</Label>
            <Textarea
              id="constraints"
              rows={4}
              value={current.constraints.join("\n")}
              onChange={(e) => update("constraints", list(e.target.value))}
            />
          </div>
          <div className="space-y-1.5">
            <Label htmlFor="dependencies">{tr("Dependencies (one per line")}{")"}</Label>
            <Textarea
              id="dependencies"
              rows={4}
              value={current.dependencies.join("\n")}
              onChange={(e) => update("dependencies", list(e.target.value))}
            />
          </div>
          <div className="space-y-1.5">
            <Label htmlFor="outcome">{tr("Expected outcome")}</Label>
            <Textarea
              id="outcome"
              rows={4}
              value={current.expectedOutcome}
              onChange={(e) => update("expectedOutcome", e.target.value)}
            />
          </div>
          <div className="space-y-1.5">
            <Label htmlFor="budget-min">{tr("Budget from")}{" ("}{current.currency})</Label>
            <Input
              id="budget-min"
              type="number"
              value={current.budgetMin}
              onChange={(e) => update("budgetMin", Number(e.target.value))}
            />
          </div>
          <div className="space-y-1.5">
            <Label htmlFor="budget-max">{tr("Budget to")}{" ("}{current.currency})</Label>
            <Input
              id="budget-max"
              type="number"
              value={current.budgetMax}
              onChange={(e) => update("budgetMax", Number(e.target.value))}
            />
          </div>
          <div className="space-y-1.5">
            <Label htmlFor="priority">{tr("Priority")}</Label>
            <Select value={current.priority} onValueChange={(v) => update("priority", v as BriefPriority)}>
              <SelectTrigger id="priority">
                <SelectValue />
              </SelectTrigger>
              <SelectContent>
                {PRIORITIES.map((option) => (
                  <SelectItem key={option.value} value={option.value}>
                    {tr(option.label)}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
          </div>
        </div>
      ) : (
        <div className="grid gap-5 md:grid-cols-2">
          <KeyValue label={tr("Goal")} value={brief.goal} />
          <KeyValue label={tr("Expected outcome")} value={brief.expectedOutcome} />
          <KeyValue label={tr("Scope")} value={brief.scope} />
          <KeyValue label={tr("Industry")} value={brief.industry} />
          <KeyValue label={tr("Timeline")} value={brief.timeline} />
          <KeyValue
            label={tr("Budget")}
            value={
              brief.budgetKnown === false || brief.budgetMax <= 0
                ? tr("Not specified yet")
                : <bdi>{budgetText(brief, (n) => formatNumber(Math.round(n)), tr)}</bdi>
            }
          />
          <KeyValue
            label={tr("Priority")}
            value={PRIORITIES.find((p) => p.value === brief.priority)?.label ?? brief.priority}
          />
          <KeyValue
            label={tr("Skills")}
            value={
              <div className="flex flex-wrap gap-1.5">
                {brief.skills.map((skill) => (
                  <Badge key={skill} variant="secondary">
                    {tr(skill)}
                  </Badge>
                ))}
              </div>
            }
          />
          <KeyValue label={tr("Constraints")} value={<Bullets items={brief.constraints} />} />
          <KeyValue label={tr("Dependencies")} value={<Bullets items={brief.dependencies} />} />
        </div>
      )}

      <div className="rounded-lg border border-dashed border-border p-4">
        <Text token="label">{tr("Still open")}</Text>
        <Bullets items={brief.clarifications} />
      </div>

      <div className="flex flex-wrap items-center gap-3">
        <Button onClick={() => confirmBrief(true)} disabled={briefConfirmed || editing}>
          {briefConfirmed ? tr("Confirmed") : tr("This is right — show my options")}
        </Button>
        {briefConfirmed ? (
          <Button variant="ghost" onClick={() => confirmBrief(false)}>
            {tr("Change something")}
          </Button>
        ) : null}
      </div>
    </Panel>
  );
}

/* ------------------------------ solution router --------------------------- */

export function SolutionRouter() {
  const { tr } = useI18n();
  const { brief, path, setPath } = useEngagementStore();
  const query = useRoutingOptions(brief);

  if (query.isPending) return <CardSkeleton rows={4} />;
  if (query.isError)
    return <ErrorState message="We could not build your options." onRetry={() => query.refetch()} />;

  const options = query.data?.results ?? [];

  return (
    <div className="space-y-4">
      <SectionHeading
        eyebrow={tr("Solution router")}
        title={tr("How this should be delivered")}
        description={tr("Ranked by fit against your goal, budget, timeline and risk appetite — with the reasoning shown.")}
      />
      <div className="grid gap-4 lg:grid-cols-2">
        {options.map((option) => {
          const selected = path === option.id;
          return (
            <Panel
              key={option.id}
              variant={selected ? "brand" : option.recommended ? "solid" : "muted"}
              padding="lg"
              className="space-y-4"
            >
              <div className="flex items-start justify-between gap-3">
                <div>
                  <div className="flex items-center gap-2">
                    <Text as="h3" token="h4">
                      {tr(option.title)}
                    </Text>
                    {option.recommended ? <Badge>{tr("Recommended")}</Badge> : null}
                  </div>
                  <Text className="text-sm text-muted-foreground">{option.summary}</Text>
                </div>
                <div className="text-end">
                  <p className="text-xl font-semibold">{tr(confidenceLabel(option))}</p>
                  <p className="text-xs text-muted-foreground">{tr("Estimated confidence")}</p>
                </div>
              </div>
              <div className="grid gap-3 sm:grid-cols-2">
                <PriceBandValue option={option} />
              </div>
              <div>
                <Text token="label">{tr("Why this fits")}</Text>
                <Bullets items={option.why} tone="positive" />
              </div>
              <div>
                <Text token="label">{tr("Trade-offs")}</Text>
                <Bullets items={option.tradeoffs} />
              </div>
              <p className="text-xs text-muted-foreground">{tr("Best when")}{": "}{option.bestWhen}</p>
              <Button
                variant={selected ? "secondary" : "default"}
                onClick={() => setPath(option.id as RoutePathId)}
              >
                {selected ? tr("Selected") : tr("Choose this path")}
              </Button>
            </Panel>
          );
        })}
      </div>
    </div>
  );
}

/* ----------------------------- solution architect ------------------------- */

export function SolutionArchitect() {
  const tr = useTr();
  const { brief, path, blueprint, setBlueprint } = useEngagementStore();
  const query = useBlueprint(brief, path);

  if (!path) return null;
  if (query.isPending) return <CardSkeleton rows={5} />;
  if (query.isError)
    return <ErrorState message="We could not design the solution." onRetry={() => query.refetch()} />;

  const design = query.data;
  if (!design) return null;
  const saved = blueprint?.id === design.id;

  return (
    <div className="space-y-4">
      <SectionHeading
        eyebrow={tr("Solution architect")}
        title={tr(design.title)}
        description={design.summary}
      />
      <div className="grid gap-4 lg:grid-cols-3">
        <Panel padding="lg" className="space-y-4 lg:col-span-2">
          <div>
            <Text token="label">{tr("Scope")}</Text>
            <Bullets items={design.scope} tone="positive" />
          </div>
          <div>
            <Text token="label">{tr("Not included")}</Text>
            <Bullets items={design.outOfScope} />
          </div>
          <div>
            <Text token="label">{tr("Deliverables")}</Text>
            <Bullets items={design.deliverables} tone="positive" />
          </div>
          <div>
            <Text token="label">{tr("Milestones")}</Text>
            <ol className="space-y-3">
              {design.milestones.map((milestone, index) => (
                <li key={milestone.id} className="rounded-lg border border-border p-3">
                  <div className="flex items-center justify-between gap-3">
                    <p className="text-sm font-medium">
                      {index + 1}. {milestone.name}
                    </p>
                    <p className="text-xs text-muted-foreground">
                      {milestone.weeks}w · {milestone.payoutPct}{"% "}{tr("of payment")}
                    </p>
                  </div>
                  <p className="mt-1 text-xs text-muted-foreground">{milestone.acceptance}</p>
                </li>
              ))}
            </ol>
          </div>
          <div>
            <Text token="label">{tr("Acceptance criteria")}</Text>
            <Bullets items={design.acceptanceCriteria} tone="positive" />
          </div>
        </Panel>

        <div className="space-y-4">
          <Panel padding="lg" className="space-y-3">
            <KeyValue label={tr("Timeline")} value={`${design.weeks} weeks`} />
            <KeyValue
              label={tr("Budget range")}
              value={`${money(design.budget.low, design.budget.currency)} – ${money(design.budget.high, design.budget.currency)}`}
            />
            <KeyValue label={tr("Team size")} value={`${design.teamSize} people`} />
            <div>
              <Text token="label">{tr("Roles")}</Text>
              <ul className="mt-1 space-y-1.5 text-sm text-muted-foreground">
                {design.roles.map((role) => (
                  <li key={role.role}>
                    {role.role} — {role.seniority}, {role.allocation}
                  </li>
                ))}
              </ul>
            </div>
          </Panel>
          <Panel padding="lg" className="space-y-3">
            <Text token="label">{tr("Risks")}</Text>
            <ul className="space-y-2 text-sm">
              {design.risks.map((risk) => (
                <li key={risk.risk}>
                  <div className="flex items-center gap-2">
                    <Badge
                      variant={risk.severity === "high" ? "destructive" : "secondary"}
                      className="capitalize"
                    >
                      {tr(risk.severity)}
                    </Badge>
                    <span className="font-medium">{tr(risk.risk)}</span>
                  </div>
                  <p className="text-xs text-muted-foreground">{risk.mitigation}</p>
                </li>
              ))}
            </ul>
            <div>
              <Text token="label">{tr("Dependencies")}</Text>
              <Bullets items={design.dependencies} />
            </div>
          </Panel>
          <Button
            className="w-full"
            asChild={saved}
            onClick={saved ? undefined : () => setBlueprint(design)}
          >
            {saved ? (
              <Link to="/discover/matches">
                {tr("See matched providers")}{" "}<ArrowRight className="size-4 rtl:-scale-x-100" aria-hidden />
              </Link>
            ) : (
              <span>{tr("Approve this solution design")}</span>
            )}
          </Button>
        </div>
      </div>
    </div>
  );
}

/** Range from real catalog rows with its sample size, or a plain message: never a typed number. */
function PriceBandValue({ option }: { option: RoutingOption }) {
  const { tr, formatNumber } = useI18n();
  const band = option.priceBand;
  if (!band || !option.estimatedCost) {
    return (
      <p className="text-sm text-muted-foreground sm:col-span-2">
        {tr("Not enough priced work on USAM yet to show a range for this path. You get real prices from providers in the next steps.")}
      </p>
    );
  }
  const weeks = option.estimatedWeeks;
  return (
    <>
      <KeyValue
        label={tr("Typical price on USAM")}
        value={`${money(band.low, band.currency)} – ${money(band.high, band.currency)}`}
      />
      {weeks ? (
        <KeyValue
          label={tr("Typical duration")}
          value={`${formatNumber(weeks[0])}–${formatNumber(weeks[1])} ${tr("weeks")}`}
        />
      ) : null}
      <p className="text-xs text-muted-foreground sm:col-span-2">
        {tr(band.basis)} · {tr("Sample size")}: {formatNumber(band.sampleSize)} ·{" "}
        {tr("Middle half of prices")}
      </p>
    </>
  );
}
