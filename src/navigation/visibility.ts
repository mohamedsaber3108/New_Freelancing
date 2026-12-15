import { IS_MOCK_TRANSPORT } from "@/services/api-client";

import { ROUTE_STATUS } from "./route-status";

/**
 * Routes classified `mock` (docs/route-matrix.md) have no real backend data. When the app talks to
 * the real API they are not linked from navigation. They stay reachable by URL.
 * With the in-browser mock adapter (dev, Storybook, tests) every route stays linked.
 */
export function isLinkable(path: string, hideMock: boolean = !IS_MOCK_TRANSPORT): boolean {
  return !(hideMock && ROUTE_STATUS[path] === "mock");
}

/** Drops items whose destination is hidden, then drops groups left empty. Items without `to` are kept. */
export function filterNavGroups<G extends { items: { to?: string }[] }>(
  groups: G[],
  hideMock: boolean = !IS_MOCK_TRANSPORT,
): G[] {
  return groups
    .map((g) => ({ ...g, items: g.items.filter((i) => !i.to || isLinkable(i.to, hideMock)) }))
    .filter((g) => g.items.length > 0);
}
