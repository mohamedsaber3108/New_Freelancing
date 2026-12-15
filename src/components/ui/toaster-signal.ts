import { useSyncExternalStore } from "react";

/** Set once by src/lib/toast.ts; the root mounts the toast container from then on. */
let needed = false;
const listeners = new Set<() => void>();

export function requestToaster(): void {
  if (needed) return;
  needed = true;
  for (const listener of listeners) listener();
}

const subscribe = (listener: () => void) => {
  listeners.add(listener);
  return () => listeners.delete(listener);
};

export const useToasterNeeded = (): boolean =>
  useSyncExternalStore(
    subscribe,
    () => needed,
    () => false,
  );
