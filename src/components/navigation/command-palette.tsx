import { useNavigate } from "@tanstack/react-router";
import { useEffect } from "react";

import {
  CommandDialog,
  CommandEmpty,
  CommandGroup,
  CommandInput,
  CommandItem,
  CommandList,
} from "@/components/ui/command";
import { useI18n } from "@/i18n/provider";
import { workspaceNav } from "@/navigation/nav-config";
import { usePreferencesStore } from "@/stores/preferences-store";

/** Global ⌘K palette. Routes that don't exist yet are omitted, not broken. */
export function CommandPalette() {
  const open = usePreferencesStore((s) => s.commandOpen);
  const setOpen = usePreferencesStore((s) => s.setCommandOpen);
  const navigate = useNavigate();
  const { t } = useI18n();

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

  const items = workspaceNav.flatMap((group) =>
    group.items.filter((item) => item.to).map((item) => ({ ...item, group: group.label })),
  );

  return (
    <CommandDialog open={open} onOpenChange={setOpen} title="Command menu">
      <CommandInput placeholder={`${t("common.search")}…`} />
      <CommandList>
        <CommandEmpty>{t("state.empty.title")}</CommandEmpty>
        <CommandGroup heading="Go to">
          {items.map((item) => (
            <CommandItem
              key={item.id}
              value={t(item.labelKey)}
              onSelect={() => {
                setOpen(false);
                if (item.to) navigate({ to: item.to });
              }}
            >
              <item.icon className="size-4" aria-hidden />
              {t(item.labelKey)}
            </CommandItem>
          ))}
        </CommandGroup>
      </CommandList>
    </CommandDialog>
  );
}
