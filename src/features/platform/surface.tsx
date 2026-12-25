/**
 * One implementation, many entry points: a shared surface renders inside the
 * role workspace shell when a persona is given, and inside the generic app
 * shell otherwise.
 */
import type { ReactNode } from "react";

import { OrgShell } from "@/features/org/kit";
import { AppShell } from "@/layouts/app-shell";
import type { OrgPersona } from "@/types/org";
import { useTr } from "@/i18n/provider";

export type SurfacePersona = OrgPersona | undefined;

export function PlatformSurface({
  persona,
  title,
  description,
  children,
}: {
  persona?: SurfacePersona;
  title: string;
  description: string;
  children: ReactNode;
}) {
  const tr = useTr();
  if (persona) {
    return (
      <OrgShell persona={persona} title={tr(title)} description={tr(description)}>
        {children}
      </OrgShell>
    );
  }
  return (
    <AppShell title={tr(title)} description={tr(description)}>
      {children}
    </AppShell>
  );
}
