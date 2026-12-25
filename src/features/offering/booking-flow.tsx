/** Book a consultation: pick a session, a time, answer pre-call questions. */
import { useState } from "react";
import { Link } from "@tanstack/react-router";
import { CalendarCheck, Check, Loader2, RefreshCw, Video } from "lucide-react";

import { Panel, PriceDisplay, Text } from "@/design-system/primitives";
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";
import { useCreateBooking } from "@/hooks/use-platform-data";
import { useI18n } from "@/i18n/provider";
import { cn } from "@/lib/utils";
import { METERING } from "@/features/buying/buying-logic";
import { buyingFor } from "@/i18n/buying";
import type { BookingConfirmation, ExpertProfile } from "@/types/offering";
import { useTr } from "@/i18n/provider";

export function BookingFlow({ expert }: { expert: ExpertProfile }) {
  const { tr, locale } = useI18n();
  const firstType = expert.consultationTypes[0];
  const [typeId, setTypeId] = useState(firstType?.id ?? "");
  const [slot, setSlot] = useState<{ id: string; date: string; time: string } | null>(null);
  const [answers, setAnswers] = useState<Record<string, string>>({});
  const [email, setEmail] = useState("");
  const [metering, setMetering] = useState<"per_slot" | "per_minute">("per_slot");
  const [errors, setErrors] = useState<Record<string, string>>({});
  const [confirmation, setConfirmation] = useState<BookingConfirmation | null>(null);
  const booking = useCreateBooking();

  const selectedType = expert.consultationTypes.find((type) => type.id === typeId) ?? firstType;

  const validate = () => {
    const next: Record<string, string> = {};
    if (!typeId) next["type"] = "Choose a session type.";
    if (!slot) next["slot"] = "Choose a time that works for you.";
    if (!email.trim()) next["email"] = "We need an email to send the invite.";
    else if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) next["email"] = "That email address looks incomplete.";
    for (const question of expert.preCallQuestions) {
      if (!answers[question.id]?.trim()) next[question.id] = "Please answer before booking.";
    }
    setErrors(next);
    return Object.keys(next).length === 0;
  };

  const submit = async () => {
    if (!validate() || !slot || !selectedType) return;
    try {
      const result = await booking.mutateAsync({
        expertId: expert.id,
        consultationTypeId: selectedType.id,
        slotId: slot.id,
        date: slot.date,
        time: slot.time,
        answers,
        email,
        metering,
      });
      setConfirmation(result);
    } catch {
      /* surfaced through booking.isError below */
    }
  };

  if (confirmation) {
    return (
      <Panel padding="lg" className="mx-auto max-w-2xl space-y-5" role="status">
        <div className="flex items-center gap-3">
          <span className="rounded-full bg-success/10 p-2 text-success">
            <CalendarCheck className="size-5" aria-hidden />
          </span>
          <div>
            <h2 className="text-lg font-semibold">{tr("Session booked")}</h2>
            <p className="text-sm text-muted-foreground">{tr("Reference")}{" "}{confirmation.reference}</p>
          </div>
        </div>
        <dl className="grid gap-4 sm:grid-cols-2 text-sm">
          <Row label={tr("Expert")} value={confirmation.expertName} />
          <Row label={tr("Session")} value={confirmation.consultationType} />
          <Row label={tr("When")} value={`${confirmation.date} at ${confirmation.time} (${confirmation.timezone})`} />
          <Row label={tr("Length")} value={`${confirmation.durationMinutes} minutes`} />
        </dl>
        {confirmation.paymentRequired ? (
          <p className="text-sm">
            {tr("The slot is held for you. Nothing was charged yet. Pay from My consultations to confirm it and get the call link.")}
          </p>
        ) : null}
        {confirmation.agenda.length ? (
        <div className="space-y-2">
          <Text token="label">{tr("Agenda")}</Text>
          <ul className="space-y-1.5 text-sm">
            {confirmation.agenda.map((item) => (
              <li key={item} className="flex gap-2">
                <Check className="mt-0.5 size-4 shrink-0 text-success" aria-hidden />
                {tr(item)}
              </li>
            ))}
          </ul>
        </div>
        ) : null}
        {confirmation.joinInstructions ? (
          <p className="text-sm text-muted-foreground">{confirmation.joinInstructions}</p>
        ) : null}
        <div className="flex flex-wrap gap-2">
          {confirmation.meetingUrl ? (
            <Button asChild>
              <a href={confirmation.meetingUrl} target="_blank" rel="noreferrer">
                <Video className="size-4" aria-hidden />
                {tr("Join link")}
              </a>
            </Button>
          ) : null}
          {confirmation.paymentRequired ? (
            <Button asChild>
              <Link to="/client/consultations">{tr("My consultations")}</Link>
            </Button>
          ) : null}
          <Button variant="outline" onClick={() => setConfirmation(null)}>
            {tr("Book another session")}
          </Button>
        </div>
      </Panel>
    );
  }

  return (
    <div className="grid gap-6 lg:grid-cols-[minmax(0,1fr)_20rem]">
      <div className="space-y-6">
        <Panel padding="lg" className="space-y-3">
          <Text token="label">{tr("1. Session type")}</Text>
          <div className="grid gap-3 md:grid-cols-3" role="radiogroup" aria-label={tr("Session type")}>
            {expert.consultationTypes.map((type) => (
              <button
                key={type.id}
                type="button"
                role="radio"
                aria-checked={type.id === typeId}
                onClick={() => setTypeId(type.id)}
                className={cn(
                  "focus-ring rounded-xl border p-4 text-start transition-colors",
                  type.id === typeId ? "border-primary bg-primary/5" : "border-border hover:border-primary/40",
                )}
              >
                <span className="block text-sm font-medium">{tr(type.label)}</span>
                <span className="block text-xs text-muted-foreground">
                  {type.durationMinutes}{" "}{tr("min · $")}{type.price.amount.toLocaleString()}
                </span>
              </button>
            ))}
          </div>
          <FieldError message={errors["type"]} />
        </Panel>

        <Panel padding="lg" className="space-y-3">
          <Text token="label">{tr("2. Time")}</Text>
          <div className="grid gap-4 sm:grid-cols-3 lg:grid-cols-5">
            {expert.availability.map((day) => (
              <div key={day.date} className="space-y-2">
                <p className="text-sm font-medium">{tr(day.label)}</p>
                <div className="space-y-1.5">
                  {day.slots.map((entry) => (
                    <Button
                      key={entry.id}
                      type="button"
                      size="sm"
                      variant={slot?.id === entry.id ? "default" : "outline"}
                      disabled={entry.taken}
                      aria-pressed={slot?.id === entry.id}
                      className="w-full"
                      onClick={() => setSlot({ id: entry.id, date: day.label, time: entry.time })}
                    >
                      {entry.time}
                    </Button>
                  ))}
                </div>
              </div>
            ))}
          </div>
          <FieldError message={errors["slot"]} />
        </Panel>

        <Panel padding="lg" className="space-y-4">
          <Text token="label">{tr("3. Before the call")}</Text>
          {expert.preCallQuestions.map((question) => (
            <div key={question.id} className="space-y-1.5">
              <Label htmlFor={question.id}>{tr(question.label)}</Label>
              <Textarea
                id={question.id}
                rows={3}
                placeholder={tr(question.hint)}
                value={answers[question.id] ?? ""}
                aria-invalid={Boolean(errors[question.id])}
                onChange={(event) =>
                  setAnswers((prev) => ({ ...prev, [question.id]: event.target.value }))
                }
              />
              <FieldError message={errors[question.id]} />
            </div>
          ))}
          <fieldset className="space-y-1.5" data-testid="booking-metering">
            <legend className="text-sm font-medium">{buyingFor(locale).conMetering}</legend>
            {METERING.map((m) => (
              <label key={m} className="flex items-center gap-2 text-sm">
                <input
                  type="radio"
                  name="booking-metering"
                  value={m}
                  checked={metering === m}
                  onChange={() => setMetering(m)}
                />
                {m === "per_minute" ? buyingFor(locale).conPerMinute : buyingFor(locale).conPerSlot}
              </label>
            ))}
          </fieldset>
          <div className="space-y-1.5">
            <Label htmlFor="booking-email">{tr("Email for the invite")}</Label>
            <Input
              id="booking-email"
              type="email"
              value={email}
              aria-invalid={Boolean(errors["email"])}
              onChange={(event) => setEmail(event.target.value)}
              placeholder="you@company.com"
            />
            <FieldError message={errors["email"]} />
          </div>
        </Panel>

        {booking.isError ? (
          <Alert variant="destructive">
            <AlertTitle>{tr("We could not confirm that time")}</AlertTitle>
            <AlertDescription className="space-y-3">
              <p>{tr("The slot may have just been taken. Pick another time and try again.")}</p>
              <Button variant="outline" size="sm" onClick={() => booking.reset()}>
                <RefreshCw className="size-4" aria-hidden />
                {tr("Try again")}
              </Button>
            </AlertDescription>
          </Alert>
        ) : null}
      </div>

      <Panel padding="lg" className="h-fit space-y-4 lg:sticky lg:top-32">
        <Text token="label">{tr("Summary")}</Text>
        <p className="font-semibold">{expert.name}</p>
        <p className="text-sm text-muted-foreground">{tr(selectedType?.label)}</p>
        {selectedType ? (
          <PriceDisplay price={selectedType.price} suffix={`/${selectedType.durationMinutes} min`} />
        ) : null}
        <Badge variant="secondary" className="text-[11px]">
          {slot ? `${slot.date} · ${slot.time}` : tr("No time selected")}
        </Badge>
        <p className="text-xs text-muted-foreground">
          {selectedType?.deliverable ?? tr("Every session ends with a written recommendation.")}
        </p>
        <Button className="w-full" size="lg" onClick={submit} disabled={booking.isPending}>
          {booking.isPending ? <Loader2 className="size-4 animate-spin" aria-hidden /> : null}
          {booking.isPending ? tr("Confirming…") : tr("Confirm booking")}
        </Button>
        <p className="text-xs text-muted-foreground">
          {tr("Free to reschedule up to 12 hours before the session.")}
        </p>
      </Panel>
    </div>
  );
}

function Row({ label, value }: { label: string; value: string }) {
  const tr = useTr();
  return (
    <div className="space-y-1">
      <dt className="text-xs uppercase tracking-wide text-muted-foreground">{tr(label)}</dt>
      <dd className="font-medium">{value}</dd>
    </div>
  );
}

function FieldError({ message }: { message?: string | undefined }) {
  if (!message) return null;
  return (
    <p role="alert" className="text-xs text-destructive">
      {message}
    </p>
  );
}
