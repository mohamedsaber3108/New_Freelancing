/**
 * Language and theme buttons for every shell. They stay light (spec 14 task 7): the theme menu
 * (a dropdown with its positioning code) loads on the first press of its button and opens at once.
 */
import { Languages, Monitor, Moon, Sun } from "lucide-react";
import { Suspense, lazy, useState } from "react";

import { Button } from "@/components/ui/button";
import { useI18n } from "@/i18n/provider";
import { usePreferencesStore, type ThemeMode } from "@/stores/preferences-store";

const ThemeMenu = lazy(() => import("./theme-menu").then((mod) => ({ default: mod.ThemeMenu })));

const THEME_ICONS: Record<ThemeMode, typeof Sun> = {
  light: Sun,
  dark: Moon,
  system: Monitor,
};

export function ThemeToggle() {
  const { t } = useI18n();
  const theme = usePreferencesStore((s) => s.theme);
  const [requested, setRequested] = useState(false);
  const Icon = THEME_ICONS[theme];
  const button = (
    <Button
      variant="ghost"
      size="icon"
      aria-label={t("common.theme")}
      aria-haspopup="menu"
      className="min-h-9 min-w-9"
      onClick={() => setRequested(true)}
    >
      <Icon className="size-4" aria-hidden />
    </Button>
  );
  if (!requested) return button;
  return (
    <Suspense fallback={button}>
      <ThemeMenu defaultOpen />
    </Suspense>
  );
}

export function LocaleToggle() {
  const { locale, setLocale, t } = useI18n();
  const next = locale === "en" ? "العربية" : "English";
  return (
    <Button
      variant="ghost"
      size="sm"
      onClick={() => setLocale(locale === "en" ? "ar" : "en")}
      aria-label={`${t("common.language")}: ${next}`}
    >
      <Languages className="size-4" aria-hidden />
      {next}
    </Button>
  );
}
