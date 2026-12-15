/**
 * Pure cache updates for optimistic mutations (spec 14 task 8). No React, so node tests can run them.
 * Each returns a new value and never changes its input.
 */
import type { Board } from "@/services/engagement";
import type { PlatformNotification } from "@/types/platform";

type Paged<T> = { results: T[] } & Record<string, unknown>;

/** Move one card to a column and position, as the server will. Unknown card id: board unchanged. */
export function moveTaskInBoard(board: Board, taskId: string, columnId: string, position: number): Board {
  const card = board.columns.flatMap((c) => c.cards).find((t) => t.id === taskId);
  if (!card || !board.columns.some((c) => c.id === columnId)) return board;
  const moved = { ...card, columnId, position };
  return {
    ...board,
    columns: board.columns.map((col) => {
      const rest = col.cards.filter((t) => t.id !== taskId);
      if (col.id !== columnId) return { ...col, cards: rest };
      const at = Math.min(Math.max(position, 0), rest.length);
      return { ...col, cards: [...rest.slice(0, at), moved, ...rest.slice(at)] };
    }),
  };
}

/** Remove a card from the board. */
export function removeTaskFromBoard(board: Board, taskId: string): Board {
  return { ...board, columns: board.columns.map((c) => ({ ...c, cards: c.cards.filter((t) => t.id !== taskId) })) };
}

export function patchNotification(
  list: Paged<PlatformNotification>,
  id: string,
  patch: { read?: boolean; archived?: boolean },
): Paged<PlatformNotification> {
  return { ...list, results: list.results.map((n) => (n.id === id ? { ...n, ...patch } : n)) };
}

export function markAllNotificationsRead(list: Paged<PlatformNotification>): Paged<PlatformNotification> {
  return { ...list, results: list.results.map((n) => (n.read ? n : { ...n, read: true })) };
}
