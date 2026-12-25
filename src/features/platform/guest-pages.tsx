/** What /trust-center and /support show to a visitor without an account. */
import { Link } from "@tanstack/react-router";

import { FeatureGrid, PageHero, Section, SectionIntro } from "@/components/marketing/page-kit";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { trustPillars } from "@/features/marketing/content";
import { useI18n } from "@/i18n/provider";
import { PublicShell } from "@/layouts/public-shell";

function SignInLink({ back }: { back: string }) {
  const { tr } = useI18n();
  return (
    <Button asChild size="lg" className="mt-8">
      <a href={`/login?redirect=${encodeURIComponent(back)}`}>{tr("Sign in")}</a>
    </Button>
  );
}

export function GuestTrustPage() {
  const { tr } = useI18n();
  return (
    <PublicShell>
      <PageHero
        eyebrow={tr("Trust")}
        title={tr("How we check people and protect money")}
        body={tr("Sign in to see your own verification and trust score.")}
      >
        <SignInLink back="/trust-center" />
      </PageHero>
      <Section>
        <FeatureGrid items={trustPillars} />
      </Section>
    </PublicShell>
  );
}

const PLACES = [
  { to: "/help", title: "Help centre", body: "Read the answers our team has published." },
  { to: "/contact", title: "Contact us", body: "Send a message without an account." },
  { to: "/status", title: "Platform status", body: "See if a service has a problem now." },
] as const;

export function GuestSupportPage() {
  const { tr } = useI18n();
  return (
    <PublicShell>
      <PageHero
        eyebrow={tr("Support")}
        title={tr("How can we help?")}
        body={tr("Sign in to open a ticket and follow its answer.")}
      >
        <SignInLink back="/support" />
      </PageHero>
      <Section>
        <SectionIntro title={tr("Without an account")} />
        <ul className="mt-8 grid gap-4 md:grid-cols-3">
          {PLACES.map((place) => (
            <li key={place.to}>
              <Link to={place.to} className="focus-ring block h-full rounded-lg">
                <Card className="h-full rounded-lg border-border p-5 shadow-none">
                  <p className="font-medium">{tr(place.title)}</p>
                  <p className="mt-1 text-sm text-muted-foreground">{tr(place.body)}</p>
                </Card>
              </Link>
            </li>
          ))}
        </ul>
      </Section>
    </PublicShell>
  );
}
