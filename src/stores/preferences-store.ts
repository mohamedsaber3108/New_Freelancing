import { create } from "zustand";
import { persist } from "zustand/middleware";

import type { Locale } from "@/i18n/messages";

export type ThemeMode = "light" | "dark" | "system";

type PreferencesState = {
  locale: Locale;
  theme: ThemeMode;
  sidebarCollapsed: boolean;
  commandOpen: boolean;
  assistantOpen: boolean;
  setLocale: (locale: Locale) => void;
  setTheme: (theme: ThemeMode) => void;
  toggleSidebar: () => void;
  setCommandOpen: (open: boolean) => void;
  setAssistantOpen: (open: boolean) => void;
};

export const usePreferencesStore = create<PreferencesState>()(
  persist(
    (set) => ({
      locale: "en",
      theme: "system",
      sidebarCollapsed: false,
      commandOpen: false,
      assistantOpen: false,
      setLocale: (locale) => set({ locale }),
      setTheme: (theme) => set({ theme }),
      toggleSidebar: () => set((s) => ({ sidebarCollapsed: !s.sidebarCollapsed })),
      setCommandOpen: (commandOpen) => set({ commandOpen }),
      setAssistantOpen: (assistantOpen) => set({ assistantOpen }),
    }),
    {
      name: "platform-preferences",
      partialize: (s) => ({ locale: s.locale, theme: s.theme }) as unknown as PreferencesState,
    },
  ),
);
