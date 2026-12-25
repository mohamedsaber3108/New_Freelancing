/** Milestones of one project: provider submits work, client accepts, asks for changes or disputes. */
import { useState } from "react";

import { UppyUploader, type UploadedFile } from "@/components/files/uppy-uploader";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";
import { Panel } from "@/design-system/primitives";
import { useEngagementMutation, useMilestoneDetail } from "@/hooks/use-engagement";
import { useI18n } from "@/i18n/provider";
import { wsFor, type WsText } from "@/i18n/workspace";
import { engagementService, type Submission, type Workspace } from "@/services/engagement";

import { autoReleaseDaysLeft } from "@/features/engagement/payment-state";

import { DISPUTE_CODES, disputeReady, type DisputeCode } from "./dispute-form";
import { clientMilestoneActions } from "./milestone-actions";

type Ms = Workspace["milestones"][number];
const SUBMITTABLE = ["funded", "in_progress", "revision_requested"];

function Qa({ s, w }: { s: Submission; w: WsText }) {
  return (
    <div className="space-y-1 text-sm">
      <p className="font-medium">
        {w.qaResult}: {s.qa.status === "passed" ? w.qaPassed : w.qaFailed} ({s.qa.score}%)
      </p>
      <ul className="list-disc ps-5 text-xs text-muted-foreground">
        {s.qa.checks.map((c) => (
          <li key={c.rule}>
            {c.status === "passed" ? "✓" : "✗"} {c.detail}
          </li>
        ))}
      </ul>
      <p className="text-xs text-muted-foreground">{w.qaAdvice}</p>
    </div>
  );
}

function SubmitForm({ ms, projectId, w }: { ms: Ms; projectId: string; w: WsText }) {
  const [files, setFiles] = useState<UploadedFile[]>([]);
  const [links, setLinks] = useState("");
  const [notes, setNotes] = useState("");
  const [items, setItems] = useState<{ text: string; done: boolean }[]>([]);
  const [item, setItem] = useState("");
  const [failed, setFailed] = useState(false);
  const [busy, setBusy] = useState(false);
  const submit = useEngagementMutation(
    (b: { files: string[]; links: string[]; notes: string; checklist: typeof items }) =>
      engagementService.submitMilestone(ms.id, b),
  );

  const go = async () => {
    setBusy(true);
    setFailed(false);
    try {
      await submit.mutateAsync({
        files: files.map((f) => f.id),
        links: links.split("\n").map((l) => l.trim()).filter(Boolean),
        notes,
        checklist: items,
      });
      setFiles([]);
      setLinks("");
      setNotes("");
      setItems([]);
    } catch {
      setFailed(true);
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="space-y-3 rounded-md border border-border p-3">
      <h5 className="text-sm font-semibold">{w.submitWork}</h5>
      <div className="block text-sm">
        <span className="text-xs text-muted-foreground">{w.files}</span>
        <UppyUploader
          scope="deliverable"
          contextId={projectId}
          label={w.chooseFiles}
          onUploaded={(done) => setFiles((current) => [...current, ...done])}
        />
        {files.length ? <span className="mt-1 block text-sm">{files.map((f) => f.name).join(", ")}</span> : null}
      </div>
      <label className="block text-sm">
        <span className="text-xs text-muted-foreground">{w.links}</span>
        <Textarea value={links} rows={2} onChange={(e) => setLinks(e.target.value)} />
      </label>
      <label className="block text-sm">
        <span className="text-xs text-muted-foreground">{w.notes}</span>
        <Textarea value={notes} rows={2} maxLength={4000} onChange={(e) => setNotes(e.target.value)} />
      </label>
      <fieldset className="space-y-2">
        <legend className="text-xs text-muted-foreground">{w.checklist}</legend>
        <ul className="space-y-1">
          {items.map((it, i) => (
            <li key={`${it.text}-${i}`}>
              <label className="flex items-center gap-2 text-sm">
                <input
                  type="checkbox"
                  checked={it.done}
                  onChange={(e) =>
                    setItems(items.map((x, j) => (j === i ? { ...x, done: e.target.checked } : x)))
                  }
                />
                {it.text}
              </label>
            </li>
          ))}
        </ul>
        <div className="flex gap-2">
          <Input aria-label={w.itemText} value={item} maxLength={300} onChange={(e) => setItem(e.target.value)} />
          <Button
            type="button"
            size="sm"
            variant="outline"
            onClick={() => {
              if (item.trim()) setItems([...items, { text: item.trim(), done: false }]);
              setItem("");
            }}
          >
            {w.addItem}
          </Button>
        </div>
      </fieldset>
      <Button disabled={busy} onClick={() => void go()}>
        {busy ? w.working : w.submitWork}
      </Button>
      {failed ? (
        <p role="alert" className="text-sm text-destructive">
          {w.failed}
        </p>
      ) : null}
    </div>
  );
}

/** Counts down to the day the platform accepts for the client if nobody answers (Spec 06 req 3.3). */
export function AutoReleaseTimer({ at, w, now }: { at: string | null | undefined; w: WsText; now: number }) {
  const days = autoReleaseDaysLeft(at, now);
  if (days === null) return null;
  return (
    <p className="text-xs text-muted-foreground" role="status" data-testid="auto-release-timer">
      {days > 0 ? `${w.autoReleaseLeft} ${days}` : w.autoReleaseDue}
    </p>
  );
}

export function ClientActions({ ms, w }: { ms: Ms; w: WsText }) {
  const shown = clientMilestoneActions(ms.state);
  const [mode, setMode] = useState<"idle" | "changes" | "dispute">("idle");
  const [text, setText] = useState("");
  const [code, setCode] = useState<DisputeCode>("other");
  const accept = useEngagementMutation(() => engagementService.acceptMilestone(ms.id));
  const changes = useEngagementMutation((c: string) => engagementService.requestChanges(ms.id, c));
  const dispute = useEngagementMutation((r: string) =>
    engagementService.disputeMilestone(ms.id, r, code),
  );
  const warranty = useEngagementMutation(() => engagementService.releaseWarranty(ms.id));
  const busy = accept.isPending || changes.isPending || dispute.isPending || warranty.isPending;
  const failed = accept.isError || changes.isError || dispute.isError || warranty.isError;
  const reset = () => {
    setMode("idle");
    setText("");
  };
  return (
    <div className="space-y-2">
      <div className="flex flex-wrap gap-2">
        {shown.accept ? (
          <Button size="sm" disabled={busy} onClick={() => accept.mutate(undefined)}>
            {w.acceptMilestone}
          </Button>
        ) : null}
        {shown.requestChanges ? (
          <Button size="sm" variant="outline" disabled={busy} onClick={() => setMode("changes")}>
            {w.requestChanges}
          </Button>
        ) : null}
        {shown.dispute ? (
          <Button size="sm" variant="outline" disabled={busy} onClick={() => setMode("dispute")}>
            {w.openDispute}
          </Button>
        ) : null}
        {shown.releaseWarranty ? (
          <Button size="sm" variant="outline" disabled={busy} onClick={() => warranty.mutate(undefined)}>
            {w.releaseWarranty}
          </Button>
        ) : null}
      </div>
      {mode !== "idle" ? (
        <div className="space-y-2 rounded-md border border-border p-3">
          {mode === "dispute" ? (
            <div className="space-y-1">
              <label className="block text-sm" htmlFor={`code-${ms.id}`}>
                {w.disputeReasonCode}
              </label>
              <select
                id={`code-${ms.id}`}
                value={code}
                onChange={(e) => setCode(e.target.value as DisputeCode)}
                className="h-9 w-full rounded-md border border-input bg-background px-2 text-sm"
              >
                {DISPUTE_CODES.map((c) => (
                  <option key={c} value={c}>
                    {w[`disputeCode_${c}` as const]}
                  </option>
                ))}
              </select>
            </div>
          ) : null}
          <label className="block text-sm" htmlFor={`act-${ms.id}`}>
            {mode === "changes" ? w.changesComments : w.disputeReason}
          </label>
          <Textarea id={`act-${ms.id}`} value={text} rows={3} onChange={(e) => setText(e.target.value)} />
          <div className="flex gap-2">
            <Button
              size="sm"
              variant={mode === "dispute" ? "destructive" : "default"}
              disabled={busy || (mode === "dispute" ? !disputeReady(text, code) : !text.trim())}
              onClick={() =>
                (mode === "changes" ? changes : dispute).mutate(text.trim(), { onSuccess: reset })
              }
            >
              {mode === "changes" ? w.requestChanges : w.openDispute}
            </Button>
            <Button size="sm" variant="ghost" onClick={reset}>
              {w.cancel}
            </Button>
          </div>
        </div>
      ) : null}
      {dispute.isSuccess ? <p className="text-sm text-muted-foreground">{w.disputeOpened}</p> : null}
      {warranty.data ? (
        <p role="status" className="text-sm text-muted-foreground">
          {warranty.data.released ? w.warrantyReleased : w.warrantyNothingHeld}
        </p>
      ) : null}
      {failed ? (
        <p role="alert" className="text-sm text-destructive">
          {w.failed}
        </p>
      ) : null}
    </div>
  );
}

function MilestoneRow({ ms, role, projectId, w }: { ms: Ms; role: "client" | "provider"; projectId: string; w: WsText }) {
  const { tr } = useI18n();
  const [open, setOpen] = useState(false);
  const detail = useMilestoneDetail(ms.id, open);
  const latest = detail.data?.results?.[0];
  return (
    <Panel className="space-y-3">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <p className="text-sm font-semibold">{ms.name}</p>
          <p className="text-xs text-muted-foreground">
            {ms.amount !== undefined ? `${ms.amount} · ` : ""}
            {w.revisions}: {ms.revisionsUsed} {w.of} {ms.revisionsIncluded}
          </p>
        </div>
        <div className="flex items-center gap-2">
          {ms.state ? <Badge variant="outline">{tr(ms.state.replace("_", " "))}</Badge> : null}
          <Button size="sm" variant="outline" aria-expanded={open} onClick={() => setOpen(!open)}>
            {w.tabMilestones}
          </Button>
        </div>
      </div>
      {open ? (
        <div className="space-y-3">
          {detail.isPending ? <p className="text-sm text-muted-foreground">{w.loading}</p> : null}
          {detail.isError ? (
            <p role="alert" className="text-sm text-destructive">
              {w.loadFailed}
            </p>
          ) : null}
          {detail.data && !latest ? <p className="text-sm text-muted-foreground">{w.nothingSubmitted}</p> : null}
          {latest ? (
            <div className="space-y-2">
              <Qa s={latest} w={w} />
              {latest.files.length ? <p className="text-sm">{latest.files.map((f) => f.name).join(", ")}</p> : null}
              {latest.links.map((l) => (
                <p key={l} className="break-all text-sm">
                  {l}
                </p>
              ))}
              {latest.notes ? <p className="text-sm text-muted-foreground">{latest.notes}</p> : null}
              {latest.reviewComments ? <p className="text-sm">{latest.reviewComments}</p> : null}
            </div>
          ) : null}
          {role === "provider" && SUBMITTABLE.includes(ms.state ?? "") ? (
            <SubmitForm ms={ms} projectId={projectId} w={w} />
          ) : null}
          {role === "client" && ms.state === "submitted" ? (
            <AutoReleaseTimer at={detail.data?.autoReleaseAt} w={w} now={Date.now()} />
          ) : null}
          {role === "client" ? <ClientActions ms={ms} w={w} /> : null}
        </div>
      ) : null}
    </Panel>
  );
}

export function MilestonesTab({ ws, projectId }: { ws: Workspace; projectId: string }) {
  const { locale } = useI18n();
  const w = wsFor(locale);
  if (!ws.milestones.length) return <p className="text-sm text-muted-foreground">{w.empty}</p>;
  return (
    <div className="space-y-3">
      {ws.milestones.map((m) => (
        <MilestoneRow key={m.id} ms={m} role={ws.role} projectId={projectId} w={w} />
      ))}
    </div>
  );
}
