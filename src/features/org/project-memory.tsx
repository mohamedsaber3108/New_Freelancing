/**
 * Project memory — one searchable history across everything that happened on a
 * project (messages, files, payments, deliverables, approvals, activity),
 * plus editable notes the team writes themselves.
 */
import { useMemo, useState } from "react";
import { Pencil, Search, Trash2 } from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";
import { Panel } from "@/design-system/primitives";
import { useProjectMemoryStore, type ProjectNote } from "@/stores/project-memory-store";
import type { ProjectWorkspace } from "@/types/org";
import { useTr } from "@/i18n/provider";

const EMPTY_NOTES: ProjectNote[] = [];

type MemoryEntry = {
  id: string;
  kind: string;
  title: string;
  detail: string;
  at: string;
};

function buildEntries(data: ProjectWorkspace): MemoryEntry[] {
  const entries: MemoryEntry[] = [
    ...data.messages.map((item) => ({
      id: item.id,
      kind: "Message",
      title: item.author,
      detail: item.body,
      at: item.at,
    })),
    ...data.files.map((item) => ({
      id: item.id,
      kind: item.room === "data_room" ? "Data room file" : "File",
      title: item.name,
      detail: `${item.size} · added by ${item.owner}`,
      at: item.at,
    })),
    ...data.finance.payments.map((item) => ({
      id: item.id,
      kind: "Payment",
      title: item.amount,
      detail: item.method,
      at: item.at,
    })),
    ...data.finance.invoices.map((item) => ({
      id: item.id,
      kind: "Invoice",
      title: `${item.id} — ${item.amount}`,
      detail: `${item.status} · due ${item.due}`,
      at: item.due,
    })),
    ...data.deliverables.map((item) => ({
      id: item.id,
      kind: "Deliverable",
      title: item.name,
      detail: `${item.status.replace(/_/g, " ")} · reviewed by ${item.reviewer} · ${item.note}`,
      at: item.submittedAt,
    })),
    ...data.milestones.map((item) => ({
      id: item.id,
      kind: "Milestone",
      title: `${item.name} — ${item.amount}`,
      detail: `${item.payment} · acceptance ${item.acceptance.replace(/_/g, " ")}`,
      at: item.due,
    })),
    ...data.approvals.map((item) => ({
      id: item.id,
      kind: "Approval",
      title: item.title,
      detail: `${item.status} · requested by ${item.requestedBy}`,
      at: item.due,
    })),
    ...data.activity.map((item) => ({
      id: item.id,
      kind: "Activity",
      title: item.title,
      detail: item.detail,
      at: item.at,
    })),
  ];
  return entries.sort((a, b) => (a.at < b.at ? 1 : -1));
}

export function ProjectMemory({ data }: { data: ProjectWorkspace }) {
  const tr = useTr();
  const [query, setQuery] = useState("");
  const [draft, setDraft] = useState("");
  const [editingId, setEditingId] = useState<string | null>(null);
  const [editingBody, setEditingBody] = useState("");

  const notes = useProjectMemoryStore((state) => state.notes[data.id]) ?? EMPTY_NOTES;
  const addNote = useProjectMemoryStore((state) => state.addNote);
  const updateNote = useProjectMemoryStore((state) => state.updateNote);
  const removeNote = useProjectMemoryStore((state) => state.removeNote);

  const entries = useMemo(() => buildEntries(data), [data]);
  const term = query.trim().toLowerCase();

  const filteredEntries = term
    ? entries.filter((entry) =>
        `${entry.kind} ${entry.title} ${entry.detail}`.toLowerCase().includes(term),
      )
    : entries;
  const filteredNotes = term
    ? notes.filter((note) => `${note.author} ${note.body}`.toLowerCase().includes(term))
    : notes;

  return (
    <div className="space-y-6">
      <Panel className="space-y-3">
        <label htmlFor="project-memory-search" className="text-sm font-medium">
          {tr("Search everything on this project")}
        </label>
        <div className="relative">
          <Search
            className="pointer-events-none absolute inset-y-0 start-3 my-auto size-4 text-muted-foreground"
            aria-hidden
          />
          <Input
            id="project-memory-search"
            value={query}
            onChange={(event) => setQuery(event.target.value)}
            placeholder={tr("Messages, files, payments, deliverables, approvals…")}
            className="ps-9"
          />
        </div>
        <p className="text-xs text-muted-foreground">
          {filteredEntries.length + filteredNotes.length}{" "}{tr("of")}{" "}{entries.length + notes.length}{" "}{tr("records")}
        </p>
      </Panel>

      <Panel className="space-y-3">
        <h3 className="text-sm font-medium">{tr("Add a note to the project record")}</h3>
        <Textarea
          value={draft}
          onChange={(event) => setDraft(event.target.value)}
          placeholder={tr("Decisions, context or anything the next person should know.")}
          aria-label={tr("New project note")}
        />
        <div>
          <Button
            size="sm"
            disabled={draft.trim().length === 0}
            onClick={() => {
              addNote(data.id, draft.trim());
              setDraft("");
            }}
          >
            {tr("Save note")}
          </Button>
        </div>
      </Panel>

      {filteredNotes.length > 0 ? (
        <div className="space-y-3">
          {filteredNotes.map((note) => (
            <Panel key={note.id} variant="muted" className="space-y-2">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <Badge variant="secondary">{tr("Note")}</Badge>
                <span className="text-xs text-muted-foreground">
                  {note.author} · {new Date(note.at).toLocaleString()}
                </span>
              </div>
              {editingId === note.id ? (
                <div className="space-y-2">
                  <Textarea
                    value={editingBody}
                    onChange={(event) => setEditingBody(event.target.value)}
                    aria-label={tr("Edit note")}
                  />
                  <div className="flex gap-2">
                    <Button
                      size="sm"
                      onClick={() => {
                        updateNote(data.id, note.id, editingBody.trim() || note.body);
                        setEditingId(null);
                      }}
                    >
                      {tr("Save")}
                    </Button>
                    <Button size="sm" variant="ghost" onClick={() => setEditingId(null)}>
                      {tr("Cancel")}
                    </Button>
                  </div>
                </div>
              ) : (
                <>
                  <p className="text-sm">{tr(note.body)}</p>
                  <div className="flex gap-2">
                    <Button
                      size="sm"
                      variant="outline"
                      onClick={() => {
                        setEditingId(note.id);
                        setEditingBody(note.body);
                      }}
                    >
                      <Pencil className="size-4" aria-hidden />{" "}{tr("Edit")}
                    </Button>
                    <Button size="sm" variant="ghost" onClick={() => removeNote(data.id, note.id)}>
                      <Trash2 className="size-4" aria-hidden />{" "}{tr("Delete")}
                    </Button>
                  </div>
                </>
              )}
            </Panel>
          ))}
        </div>
      ) : null}

      {filteredEntries.length === 0 && filteredNotes.length === 0 ? (
        <Panel className="text-center text-sm text-muted-foreground">
          {tr("Nothing on this project matches")}{" “"}{query}”.
        </Panel>
      ) : (
        <div className="space-y-3">
          {filteredEntries.map((entry) => (
            <Panel key={`${entry.kind}-${entry.id}`} className="space-y-1">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="flex items-center gap-2">
                  <Badge variant="outline">{tr(entry.kind)}</Badge>
                  <p className="text-sm font-medium">{tr(entry.title)}</p>
                </div>
                <span className="text-xs text-muted-foreground">{entry.at}</span>
              </div>
              <p className="text-sm text-muted-foreground">{entry.detail}</p>
            </Panel>
          ))}
        </div>
      )}
    </div>
  );
}
