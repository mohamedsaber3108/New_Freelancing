import { createFileRoute, Link } from "@tanstack/react-router";
import { useState } from "react";
import { BadgeCheck, Eye, Plus } from "lucide-react";

import { UppyUploader, type UploadedFile } from "@/components/files/uppy-uploader";
import { meta } from "@/components/marketing/page-kit";
import { AsyncState, GridSkeleton } from "@/components/states/state-views";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";
import { Panel } from "@/design-system/primitives";
import { PortfolioImportPanel } from "@/features/freelancer/growth";
import { FreelancerShell, KeyValue, Section } from "@/features/freelancer/kit";
import { usePortfolio } from "@/hooks/use-freelancer";
import { useI18n } from "@/i18n/provider";

export const Route = createFileRoute("/freelancer/portfolio")({
  head: () =>
    meta("Portfolio — USAM freelancer", "Proof of work with outcome metrics, verification and a public preview."),
  component: PortfolioPage,
});

function PortfolioPage() {
  const portfolio = usePortfolio();
  const { tr } = useI18n();
  const [images, setImages] = useState<UploadedFile[]>([]);
  const [adding, setAdding] = useState(false);
  const [title, setTitle] = useState("");
  const [summary, setSummary] = useState("");
  const [added, setAdded] = useState<string[]>([]);
  const [touched, setTouched] = useState(false);

  const titleError = title.trim().length < 4 ? "Give the piece a title of at least 4 characters." : null;

  return (
    <FreelancerShell
      title={tr("Portfolio")}
      description={tr("Evidence beats adjectives — every piece carries a measured result.")}
      actions={
        <div className="flex gap-2">
          <Button asChild size="sm" variant="outline">
            <Link to="/freelancer/case-studies">{tr("Case studies")}</Link>
          </Button>
          <Button size="sm" onClick={() => setAdding((v) => !v)}>
            <Plus className="size-4" aria-hidden />
            {tr("Add work")}
          </Button>
        </div>
      }
    >
      <PortfolioImportPanel />

      {adding ? (
        <Panel className="space-y-4">
          <h2 className="text-sm font-semibold">{tr("New portfolio piece")}</h2>
          <div className="space-y-1.5">
            <Label htmlFor="pf-title">{tr("Title")}</Label>
            <Input
              id="pf-title"
              value={title}
              aria-invalid={Boolean(touched && titleError)}
              onChange={(event) => setTitle(event.target.value)}
            />
            {touched && titleError ? <p className="text-sm text-error">{titleError}</p> : null}
          </div>
          <div className="space-y-1.5">
            <Label htmlFor="pf-summary">{tr("What changed for the client?")}</Label>
            <Textarea id="pf-summary" rows={3} value={summary} onChange={(event) => setSummary(event.target.value)} />
          </div>
          <div className="space-y-1.5">
            <UppyUploader
              scope="portfolio"
              label={tr("Upload images")}
              onUploaded={(done) => setImages((current) => [...current, ...done])}
            />
            {images.length ? <p className="text-xs text-muted-foreground">{images.map((f) => f.name).join(", ")}</p> : null}
          </div>
          <div className="flex gap-2">
            <Button
              onClick={() => {
                setTouched(true);
                if (titleError) return;
                setAdded((current) => [...current, title]);
                setTitle("");
                setSummary("");
                setImages([]);
                setTouched(false);
                setAdding(false);
              }}
            >
              {tr("Save piece")}
            </Button>
            <Button variant="ghost" onClick={() => setAdding(false)}>
              {tr("Cancel")}
            </Button>
          </div>
        </Panel>
      ) : null}

      {added.length ? (
        <Panel variant="brand" className="text-sm">
          {tr("Added in this session")}{": "}{added.join(", ")}{". "}{tr("Publish from the public preview when you are ready.")}
        </Panel>
      ) : null}

      <AsyncState query={portfolio} skeleton={<GridSkeleton count={3} />} isEmpty={(d) => d.results.length === 0}>
        {(data) => (
          <Section
            title={tr("Published work")}
            description={tr("This is what clients see on your public profile.")}
            action={
              <Button asChild size="sm" variant="outline">
                <Link to="/talent">
                  <Eye className="size-4" aria-hidden />
                  {tr("Public preview")}
                </Link>
              </Button>
            }
          >
            <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
              {data.results.map((item) => (
                <Panel key={item.id} className="space-y-3">
                  <div className="bg-grid-fine flex aspect-video items-end overflow-hidden rounded-lg border border-border bg-muted/60 p-4">
                    <span className="text-xs font-medium uppercase tracking-[0.14em] text-muted-foreground">
                      {item.cover}
                    </span>
                  </div>
                  <div className="flex items-start justify-between gap-2">
                    <div>
                      <h3 className="text-sm font-semibold">{tr(item.title)}</h3>
                      <p className="text-xs text-muted-foreground">
                        {item.client} · {item.year}
                      </p>
                    </div>
                    {item.verified ? (
                      <Badge variant="outline" className="gap-1 border-success/40 text-success">
                        <BadgeCheck className="size-3" aria-hidden />
                        {tr("Verified")}
                      </Badge>
                    ) : null}
                  </div>
                  <p className="text-sm text-muted-foreground">{item.summary}</p>
                  <KeyValue items={item.outcomes.map((o) => ({ label: o.metric, value: o.value }))} />
                  <div className="flex flex-wrap gap-2">
                    {item.skills.map((skill) => (
                      <Badge key={skill} variant="outline">
                        {tr(skill)}
                      </Badge>
                    ))}
                  </div>
                </Panel>
              ))}
            </div>
          </Section>
        )}
      </AsyncState>
    </FreelancerShell>
  );
}
