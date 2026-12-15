import { GrowthEffects } from "@/features/growth/growth-effects";
import { useEffect } from "react";
import type { ReactNode } from "react";

import { CookieConsent } from "@/components/consent/cookie-consent";
import { PolicyReacceptance } from "@/components/consent/policy-reacceptance";
import { Toaster } from "@/components/ui/sonner";
import { TooltipProvider } from "@/components/ui/tooltip";
import { I18nProvider } from "@/i18n/provider";
import { usePreferencesStore } from "@/stores/preferences-store";

function ThemeSync() {
  const theme = usePreferencesStore((s) => s.theme);

  useEffect(() => {
    const root = document.documentElement;
    const media = window.matchMedia("(prefers-color-scheme: dark)");
    const apply = () => {
      const dark = theme === "dark" || (theme === "system" && media.matches);
      root.classList.toggle("dark", dark);
    };
    apply();
    media.addEventListener("change", apply);
    return () => media.removeEventListener("change", apply);
  }, [theme]);

  return null;
}

/** App-wide providers: theme, locale/direction, tooltips, toasts. */
export function AppProviders({ children }: { children: ReactNode }) {
  return (
    <I18nProvider>
      <ThemeSync />
      <TooltipProvider delayDuration={200}>
        {children}
        <Toaster position="top-center" richColors />
        {/* Cookie consent banner + reopenable preferences dialog — mounted once at the root
            so it covers every surface (marketing, auth, authenticated app). */}
        <CookieConsent />
        {/* Terms re-acceptance interstitial — shows when the backend requires reacceptance of
            the current Terms version for the signed-in user. Never auto-accepts. */}
        <PolicyReacceptance />
        <GrowthEffects />
      </TooltipProvider>
    </I18nProvider>
  );
}
