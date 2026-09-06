/**
 * One implementation, many entry points: a shared surface renders inside the
 * role workspace shell when a persona is given, and inside the generic app
 * shell otherwise.
 */
import type { ReactNode } from "react";

import { OrgShell } from "@/features/org/kit";
import { AppShell } from "@/layouts/app-shell";
import type { OrgPersona } from "@/types/org";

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
  if (persona) {
    return (
      <OrgShell persona={persona} title={title} description={description}>
        {children}
      </OrgShell>
    );
  }
  return (
    <AppShell title={title} description={description}>
      {children}
    </AppShell>
  );
}
