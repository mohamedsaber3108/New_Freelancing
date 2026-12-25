/** Customise a productised service and see the price move as you do. */
import { useMemo, useState } from "react";
import { useNavigate } from "@tanstack/react-router";
import { Check, Clock, Minus, Plus } from "lucide-react";

import { useEngagementStore } from "@/stores/engagement-store";

import { Panel, PriceDisplay, Text } from "@/design-system/primitives";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Checkbox } from "@/components/ui/checkbox";
import { Label } from "@/components/ui/label";
import { Slider } from "@/components/ui/slider";
import { Textarea } from "@/components/ui/textarea";
import { cn } from "@/lib/utils";
import type { ServiceOffering, ServicePackage } from "@/types/offering";
import { useTr } from "@/i18n/provider";

export type ServiceEstimate = {
  packageId: ServicePackage["id"];
  units: number;
  addons: string[];
  speed: "rush" | "standard" | "extended";
  requirements: string;
  total: number;
  deliveryDays: number;
  lines: { label: string; amount: number }[];
};

export function estimateService(
  offering: ServiceOffering,
  input: { packageId: ServicePackage["id"]; units: number; addons: string[]; speed: ServiceEstimate["speed"] },
): Pick<ServiceEstimate, "total" | "deliveryDays" | "lines"> {
  const pkg = offering.packages.find((p) => p.id === input.packageId) ?? offering.packages[0]!;
  const lines: { label: string; amount: number }[] = [
    { label: `${pkg.name} package`, amount: pkg.price.amount },
  ];

  const extraUnits = Math.max(0, input.units - 1);
  if (extraUnits > 0) {
    lines.push({
      label: `${extraUnits} extra ${offering.customization.unitLabel}`,
      amount: extraUnits * offering.customization.unitPrice.amount,
    });
  }

  let deliveryDays = pkg.deliveryDays + Math.ceil(extraUnits * 1.5);

  for (const addonId of input.addons) {
    const addon = offering.addons.find((a) => a.id === addonId);
    if (!addon) continue;
    lines.push({ label: addon.label, amount: addon.price.amount });
    deliveryDays += addon.deliveryDays;
  }

  const subtotal = lines.reduce((sum, line) => sum + line.amount, 0);
  if (input.speed === "rush") {
    const surcharge = Math.round((subtotal * offering.customization.rushSurchargePct) / 100);
    lines.push({ label: `Priority delivery (+${offering.customization.rushSurchargePct}%)`, amount: surcharge });
    deliveryDays = Math.max(3, Math.round(deliveryDays * 0.65));
  }
  if (input.speed === "extended") {
    const discount = -Math.round((subtotal * offering.customization.extendedDiscountPct) / 100);
    lines.push({ label: `Relaxed timeline (−${offering.customization.extendedDiscountPct}%)`, amount: discount });
    deliveryDays = Math.round(deliveryDays * 1.4);
  }

  return {
    total: lines.reduce((sum, line) => sum + line.amount, 0),
    deliveryDays: Math.max(2, deliveryDays),
    lines,
  };
}

export function PackagePicker({
  offering,
  value,
  onChange,
}: {
  offering: ServiceOffering;
  value: ServicePackage["id"];
  onChange: (id: ServicePackage["id"]) => void;
}) {
  const tr = useTr();
  return (
    <div className="grid gap-4 md:grid-cols-3" role="radiogroup" aria-label={tr("Service packages")}>
      {offering.packages.map((pkg) => {
        const selected = pkg.id === value;
        return (
          <button
            key={pkg.id}
            type="button"
            role="radio"
            aria-checked={selected}
            onClick={() => onChange(pkg.id)}
            className={cn(
              "focus-ring flex h-full flex-col gap-3 rounded-xl border p-5 text-start transition-colors",
              selected ? "border-primary bg-primary/5" : "border-border bg-card hover:border-primary/40",
            )}
          >
            <div className="flex items-center justify-between">
              <span className="text-sm font-semibold">{tr(pkg.name)}</span>
              {selected ? <Check className="size-4 text-primary" aria-hidden /> : null}
            </div>
            <PriceDisplay price={pkg.price} />
            <p className="text-xs text-muted-foreground">{pkg.summary}</p>
            <p className="inline-flex items-center gap-1.5 text-xs text-muted-foreground">
              <Clock className="size-3.5" aria-hidden />
              {pkg.deliveryDays}{" "}{tr("days")}{" · "}{pkg.revisions}{" "}{tr("revisions")}
            </p>
            <ul className="mt-auto space-y-1.5 text-xs">
              {pkg.deliverables.map((entry) => (
                <li key={entry} className="flex gap-2">
                  <Check className="mt-0.5 size-3.5 shrink-0 text-success" aria-hidden />
                  {entry}
                </li>
              ))}
            </ul>
          </button>
        );
      })}
    </div>
  );
}

export function ServiceCustomizer({
  offering,
  packageId,
  onPackageChange,
}: {
  offering: ServiceOffering;
  packageId: ServicePackage["id"];
  onPackageChange: (id: ServicePackage["id"]) => void;
}) {
  const tr = useTr();
  const [units, setUnits] = useState(1);
  const [addons, setAddons] = useState<string[]>([]);
  const [speed, setSpeed] = useState<ServiceEstimate["speed"]>("standard");
  const [requirements, setRequirements] = useState("");

  const estimate = useMemo(
    () => estimateService(offering, { packageId, units, addons, speed }),
    [offering, packageId, units, addons, speed],
  );

  const toggleAddon = (id: string) =>
    setAddons((prev) => (prev.includes(id) ? prev.filter((entry) => entry !== id) : [...prev, id]));

  const navigate = useNavigate();
  const { setContract, setCheckout, acceptContract, setSeed } = useEngagementStore();

  /** Turn the live estimate into a contract + checkout so a listing can be hired directly. */
  const buyScope = () => {
    const pkg = offering.packages.find((entry) => entry.id === packageId) ?? offering.packages[0]!;
    const currency = pkg.price.currency ?? "USD";
    const dueOn = (days: number) =>
      new Date(Date.now() + days * 86_400_000).toISOString().slice(0, 10);
    const half = Math.round(estimate.total / 2);
    const milestones = [
      {
        name: "Kickoff and scope lock",
        amount: half,
        due: dueOn(Math.max(3, Math.round(estimate.deliveryDays / 2))),
        acceptance: "Scope, inputs and success criteria confirmed in writing.",
      },
      {
        name: "Final delivery",
        amount: estimate.total - half,
        due: dueOn(estimate.deliveryDays),
        acceptance: "All listed deliverables accepted against the written criteria.",
      },
    ];
    const reference = `SVC-${offering.id.toUpperCase().slice(-4)}-${String(Date.now()).slice(-4)}`;
    const platformFee = Math.round(estimate.total * 0.05);
    const taxes = Math.round(estimate.total * 0.05);

    setContract({
      id: reference,
      reference,
      providerName: offering.provider.name,
      engagement: offering.title,
      scope: [
        `${pkg.name} package of ${offering.title}`,
        `${units} ${offering.customization.unitLabel}`,
        ...(requirements ? [requirements] : []),
      ],
      deliverables: offering.deliverables,
      timeline: `~${estimate.deliveryDays} days`,
      milestones,
      payment: "Milestone based, funded into Payment Protection before work starts.",
      ip: "All delivered work transfers to the client on final acceptance.",
      confidentiality: "Both sides keep shared material confidential.",
      cancellation: "Cancel before kickoff for a full refund of unearned funds.",
      acceptance: "Each milestone is accepted against its written criteria.",
      changePolicy: "Scope changes are priced and agreed before work continues.",
      currency,
      total: estimate.total,
    });
    acceptContract(false);
    setCheckout({
      id: `CO-${reference}`,
      providerName: offering.provider.name,
      engagement: offering.title,
      scopeSummary: `${pkg.name} · ${units} ${offering.customization.unitLabel} · ${speed} timeline`,
      milestones: milestones.map(({ name, amount, due }) => ({ name, amount, due })),
      currency,
      subtotal: estimate.total,
      platformFee,
      taxes,
      total: estimate.total + platformFee + taxes,
      paymentProtection: [
        "Funds stay protected until you accept each milestone.",
        "Revision rounds are included as listed in the package.",
        "Disputes are reviewed before any release.",
      ],
      refundPolicy: "Unearned funds are refunded in full if the engagement ends before delivery.",
      fundingMethods: [
        { id: "card", label: "Card", detail: "Charged immediately into Payment Protection." },
        { id: "transfer", label: tr("Bank transfer"), detail: "Clears in 1–2 business days." },
      ],
    });
    void navigate({ to: "/checkout" });
  };

  const sendCustomRequest = () => {
    setSeed(
      requirements.trim() ||
        `I need ${offering.title} (${offering.category}) delivered in about ${estimate.deliveryDays} days.`,
    );
    void navigate({ to: "/discover" });
  };


  return (
    <div className="grid gap-6 lg:grid-cols-[minmax(0,1fr)_22rem]">
      <div className="space-y-6">
        <div className="space-y-3">
          <Text token="label">{tr("Scope")}</Text>
          <PackagePicker offering={offering} value={packageId} onChange={onPackageChange} />
        </div>

        <Panel padding="lg" className="space-y-5">
          <div className="space-y-2">
            <Label htmlFor="units">
              {tr("Quantity")}{" — "}{units} {offering.customization.unitLabel}
            </Label>
            <div className="flex items-center gap-3">
              <Button
                type="button"
                size="icon"
                variant="outline"
                aria-label={tr("Decrease quantity")}
                onClick={() => setUnits((value) => Math.max(1, value - 1))}
              >
                <Minus className="size-4" aria-hidden />
              </Button>
              <Slider
                id="units"
                aria-label={tr("Units")}
                value={[units]}
                min={1}
                max={offering.customization.maxUnits}
                step={1}
                onValueChange={([next]) => setUnits(next ?? 1)}
                className="flex-1"
              />
              <Button
                type="button"
                size="icon"
                variant="outline"
                aria-label={tr("Increase quantity")}
                onClick={() => setUnits((value) => Math.min(offering.customization.maxUnits, value + 1))}
              >
                <Plus className="size-4" aria-hidden />
              </Button>
            </div>
            <p className="text-xs text-muted-foreground">
              {tr("Each extra")}{" "}{offering.customization.unitLabel.replace(/s$/, "")}{" "}{tr("adds $")}
              {offering.customization.unitPrice.amount.toLocaleString()}{" "}{tr("and about a day and a half.")}
            </p>
          </div>

          <div className="space-y-2">
            <Text token="label">{tr("Timeline")}</Text>
            <div className="flex flex-wrap gap-2">
              {(["rush", "standard", "extended"] as const).map((option) => (
                <Button
                  key={option}
                  type="button"
                  size="sm"
                  variant={speed === option ? "default" : "outline"}
                  aria-pressed={speed === option}
                  onClick={() => setSpeed(option)}
                >
                  {option === "rush" ? tr("Priority") : option === "standard" ? tr("Standard") : tr("Relaxed")}
                </Button>
              ))}
            </div>
          </div>

          <div className="space-y-2">
            <Text token="label">{tr("Add-ons")}</Text>
            <div className="grid gap-2 sm:grid-cols-2">
              {offering.addons.map((addon) => (
                <label
                  key={addon.id}
                  className="flex cursor-pointer items-start gap-3 rounded-lg border border-border p-3 text-sm"
                >
                  <Checkbox
                    checked={addons.includes(addon.id)}
                    onCheckedChange={() => toggleAddon(addon.id)}
                    aria-label={tr(addon.label)}
                  />
                  <span className="space-y-0.5">
                    <span className="block font-medium">{tr(addon.label)}</span>
                    <span className="block text-xs text-muted-foreground">{tr(addon.description)}</span>
                    <span className="block text-xs">+${addon.price.amount.toLocaleString()}</span>
                  </span>
                </label>
              ))}
            </div>
          </div>

          <div className="space-y-2">
            <Label htmlFor="requirements">{tr("Requirements and context")}</Label>
            <Textarea
              id="requirements"
              value={requirements}
              onChange={(event) => setRequirements(event.target.value)}
              placeholder={tr("Anything that changes the scope: systems, constraints, deadlines, who signs off.")}
              rows={4}
            />
          </div>
        </Panel>
      </div>

      <Panel padding="lg" className="h-fit space-y-4 lg:sticky lg:top-32" aria-live="polite">
        <Text token="label">{tr("Live estimate")}</Text>
        <p className="text-3xl font-semibold tracking-[-0.02em]">
          ${estimate.total.toLocaleString()}
        </p>
        <Badge variant="secondary" className="text-[11px]">
          <Clock className="size-3.5" aria-hidden />
          {tr("Delivered in ~")}{estimate.deliveryDays}{" "}{tr("days")}
        </Badge>
        <ul className="space-y-1.5 border-t border-border pt-4 text-sm">
          {estimate.lines.map((line) => (
            <li key={line.label} className="flex justify-between gap-3">
              <span className="text-muted-foreground">{tr(line.label)}</span>
              <span className={cn(line.amount < 0 && "text-success")}>
                {line.amount < 0 ? "−" : ""}${Math.abs(line.amount).toLocaleString()}
              </span>
            </li>
          ))}
        </ul>
        <div className="grid gap-2 pt-2">
          <Button type="button" size="lg" onClick={buyScope}>
            {tr("Buy this scope")}
          </Button>
          <Button type="button" variant="outline" onClick={sendCustomRequest}>
            {tr("Send as a custom request")}
          </Button>
        </div>
        <p className="text-xs text-muted-foreground">
          {tr("Funds are held until the deliverable is accepted against the written criteria.")}
        </p>
      </Panel>
    </div>
  );
}
