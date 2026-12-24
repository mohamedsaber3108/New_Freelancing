import { createFileRoute, Link } from "@tanstack/react-router";
import { ArrowLeft } from "lucide-react";

import { Section, meta } from "@/components/marketing/page-kit";
import { AsyncState, GridSkeleton } from "@/components/states/state-views";
import { Button } from "@/components/ui/button";
import { BookingFlow } from "@/features/offering/booking-flow";
import { useExpertProfile } from "@/hooks/use-platform-data";
import { PublicShell } from "@/layouts/public-shell";
import { useTr } from "@/i18n/provider";

export const Route = createFileRoute("/experts/$expertId/book")({
  head: () =>
    meta(
      "Book a consultation",
      "Pick a session type and time, answer a few questions, and get a written recommendation you can act on.",
    ),
  component: BookExpertPage,
});

function BookExpertPage() {
  const tr = useTr();
  const { expertId } = Route.useParams();
  const query = useExpertProfile(expertId);

  return (
    <PublicShell>
      <Section>
        <AsyncState query={query} skeleton={<GridSkeleton count={2} />}>
          {(expert) => (
            <div className="space-y-6">
              <Button asChild variant="ghost" size="sm">
                <Link to="/experts/$expertId" params={{ expertId }}>
                  <ArrowLeft className="size-4 rtl:rotate-180" aria-hidden />
                  {tr("Back to")}{" "}{expert.name}
                </Link>
              </Button>
              <div className="space-y-2">
                <h1 className="text-3xl font-semibold tracking-[-0.03em]">
                  {tr("Book a session with")}{" "}{expert.name}
                </h1>
                <p className="max-w-2xl text-muted-foreground">
                  {tr("Sessions end with a written diagnosis and a recommended path — do it yourself, buy a service, engage a team, or hand over a managed outcome.")}
                </p>
              </div>
              <BookingFlow expert={expert} />
            </div>
          )}
        </AsyncState>
      </Section>
    </PublicShell>
  );
}
