/** Shared create/edit form for productised freelancer services, with pricing intelligence. */
import { MoneyAmount } from "@/design-system/money-amount";
import { useState } from "react";
import { Plus, Sparkles, Trash2 } from "lucide-react";

import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";
import { Panel, Text } from "@/design-system/primitives";
import { AIPanel, Bullets, ConfirmAction, KeyValue, MetricBar, Section, money } from "@/features/freelancer/kit";
import { usePricingIntelligence, useSaveService } from "@/hooks/use-freelancer";
import type { FreelancerService, ServicePackage } from "@/types/freelancer";
import { useTr } from "@/i18n/provider";

type Draft = {
  title: string;
  description: string;
  category: string;
  skills: string;
  deliverables: string;
  requirements: string;
  timeline: string;
  faq: string;
  packages: ServicePackage[];
  addOns: { name: string; price: number; days: number }[];
};

const emptyDraft: Draft = {
  title: "",
  description: "",
  category: "",
  skills: "",
  deliverables: "",
  requirements: "",
  timeline: "",
  faq: "",
  packages: [
    { id: "starter", name: "Starter", price: 1200, deliveryDays: 10, revisions: 1, includes: ["Discovery call"] },
  ],
  addOns: [],
};

const lines = (value: string) => value.split("\n").map((item) => item.trim()).filter(Boolean);

export function ServiceForm({
  mode,
  service,
  starter,
  onSaved,
}: {
  mode: "create" | "edit";
  service?: FreelancerService;
  /** Title and description from a Quick Service template. The price is never prefilled. */
  starter?: { title: string; description: string };
  onSaved?: (saved: FreelancerService) => void;
}) {
  const tr = useTr();
  const [draft, setDraft] = useState<Draft>(() =>
    service
      ? {
          title: service.title,
          description: service.description,
          category: service.category,
          skills: service.skills.join("\n"),
          deliverables: service.deliverables.join("\n"),
          requirements: service.requirements.join("\n"),
          timeline: service.timeline,
          faq: service.faq.map((item) => `${item.q} :: ${item.a}`).join("\n"),
          packages: service.packages,
          addOns: service.addOns,
        }
      : { ...emptyDraft, ...(starter ?? {}) },
  );
  const [touched, setTouched] = useState(false);
  const pricing = usePricingIntelligence();
  const save = useSaveService();

  const set = <K extends keyof Draft>(key: K, value: Draft[K]) => {
    setDraft((current) => ({ ...current, [key]: value }));
  };

  const errors = {
    title: draft.title.trim().length < 6 ? "Give the service a clear name of at least 6 characters." : null,
    description:
      draft.description.trim().length < 40 ? "Describe the outcome in at least 40 characters." : null,
    category: draft.category.trim() ? null : "Choose a category so clients can find this.",
    deliverables: lines(draft.deliverables).length ? null : "List at least one deliverable.",
  };
  const valid = Object.values(errors).every((error) => error === null);

  const payload: Partial<FreelancerService> = {
    ...(service?.id ? { id: service.id } : {}),
    title: draft.title,
    description: draft.description,
    category: draft.category,
    skills: lines(draft.skills),
    deliverables: lines(draft.deliverables),
    requirements: lines(draft.requirements),
    timeline: draft.timeline,
    faq: lines(draft.faq).map((row) => {
      const [q, a] = row.split("::");
      return { q: (q ?? "").trim(), a: (a ?? "").trim() };
    }),
    packages: draft.packages,
    addOns: draft.addOns,
  };

  return (
    <div className="grid gap-6 xl:grid-cols-[minmax(0,1fr)_22rem]">
      <form
        className="space-y-6"
        onSubmit={(event) => {
          event.preventDefault();
          setTouched(true);
          if (!valid) return;
          save.mutate(payload, { onSuccess: (saved) => onSaved?.(saved) });
        }}
        noValidate
      >
        <Section title={tr("The offer")} description={tr("Written as a product a client can buy, not a job application.")}>
          <Panel className="space-y-4">
            <Field
              id="title"
              label={tr("Title")}
              error={touched ? errors.title : null}
              value={draft.title}
              onChange={(value) => set("title", value)}
              placeholder={tr("Conversion-focused checkout redesign")}
            />
            <div className="space-y-1.5">
              <Label htmlFor="description">{tr("Description")}</Label>
              <Textarea
                id="description"
                rows={5}
                value={draft.description}
                onChange={(event) => set("description", event.target.value)}
                aria-invalid={Boolean(touched && errors.description)}
              />
              {touched && errors.description ? <p className="text-sm text-error">{errors.description}</p> : null}
            </div>
            <div className="grid gap-4 sm:grid-cols-2">
              <Field
                id="category"
                label={tr("Category")}
                error={touched ? errors.category : null}
                value={draft.category}
                onChange={(value) => set("category", value)}
                placeholder={tr("Product design")}
              />
              <Field
                id="timeline"
                label={tr("Typical timeline")}
                value={draft.timeline}
                onChange={(value) => set("timeline", value)}
                placeholder={tr("3–5 weeks")}
              />
            </div>
            <TextList id="skills" label={tr("Skills (one per line)")} value={draft.skills} onChange={(v) => set("skills", v)} />
            <TextList
              id="deliverables"
              label={tr("Deliverables (one per line)")}
              value={draft.deliverables}
              onChange={(v) => set("deliverables", v)}
              error={touched ? errors.deliverables : null}
            />
            <TextList
              id="requirements"
              label={tr("What you need from the client (one per line)")}
              value={draft.requirements}
              onChange={(v) => set("requirements", v)}
            />
            <TextList
              id="faq"
              label={tr("FAQ (one per line, question :: answer)")}
              value={draft.faq}
              onChange={(v) => set("faq", v)}
            />
          </Panel>
        </Section>

        <Section title={tr("Packages")} description={tr("Give clients a small, honest set of choices.")}>
          <div className="space-y-3">
            {draft.packages.map((pkg, index) => (
              <Panel key={pkg.id} className="space-y-3">
                <div className="grid gap-3 sm:grid-cols-4">
                  <Field
                    id={`pkg-name-${index}`}
                    label={tr("Name")}
                    value={pkg.name}
                    onChange={(value) =>
                      set(
                        "packages",
                        draft.packages.map((item, i) => (i === index ? { ...item, name: value } : item)),
                      )
                    }
                  />
                  <NumberField
                    id={`pkg-price-${index}`}
                    label={tr("Price")}
                    value={pkg.price}
                    onChange={(value) =>
                      set(
                        "packages",
                        draft.packages.map((item, i) => (i === index ? { ...item, price: value } : item)),
                      )
                    }
                  />
                  <NumberField
                    id={`pkg-days-${index}`}
                    label={tr("Delivery days")}
                    value={pkg.deliveryDays}
                    onChange={(value) =>
                      set(
                        "packages",
                        draft.packages.map((item, i) => (i === index ? { ...item, deliveryDays: value } : item)),
                      )
                    }
                  />
                  <NumberField
                    id={`pkg-rev-${index}`}
                    label={tr("Revisions")}
                    value={pkg.revisions}
                    onChange={(value) =>
                      set(
                        "packages",
                        draft.packages.map((item, i) => (i === index ? { ...item, revisions: value } : item)),
                      )
                    }
                  />
                </div>
                <TextList
                  id={`pkg-includes-${index}`}
                  label={tr("Includes (one per line)")}
                  value={pkg.includes.join("\n")}
                  onChange={(value) =>
                    set(
                      "packages",
                      draft.packages.map((item, i) => (i === index ? { ...item, includes: lines(value) } : item)),
                    )
                  }
                />
                {draft.packages.length > 1 ? (
                  <Button
                    type="button"
                    size="sm"
                    variant="ghost"
                    onClick={() => set("packages", draft.packages.filter((_, i) => i !== index))}
                  >
                    <Trash2 className="size-4" aria-hidden />
                    {tr("Remove package")}
                  </Button>
                ) : null}
              </Panel>
            ))}
            <Button
              type="button"
              variant="outline"
              size="sm"
              onClick={() =>
                set("packages", [
                  ...draft.packages,
                  {
                    id: `pkg-${draft.packages.length + 1}`,
                    name: "New package",
                    price: 2500,
                    deliveryDays: 14,
                    revisions: 2,
                    includes: [],
                  },
                ])
              }
            >
              <Plus className="size-4" aria-hidden />
              {tr("Add package")}
            </Button>
          </div>
        </Section>

        <div className="flex flex-wrap items-center gap-3">
          <ConfirmAction
            trigger={
              <Button type="button" disabled={save.isPending}>
                {mode === "create" ? tr("Publish service") : tr("Save and republish")}
              </Button>
            }
            title={mode === "create" ? tr("Publish this service") : tr("Republish this service")}
            description={tr("A published service is visible to clients and can be bought at the prices shown here.")}
            details={[
              { label: "Title", value: draft.title || "Untitled" },
              { label: "Packages", value: `${draft.packages.length}` },
              { label: "From", value: <MoneyAmount amount={Math.min(...draft.packages.map((p) => p.price))} currency="USD" maximumFractionDigits={0} /> },
            ]}
            acknowledgement={tr("I confirm the scope and prices are correct and can be shown publicly.")}
            confirmLabel={mode === "create" ? tr("Publish") : tr("Republish")}
            pending={save.isPending}
            onConfirm={() => {
              setTouched(true);
              if (!valid) return;
              save.mutate({ ...payload, status: "published" }, { onSuccess: (saved) => onSaved?.(saved) });
            }}
          />
          <Button type="submit" variant="outline" disabled={save.isPending}>
            {save.isPending ? tr("Saving…") : tr("Save draft")}
          </Button>
          {!valid && touched ? <p className="text-sm text-error">{tr("Fix the highlighted fields first.")}</p> : null}
          {save.isError ? (
            <p className="text-sm text-error">
              {tr("Saving failed.")}{" "}
              <Button type="button" variant="link" className="h-auto p-0 align-baseline text-inherit underline" onClick={() => save.reset()}>
                {tr("Try again")}
              </Button>
            </p>
          ) : null}
          {save.isSuccess ? <p className="text-sm text-success">{tr("Service saved.")}</p> : null}
        </div>
      </form>

      <div className="space-y-4">
        <AIPanel title={tr("AI-assisted generation")}>
          <p className="text-sm text-muted-foreground">
            {tr("Start from your past work. The assistant fills the description, deliverables and FAQ; you edit everything.")}
          </p>
          <Button
            type="button"
            size="sm"
            variant="outline"
            onClick={() =>
              setDraft((current) => ({
                ...current,
                description:
                  current.description ||
                  "A focused engagement that diagnoses where the current experience loses users, redesigns the critical path, and hands over a tested, measurable improvement with clear before-and-after numbers.",
                deliverables: current.deliverables || "Audit of the current flow\nRedesigned screens\nPrototype\nHandover with metrics",
                requirements: current.requirements || "Access to analytics\nA decision maker for weekly reviews",
                faq: current.faq || "How fast can you start? :: Usually within a week.",
              }))
            }
          >
            <Sparkles className="size-4" aria-hidden />
            {tr("Suggest content")}
          </Button>
        </AIPanel>

        <Panel className="space-y-4">
          <Text token="label">{tr("Pricing intelligence")}</Text>
          <Button
            type="button"
            size="sm"
            variant="outline"
            disabled={pricing.isPending}
            onClick={() =>
              pricing.mutate({
                title: draft.title,
                base: draft.packages[0]?.price ?? 1500,
              })
            }
          >
            {pricing.isPending ? tr("Checking market…") : tr("Get a recommendation")}
          </Button>
          {pricing.isError ? (
            <p className="text-sm text-error">
              {tr("Could not reach pricing data.")}{" "}
              <Button type="button" variant="link" className="h-auto p-0 align-baseline text-inherit underline" onClick={() => pricing.reset()}>
                {tr("Retry")}
              </Button>
            </p>
          ) : null}
          {pricing.data ? (
            <div className="space-y-4">
              <KeyValue
                items={[
                  {
                    label: tr("Suggested range"),
                    value: `${money(pricing.data.suggestedRange.min)} – ${money(pricing.data.suggestedRange.max)}`,
                  },
                  { label: "Recommended", value: <MoneyAmount amount={pricing.data.recommended} currency="USD" maximumFractionDigits={0} /> },
                  { label: tr("Market percentile"), value: `${pricing.data.marketPercentile}th` },
                  { label: tr("Historic win rate"), value: `${pricing.data.historicalWinRatePct}%` },
                ]}
              />
              <MetricBar label={tr("Demand")} value={pricing.data.demandIndex} />
              <MetricBar label={tr("Complexity")} value={pricing.data.complexityIndex} />
              <MetricBar label={tr("Urgency")} value={pricing.data.urgencyIndex} />
              <MetricBar label={tr("Your availability")} value={pricing.data.availabilityIndex} />
              <Bullets items={pricing.data.drivers.map((d) => `${d.label}: ${d.effect}`)} />
              <p className="text-sm text-muted-foreground">{pricing.data.reasoning}</p>
              <Button
                type="button"
                size="sm"
                onClick={() =>
                  set(
                    "packages",
                    draft.packages.map((item, index) =>
                      index === 0 ? { ...item, price: pricing.data!.recommended } : item,
                    ),
                  )
                }
              >
                {tr("Use")}{" "}<MoneyAmount amount={pricing.data.recommended} currency={"USD"} maximumFractionDigits={0} />
              </Button>
              <p className="text-xs text-muted-foreground">
                {tr("This is a suggestion. Your price is always yours to set.")}
              </p>
            </div>
          ) : null}
        </Panel>
      </div>
    </div>
  );
}

function Field({
  id,
  label,
  value,
  onChange,
  placeholder,
  error,
}: {
  id: string;
  label: string;
  value: string;
  onChange: (value: string) => void;
  placeholder?: string;
  error?: string | null;
}) {
  const tr = useTr();
  return (
    <div className="space-y-1.5">
      <Label htmlFor={id}>{tr(label)}</Label>
      <Input
        id={id}
        value={value}
        placeholder={placeholder ?? ""}
        aria-invalid={Boolean(error)}
        onChange={(event) => onChange(event.target.value)}
      />
      {error ? <p className="text-sm text-error">{error}</p> : null}
    </div>
  );
}

function NumberField({
  id,
  label,
  value,
  onChange,
}: {
  id: string;
  label: string;
  value: number;
  onChange: (value: number) => void;
}) {
  const tr = useTr();
  return (
    <div className="space-y-1.5">
      <Label htmlFor={id}>{tr(label)}</Label>
      <Input id={id} type="number" min={0} value={value} onChange={(event) => onChange(Number(event.target.value))} />
    </div>
  );
}

function TextList({
  id,
  label,
  value,
  onChange,
  error,
}: {
  id: string;
  label: string;
  value: string;
  onChange: (value: string) => void;
  error?: string | null;
}) {
  const tr = useTr();
  return (
    <div className="space-y-1.5">
      <Label htmlFor={id}>{tr(label)}</Label>
      <Textarea
        id={id}
        rows={4}
        value={value}
        aria-invalid={Boolean(error)}
        onChange={(event) => onChange(event.target.value)}
      />
      {error ? <p className="text-sm text-error">{error}</p> : null}
    </div>
  );
}
