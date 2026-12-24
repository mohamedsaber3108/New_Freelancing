import type { ReactNode } from "react";

import { MobileStickyCTA } from "@/components/marketing/mobile-cta";
import { MarketingFooter } from "@/components/marketing/footer";
import { MarketingNavbar } from "@/components/marketing/navbar";
import { DalelLauncher } from "@/components/dalel/dalel-launcher";
import { GuidanceDock } from "@/components/onboarding/guidance-dock";
import { useTr } from "@/i18n/provider";

/** Marketing / unauthenticated shell. */
export function PublicShell({ children }: { children: ReactNode }) {
  const tr = useTr();
  return (
    <div className="flex min-h-dvh flex-col bg-background">
      <a href="#main-content" className="skip-link">
        {tr("Skip to content")}
      </a>
      <MarketingNavbar />
      <main id="main-content" tabIndex={-1} className="flex-1">
        {children}
      </main>
      <MobileStickyCTA />
      <DalelLauncher />
      <GuidanceDock />
      <MarketingFooter />
    </div>
  );
}
