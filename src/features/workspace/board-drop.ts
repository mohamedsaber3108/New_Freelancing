/** Where a dragged card lands. Pure, so a node test can check it without a browser. */
export type DropColumn = { id: string; cards: { id: string }[] };
export type DropTarget = { columnId: string; position: number };

/**
 * `overId` is either a card id or a column id. A card target puts the card at that card's index;
 * a column target puts it last. Returns null when nothing changes (same slot, or unknown ids).
 */
export function resolveDrop(
  columns: DropColumn[],
  activeId: string,
  overId: string | null | undefined,
): DropTarget | null {
  if (!overId || overId === activeId) return null;
  const from = columns.find((c) => c.cards.some((t) => t.id === activeId));
  if (!from) return null;
  const fromIndex = from.cards.findIndex((t) => t.id === activeId);
  const overColumn = columns.find((c) => c.id === overId);
  if (overColumn) {
    if (overColumn.id === from.id) return null;
    return { columnId: overColumn.id, position: overColumn.cards.length };
  }
  const to = columns.find((c) => c.cards.some((t) => t.id === overId));
  if (!to) return null;
  const position = to.cards.findIndex((t) => t.id === overId);
  if (to.id === from.id && position === fromIndex) return null;
  return { columnId: to.id, position };
}
