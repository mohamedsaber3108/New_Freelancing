/** Create, move, annotate and delete leads and clients (Spec 10 task 9). */
import { Plus, Trash2 } from "lucide-react";
import { useState } from "react";

import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Panel } from "@/design-system/primitives";
import {
  useDeleteClient,
  useDeleteLead,
  useSaveClient,
  useSaveLead,
} from "@/hooks/use-freelancer";
import { useI18n } from "@/i18n/provider";
import { toApiError } from "@/services/api-client";
import type { ClientRecord, Lead } from "@/types/freelancer";

const STAGES = ["new", "qualified", "proposal", "negotiation", "won", "lost"] as const;
const selectClass =
  "h-9 rounded-md border border-input bg-background px-2 text-sm focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring";

function stageOf(value: string): Lead["stage"] {
  return (STAGES as readonly string[]).includes(value) ? (value as Lead["stage"]) : "new";
}

export function NewLeadForm() {
  const { tr } = useI18n();
  const save = useSaveLead();
  const [name, setName] = useState("");
  const [company, setCompany] = useState("");
  const [value, setValue] = useState("");
  const [nextStep, setNextStep] = useState("");
  const [nextStepAt, setNextStepAt] = useState("");

  return (
    <Panel className="space-y-3">
      <h3 className="text-sm font-semibold">{tr("Add a lead")}</h3>
      <form
        className="grid gap-3 sm:grid-cols-2 lg:grid-cols-5"
        onSubmit={(event) => {
          event.preventDefault();
          if (!name.trim()) return;
          save.mutate(
            {
              id: null,
              data: {
                name,
                company,
                ...(value ? { value } : {}),
                nextStep,
                ...(nextStepAt ? { nextStepAt } : {}),
              },
            },
            {
              onSuccess: () => {
                setName("");
                setCompany("");
                setValue("");
                setNextStep("");
                setNextStepAt("");
              },
            },
          );
        }}
      >
        <div className="space-y-1.5">
          <Label htmlFor="lead-name">{tr("Name")}</Label>
          <Input id="lead-name" value={name} onChange={(e) => setName(e.target.value)} required />
        </div>
        <div className="space-y-1.5">
          <Label htmlFor="lead-company">{tr("Company")}</Label>
          <Input id="lead-company" value={company} onChange={(e) => setCompany(e.target.value)} />
        </div>
        <div className="space-y-1.5">
          <Label htmlFor="lead-value">{tr("Expected value")}</Label>
          <Input
            id="lead-value"
            type="number"
            min={0}
            inputMode="decimal"
            value={value}
            onChange={(e) => setValue(e.target.value)}
          />
        </div>
        <div className="space-y-1.5">
          <Label htmlFor="lead-next">{tr("Next step")}</Label>
          <Input id="lead-next" value={nextStep} onChange={(e) => setNextStep(e.target.value)} />
        </div>
        <div className="space-y-1.5">
          <Label htmlFor="lead-date">{tr("Next step date")}</Label>
          <div className="flex gap-2">
            <Input
              id="lead-date"
              type="date"
              value={nextStepAt}
              onChange={(e) => setNextStepAt(e.target.value)}
            />
            <Button type="submit" size="sm" disabled={save.isPending || !name.trim()}>
              <Plus className="size-4" aria-hidden />
              {tr("Add")}
            </Button>
          </div>
        </div>
      </form>
      {save.isError ? (
        <p role="alert" className="text-sm text-error">
          {toApiError(save.error).message}
        </p>
      ) : null}
    </Panel>
  );
}

/** Stage, note and delete controls for one lead card. */
export function LeadControls({ lead }: { lead: Lead }) {
  const { tr } = useI18n();
  const save = useSaveLead();
  const remove = useDeleteLead();
  const [note, setNote] = useState("");
  return (
    <div className="space-y-2 border-t border-border pt-2">
      <div className="flex items-center gap-2">
        <label className="sr-only" htmlFor={`stage-${lead.id}`}>
          {tr("Stage")}
        </label>
        <select
          id={`stage-${lead.id}`}
          className={selectClass}
          value={lead.stage}
          onChange={(e) => save.mutate({ id: lead.id, data: { stage: stageOf(e.target.value) } })}
        >
          {STAGES.map((s) => (
            <option key={s} value={s}>
              {tr(s.charAt(0).toUpperCase() + s.slice(1))}
            </option>
          ))}
        </select>
        <Button
          size="icon"
          variant="ghost"
          aria-label={`${tr("Delete")} ${lead.name}`}
          disabled={remove.isPending}
          onClick={() => remove.mutate(lead.id)}
        >
          <Trash2 className="size-4" aria-hidden />
        </Button>
      </div>
      <form
        className="flex gap-2"
        onSubmit={(event) => {
          event.preventDefault();
          if (!note.trim()) return;
          save.mutate({ id: lead.id, data: { note } }, { onSuccess: () => setNote("") });
        }}
      >
        <label className="sr-only" htmlFor={`note-${lead.id}`}>
          {tr("Add a note")}
        </label>
        <Input
          id={`note-${lead.id}`}
          value={note}
          placeholder={tr("Add a note")}
          onChange={(e) => setNote(e.target.value)}
        />
        <Button type="submit" size="sm" variant="outline" disabled={save.isPending || !note.trim()}>
          {tr("Add")}
        </Button>
      </form>
      {save.isError || remove.isError ? (
        <p role="alert" className="text-xs text-error">
          {tr("Could not save the change. Try again.")}
        </p>
      ) : null}
    </div>
  );
}

export function NewClientForm() {
  const { tr } = useI18n();
  const save = useSaveClient();
  const [name, setName] = useState("");
  const [company, setCompany] = useState("");
  const [since, setSince] = useState("");

  return (
    <Panel className="space-y-3">
      <h3 className="text-sm font-semibold">{tr("Add a client")}</h3>
      <form
        className="grid gap-3 sm:grid-cols-3"
        onSubmit={(event) => {
          event.preventDefault();
          if (!name.trim()) return;
          save.mutate(
            { id: null, data: { name, company, ...(since ? { since } : {}) } },
            {
              onSuccess: () => {
                setName("");
                setCompany("");
                setSince("");
              },
            },
          );
        }}
      >
        <div className="space-y-1.5">
          <Label htmlFor="client-name">{tr("Name")}</Label>
          <Input id="client-name" value={name} onChange={(e) => setName(e.target.value)} required />
        </div>
        <div className="space-y-1.5">
          <Label htmlFor="client-company">{tr("Company")}</Label>
          <Input id="client-company" value={company} onChange={(e) => setCompany(e.target.value)} />
        </div>
        <div className="space-y-1.5">
          <Label htmlFor="client-since">{tr("Client since")}</Label>
          <div className="flex gap-2">
            <Input id="client-since" type="date" value={since} onChange={(e) => setSince(e.target.value)} />
            <Button type="submit" size="sm" disabled={save.isPending || !name.trim()}>
              <Plus className="size-4" aria-hidden />
              {tr("Add")}
            </Button>
          </div>
        </div>
      </form>
      {save.isError ? (
        <p role="alert" className="text-sm text-error">
          {toApiError(save.error).message}
        </p>
      ) : null}
    </Panel>
  );
}

export function ClientControls({ client }: { client: ClientRecord }) {
  const { tr } = useI18n();
  const save = useSaveClient();
  const remove = useDeleteClient();
  const [note, setNote] = useState("");
  return (
    <div className="space-y-2 border-t border-border pt-3">
      <div className="flex flex-wrap items-center gap-2">
        <label className="sr-only" htmlFor={`pay-${client.id}`}>
          {tr("Payment status")}
        </label>
        <select
          id={`pay-${client.id}`}
          className={selectClass}
          value={client.paymentStatus}
          onChange={(e) => save.mutate({ id: client.id, data: { paymentStatus: e.target.value } })}
        >
          <option value="current">{tr("Current")}</option>
          <option value="pending">{tr("Pending")}</option>
          <option value="overdue">{tr("Overdue")}</option>
        </select>
        <label className="sr-only" htmlFor={`risk-${client.id}`}>
          {tr("Risk")}
        </label>
        <select
          id={`risk-${client.id}`}
          className={selectClass}
          value={client.risk}
          onChange={(e) => save.mutate({ id: client.id, data: { risk: e.target.value } })}
        >
          <option value="low">{tr("Low risk")}</option>
          <option value="medium">{tr("Medium risk")}</option>
          <option value="high">{tr("High risk")}</option>
        </select>
        <Button
          size="icon"
          variant="ghost"
          aria-label={`${tr("Delete")} ${client.name}`}
          disabled={remove.isPending}
          onClick={() => remove.mutate(client.id)}
        >
          <Trash2 className="size-4" aria-hidden />
        </Button>
      </div>
      <form
        className="flex gap-2"
        onSubmit={(event) => {
          event.preventDefault();
          if (!note.trim()) return;
          save.mutate({ id: client.id, data: { note } }, { onSuccess: () => setNote("") });
        }}
      >
        <label className="sr-only" htmlFor={`cnote-${client.id}`}>
          {tr("Add a note")}
        </label>
        <Input
          id={`cnote-${client.id}`}
          value={note}
          placeholder={tr("Add a note")}
          onChange={(e) => setNote(e.target.value)}
        />
        <Button type="submit" size="sm" variant="outline" disabled={save.isPending || !note.trim()}>
          {tr("Add")}
        </Button>
      </form>
      {save.isError || remove.isError ? (
        <p role="alert" className="text-xs text-error">
          {tr("Could not save the change. Try again.")}
        </p>
      ) : null}
    </div>
  );
}
