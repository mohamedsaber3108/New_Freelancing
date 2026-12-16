import { GrowthEffects } from "@/features/growth/growth-effects";
import { Suspense, lazy, useEffect } from "react";
import type { ReactNode } from "react";

import { CookieConsent } from "@/components/consent/cookie-consent";
import { useToasterNeeded } from "@/components/ui/toaster-signal";
import { useSession } from "@/hooks/use-session";
import { I18nProvider } from "@/i18n/provider";
import { usePreferencesStore } from "@/stores/preferences-store";

const Toaster = lazy(() =>
  import("@/components/ui/sonner").then((mod) => ({ default: mod.Toaster })),
);

// Only a signed-in user can owe a Terms re-acceptance; visitors never download the dialog.
const PolicyReacceptance = lazy(() =>
  import("@/components/consent/policy-reacceptance").then((mod) => ({
    default: mod.PolicyReacceptance,
  })),
);

function SignedInPolicyReacceptance() {
  const { isAuthenticated } = useSession();
  if (!isAuthenticated) return null;
  return (
    <Suspense fallback={null}>
      <PolicyReacceptance />
    </Suspense>
  );
}

/** The toast container mounts once a screen that can toast has loaded (src/lib/toast.ts). */
function DeferredToaster() {
  const needed = useToasterNeeded();
  if (!needed) return null;
  return (
    <Suspense fallback={null}>
      <Toaster position="top-center" richColors />
    </Suspense>
  );
}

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
      <>
        {children}
        <DeferredToaster />
        {/* Cookie consent banner + reopenable preferences dialog — mounted once at the root
            so it covers every surface (marketing, auth, authenticated app). */}
        <CookieConsent />
        {/* Terms re-acceptance interstitial — shows when the backend requires reacceptance of
            the current Terms version for the signed-in user. Never auto-accepts. */}
        <SignedInPolicyReacceptance />
        <GrowthEffects />
      </>
    </I18nProvider>
  );
}
