/** Pure link filtering. The status map is passed in, so a node test can run it without the app. */
export type StatusMap = Record<string, string>;

/** True unless `hideMock` is on and the route is classified `mock`. */
export function linkable(path: string, hideMock: boolean, status: StatusMap): boolean {
  return !(hideMock && status[path] === "mock");
}

/** Drops items whose destination is hidden, then drops groups left empty. Items without `to` are kept. */
export function filterGroups<G extends { items: { to?: string }[] }>(
  groups: G[],
  hideMock: boolean,
  status: StatusMap,
): G[] {
  return groups
    .map((g) => ({ ...g, items: g.items.filter((i) => !i.to || linkable(i.to, hideMock, status)) }))
    .filter((g) => g.items.length > 0);
}
