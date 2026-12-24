/** Generic, data-driven workspace page used by most Client/Business/Enterprise surfaces. */
import { AsyncState, GridSkeleton } from "@/components/states/state-views";
import { Panel } from "@/design-system/primitives";
import { BlockView, OrgShell } from "@/features/org/kit";
import { useOrgSection } from "@/hooks/use-org";
import type { OrgPersona } from "@/types/org";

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
  const section = useOrgSection(persona, sectionKey);

  return (
    <OrgShell persona={persona} title={title} description={description}>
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
                Nothing to show here yet.
              </Panel>
            )}
          </div>
        )}
      </AsyncState>
    </OrgShell>
  );
}
