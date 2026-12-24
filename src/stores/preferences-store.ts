import { create } from "zustand";
import { persist } from "zustand/middleware";

import { currentLocale, rememberLocale } from "@/i18n/locale";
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

let saved: Locale | null = null;
/** The language kept in this browser before the language cookie existed. */
export const savedLocale = (): Locale | null => saved;

export const usePreferencesStore = create<PreferencesState>()(
  persist(
    (set) => ({
      locale: currentLocale(),
      theme: "system",
      sidebarCollapsed: false,
      commandOpen: false,
      assistantOpen: false,
      setLocale: (locale) => {
        rememberLocale(locale);
        set({ locale });
      },
      setTheme: (theme) => set({ theme }),
      toggleSidebar: () => set((s) => ({ sidebarCollapsed: !s.sidebarCollapsed })),
      setCommandOpen: (commandOpen) => set({ commandOpen }),
      setAssistantOpen: (assistantOpen) => set({ assistantOpen }),
    }),
    {
      name: "platform-preferences",
      // Start from the language of the server HTML. A different saved choice is applied after
      // hydration (I18nProvider), so the first client render always matches the server.
      merge: (persisted, current) => {
        const kept = (persisted ?? {}) as Partial<PreferencesState>;
        saved = kept.locale ?? null;
        return { ...current, ...kept, locale: current.locale };
      },
      partialize: (s) => ({ locale: s.locale, theme: s.theme }) as unknown as PreferencesState,
    },
  ),
);
