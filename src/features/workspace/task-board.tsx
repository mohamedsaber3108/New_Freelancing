/**
 * Task board. Cards move with dnd-kit (pointer and keyboard sensors, screen reader announcements
 * in the page language) and with buttons: "Move to <column>", "Move up", "Move down".
 * Every move is one PATCH with the column and the position.
 */
import {
  closestCorners,
  DndContext,
  KeyboardSensor,
  PointerSensor,
  useDroppable,
  useSensor,
  useSensors,
  type DragEndEvent,
} from "@dnd-kit/core";
import {
  SortableContext,
  sortableKeyboardCoordinates,
  useSortable,
  verticalListSortingStrategy,
} from "@dnd-kit/sortable";
import { useState } from "react";

import { resolveDrop } from "./board-drop";

import { AsyncState, CardSkeleton } from "@/components/states/state-views";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Panel } from "@/design-system/primitives";
import { useBoard, useEngagementMutation, usePatchTask } from "@/hooks/use-engagement";
import { useI18n } from "@/i18n/provider";
import { wsFor, type WsText } from "@/i18n/workspace";
import { engagementService, type Board, type Task } from "@/services/engagement";
import { useTr } from "@/i18n/provider";

type Column = Board["columns"][number];

function taskTitle(board: Board, id: string | number) {
  for (const c of board.columns) for (const t of c.cards) if (t.id === String(id)) return t.title;
  return "";
}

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
  const tr = useTr();
  const {
    attributes,
    listeners,
    setNodeRef,
    setActivatorNodeRef,
    transform,
    transition,
    isDragging,
  } = useSortable({ id: task.id });
  return (
    <li
      ref={setNodeRef}
      style={{
        transform: transform ? `translate3d(${transform.x}px, ${transform.y}px, 0)` : undefined,
        transition,
      }}
      className={`space-y-2 rounded-md border border-border bg-background p-3 text-sm shadow-sm ${
        isDragging ? "opacity-60" : ""
      }`}
    >
      <div className="flex items-start gap-2">
        <button
          type="button"
          ref={setActivatorNodeRef}
          aria-label={`${w.dragHandle}: ${task.title}`}
          className="cursor-grab touch-none rounded px-1 text-muted-foreground focus-visible:outline focus-visible:outline-2"
          {...attributes}
          {...listeners}
        >
          ⠿
        </button>
        <p className="font-medium">{tr(task.title)}</p>
      </div>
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
        <Button
          size="sm"
          variant="outline"
          disabled={index === 0}
          onClick={() => onMove(col.id, index - 1)}
          aria-label={`${w.moveUp}: ${task.title}`}
        >
          ↑
        </Button>
        <Button
          size="sm"
          variant="outline"
          disabled={index === count - 1}
          onClick={() => onMove(col.id, index + 1)}
          aria-label={`${w.moveDown}: ${task.title}`}
        >
          ↓
        </Button>
        <Button size="sm" variant="ghost" onClick={onDelete}>
          {w.deleteTask}
        </Button>
      </div>
    </li>
  );
}

function ColumnPanel({ col, children }: { col: Column; children: React.ReactNode }) {
  const { setNodeRef, isOver } = useDroppable({ id: col.id });
  return (
    <Panel ref={setNodeRef} className={`space-y-2 ${isOver ? "ring-2 ring-primary" : ""}`}>
      {children}
    </Panel>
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
  const [status, setStatus] = useState("");
  const add = useEngagementMutation((b: { title: string; columnId?: string }) =>
    engagementService.addTask(projectId, b),
  );
  const patch = usePatchTask(projectId);
  const del = useEngagementMutation((id: string) => engagementService.deleteTask(projectId, id));

  const sensors = useSensors(
    useSensor(PointerSensor, { activationConstraint: { distance: 6 } }),
    useSensor(KeyboardSensor, { coordinateGetter: sortableKeyboardCoordinates }),
  );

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
          <DndContext
            sensors={sensors}
            collisionDetection={closestCorners}
            accessibility={{
              screenReaderInstructions: { draggable: w.dragInstructions },
              announcements: {
                onDragStart: ({ active }) => `${w.dragHandle}: ${taskTitle(data, active.id)}`,
                onDragOver: () => undefined,
                onDragEnd: () => w.moved,
                onDragCancel: () => undefined,
              },
            }}
            onDragEnd={(e: DragEndEvent) => {
              const target = resolveDrop(
                data.columns,
                String(e.active.id),
                e.over ? String(e.over.id) : null,
              );
              if (target) move(String(e.active.id), target.columnId, target.position);
            }}
          >
            <div className="grid gap-3 md:grid-cols-3">
              {data.columns.map((col) => (
                <ColumnPanel key={col.id} col={col}>
                  <h4 className="text-sm font-semibold">
                    {col.name} <span className="text-muted-foreground">({col.cards.length})</span>
                  </h4>
                  <SortableContext
                    items={col.cards.map((t) => t.id)}
                    strategy={verticalListSortingStrategy}
                  >
                    <ul className="min-h-12 space-y-2" aria-label={col.name}>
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
                          onLink={(milestoneId) =>
                            patch.mutate({ id: t.id, body: { milestoneId } })
                          }
                        />
                      ))}
                    </ul>
                  </SortableContext>
                </ColumnPanel>
              ))}
            </div>
          </DndContext>
        )}
      </AsyncState>
    </div>
  );
}
