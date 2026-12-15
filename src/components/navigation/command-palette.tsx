import { lazy, Suspense, useEffect, useState } from "react";

import { usePreferencesStore } from "@/stores/preferences-store";

// cmdk, the nav maps and the admin strings load on the first ⌘K, not with every page.
const CommandPaletteDialog = lazy(() =>
  import("./command-palette-dialog").then((m) => ({ default: m.CommandPaletteDialog })),
);

/** Global ⌘K palette. Only the key listener is in the main bundle; the dialog stays mounted after its first open. */
export function CommandPalette() {
  const open = usePreferencesStore((s) => s.commandOpen);
  const setOpen = usePreferencesStore((s) => s.setCommandOpen);
  const [everOpened, setEverOpened] = useState(open);

  useEffect(() => {
    if (open) setEverOpened(true);
  }, [open]);

  useEffect(() => {
    function onKey(event: KeyboardEvent) {
      if (event.key.toLowerCase() === "k" && (event.metaKey || event.ctrlKey)) {
        event.preventDefault();
        setOpen(!open);
      }
    }
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [open, setOpen]);

  if (!everOpened) return null;
  return (
    <Suspense fallback={null}>
      <CommandPaletteDialog />
    </Suspense>
  );
}
