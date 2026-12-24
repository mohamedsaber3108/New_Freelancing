/** Generic, data-driven workspace page used by most Client/Business/Enterprise surfaces. */
import { AsyncState, GridSkeleton } from "@/components/states/state-views";
import { Panel } from "@/design-system/primitives";
import { BlockView, OrgShell } from "@/features/org/kit";
import { useOrgSection } from "@/hooks/use-org";
import type { OrgPersona } from "@/types/org";
import { useTr } from "@/i18n/provider";

export function OrgSectionPage({
  persona,
  sectionKey,
  title,
  description,
  children,
}: {
  persona: OrgPersona;
  sectionKey: string;
  title: string;
  description: string;
  children?: React.ReactNode;
}) {
  const tr = useTr();
  const section = useOrgSection(persona, sectionKey);

  return (
    <OrgShell persona={persona} title={tr(title)} description={tr(description)}>
      {children}
      <AsyncState query={section} skeleton={<GridSkeleton count={4} />}>
        {(data) => (
          <div className="space-y-8">
            {data.blocks.length ? (
              data.blocks.map((block, index) => (
                <BlockView key={`${block.kind}-${index}`} block={block} />
              ))
            ) : (
              <Panel variant="muted" className="text-sm text-muted-foreground">
                {tr("Nothing to show here yet.")}
              </Panel>
            )}
          </div>
        )}
      </AsyncState>
    </OrgShell>
  );
}
