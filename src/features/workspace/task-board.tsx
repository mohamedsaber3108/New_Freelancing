/**
 * Task board. Cards move by native HTML drag and drop (no extra package) and by buttons, so the
 * board works with a keyboard and a screen reader: "Move to <column>", "Move up", "Move down".
 * Every move is one PATCH with the column and the position.
 */
import { useState } from "react";

import { AsyncState, CardSkeleton } from "@/components/states/state-views";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Panel } from "@/design-system/primitives";
import { useBoard, useEngagementMutation } from "@/hooks/use-engagement";
import { useI18n } from "@/i18n/provider";
import { wsFor, type WsText } from "@/i18n/workspace";
import { engagementService, type Board, type Task } from "@/services/engagement";

type Column = Board["columns"][number];

function assigneeLabel(w: WsText, a: Task["assignee"]) {
  return a === "client" ? w.assigneeClient : a === "provider" ? w.assigneeProvider : w.assigneeNone;
}

function Card({
  task,
  col,
  columns,
  index,
  count,
  milestones,
  w,
  onMove,
  onDelete,
  onLink,
}: {
  task: Task;
  col: Column;
  columns: Column[];
  index: number;
  count: number;
  milestones: { id: string; name: string }[];
  w: WsText;
  onMove: (columnId: string, position: number) => void;
  onDelete: () => void;
  onLink: (milestoneId: string | null) => void;
}) {
  return (
    <li
      draggable
      onDragStart={(e) => {
        e.dataTransfer.setData("text/plain", task.id);
        e.dataTransfer.effectAllowed = "move";
      }}
      className="space-y-2 rounded-md border border-border bg-background p-3 text-sm shadow-sm"
    >
      <p className="font-medium">{task.title}</p>
      <p className="text-xs text-muted-foreground">
        {w.assignee}: {assigneeLabel(w, task.assignee)}
        {task.due ? ` · ${w.due} ${task.due}` : ""}
      </p>
      <label className="block text-xs">
        <span className="text-muted-foreground">{w.linkedMilestone}</span>
        <select
          className="mt-1 block w-full rounded border border-border bg-background p-1 text-sm"
          value={task.milestoneId ?? ""}
          onChange={(e) => onLink(e.target.value || null)}
        >
          <option value="">{w.noMilestone}</option>
          {milestones.map((m) => (
            <option key={m.id} value={m.id}>
              {m.name}
            </option>
          ))}
        </select>
      </label>
      <div className="flex flex-wrap items-center gap-1">
        <label className="text-xs">
          <span className="sr-only">{w.moveTo}</span>
          <select
            aria-label={`${w.moveTo}: ${task.title}`}
            className="rounded border border-border bg-background p-1 text-xs"
            value={col.id}
            onChange={(e) => onMove(e.target.value, 9999)}
          >
            {columns.map((c) => (
              <option key={c.id} value={c.id}>
                {c.name}
              </option>
            ))}
          </select>
        </label>
        <Button size="sm" variant="outline" disabled={index === 0} onClick={() => onMove(col.id, index - 1)} aria-label={`${w.moveUp}: ${task.title}`}>
          ↑
        </Button>
        <Button size="sm" variant="outline" disabled={index === count - 1} onClick={() => onMove(col.id, index + 1)} aria-label={`${w.moveDown}: ${task.title}`}>
          ↓
        </Button>
        <Button size="sm" variant="ghost" onClick={onDelete}>
          {w.deleteTask}
        </Button>
      </div>
    </li>
  );
}

export function TaskBoard({
  projectId,
  milestones,
}: {
  projectId: string;
  milestones: { id: string; name: string }[];
}) {
  const { locale } = useI18n();
  const w = wsFor(locale);
  const board = useBoard(projectId);
  const [title, setTitle] = useState("");
  const [overCol, setOverCol] = useState<string | null>(null);
  const [status, setStatus] = useState("");
  const add = useEngagementMutation((b: { title: string; columnId?: string }) =>
    engagementService.addTask(projectId, b),
  );
  const patch = useEngagementMutation(
    (a: { id: string; body: Parameters<typeof engagementService.patchTask>[2] }) =>
      engagementService.patchTask(projectId, a.id, a.body),
  );
  const del = useEngagementMutation((id: string) => engagementService.deleteTask(projectId, id));

  const move = (id: string, columnId: string, position: number) =>
    patch.mutate({ id, body: { columnId, position } }, { onSuccess: () => setStatus(w.moved) });

  return (
    <div className="space-y-3">
      <p className="text-sm text-muted-foreground">{w.dragHint}</p>
      <form
        className="flex flex-wrap items-end gap-2"
        onSubmit={(e) => {
          e.preventDefault();
          if (!title.trim()) return;
          add.mutate({ title: title.trim() }, { onSuccess: () => setTitle("") });
        }}
      >
        <label className="text-sm">
          <span className="block text-xs text-muted-foreground">{w.taskTitle}</span>
          <Input value={title} maxLength={255} onChange={(e) => setTitle(e.target.value)} />
        </label>
        <Button type="submit" size="sm" disabled={add.isPending}>
          {w.taskAdd}
        </Button>
      </form>
      <p role="status" aria-live="polite" className="sr-only">
        {status}
      </p>
      {add.isError || patch.isError || del.isError ? (
        <p role="alert" className="text-sm text-destructive">
          {w.failed}
        </p>
      ) : null}
      <AsyncState query={board} skeleton={<CardSkeleton rows={3} />}>
        {(data) => (
          <div className="grid gap-3 md:grid-cols-3">
            {data.columns.map((col) => (
              <Panel
                key={col.id}
                className={`space-y-2 ${overCol === col.id ? "ring-2 ring-primary" : ""}`}
                onDragOver={(e: React.DragEvent) => {
                  e.preventDefault();
                  setOverCol(col.id);
                }}
                onDragLeave={() => setOverCol(null)}
                onDrop={(e: React.DragEvent) => {
                  e.preventDefault();
                  setOverCol(null);
                  const id = e.dataTransfer.getData("text/plain");
                  if (id) move(id, col.id, col.cards.length);
                }}
              >
                <h4 className="text-sm font-semibold">
                  {col.name} <span className="text-muted-foreground">({col.cards.length})</span>
                </h4>
                <ul className="space-y-2" aria-label={col.name}>
                  {col.cards.map((t, i) => (
                    <Card
                      key={t.id}
                      task={t}
                      col={col}
                      columns={data.columns}
                      index={i}
                      count={col.cards.length}
                      milestones={milestones}
                      w={w}
                      onMove={(columnId, pos) => move(t.id, columnId, pos)}
                      onDelete={() => del.mutate(t.id)}
                      onLink={(milestoneId) => patch.mutate({ id: t.id, body: { milestoneId } })}
                    />
                  ))}
                </ul>
              </Panel>
            ))}
          </div>
        )}
      </AsyncState>
    </div>
  );
}
