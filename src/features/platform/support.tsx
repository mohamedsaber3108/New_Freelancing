/** Support: help center search, FAQs, tickets and escalation. */
import { LifeBuoy, Search } from "lucide-react";
import { useMemo, useState } from "react";

import { AsyncState, CardSkeleton, EmptyState } from "@/components/states/state-views";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import {
  Accordion,
  AccordionContent,
  AccordionItem,
  AccordionTrigger,
} from "@/components/ui/accordion";
import { Textarea } from "@/components/ui/textarea";
import { Panel, Text } from "@/design-system/primitives";
import { ConfirmAction, KeyValue, Section, StatusPill } from "@/features/org/kit";
import { PlatformSurface, type SurfacePersona } from "@/features/platform/surface";
import { useOpenTicket, useSupport } from "@/hooks/use-platform";
import { useTr } from "@/i18n/provider";

export function SupportView({ persona }: { persona?: SurfacePersona }) {
  const tr = useTr();
  const support = useSupport();
  const open = useOpenTicket();
  const [term, setTerm] = useState("");
  const [subject, setSubject] = useState("");
  const [body, setBody] = useState("");
  const [category, setCategory] = useState("payments");
  const [priority, setPriority] = useState("normal");
  const [error, setError] = useState<string | null>(null);
  const [articleId, setArticleId] = useState<string | null>(null);

  const articles = useMemo(() => {
    const all = support.data?.articles ?? [];
    if (!term.trim()) return all;
    const needle = term.trim().toLowerCase();
    return all.filter((article) =>
      `${article.title} ${article.excerpt} ${article.category}`.toLowerCase().includes(needle),
    );
  }, [support.data, term]);

  const active = articles.find((article) => article.id === articleId) ?? null;

  return (
    <PlatformSurface
      persona={persona}
      title={tr("Support")}
      description={tr("Answers first, a real human second — and a clear path to escalation when you need it.")}
    >
      <AsyncState query={support} skeleton={<CardSkeleton rows={6} />}>
        {(data) => (
          <div className="space-y-8">
            <div className="relative">
              <Search className="pointer-events-none absolute start-3 top-1/2 size-4 -translate-y-1/2 text-muted-foreground" aria-hidden />
              <Input
                value={term}
                onChange={(event) => setTerm(event.target.value)}
                placeholder={tr("Search the help center")}
                aria-label={tr("Search the help center")}
                className="ps-9"
              />
            </div>

            <Section title={tr("Help center")}>
              {articles.length ? (
                <div className="grid gap-3 md:grid-cols-2 xl:grid-cols-3">
                  {articles.map((article) => (
                    <Panel key={article.id} className="space-y-2">
                      <Badge variant="outline">{tr(article.category)}</Badge>
                      <p className="font-medium">{article.title}</p>
                      <p className="text-sm text-muted-foreground">{article.excerpt}</p>
                      <Button size="sm" variant="outline" onClick={() => setArticleId(article.id)}>
                        {tr("Read")}
                      </Button>
                    </Panel>
                  ))}
                </div>
              ) : (
                <EmptyState title={tr("No articles match")} body={tr("Try different words, or open a ticket below.")} />
              )}
              {active ? (
                <Panel className="mt-4 space-y-2">
                  <Text token="label">{tr(active.title)}</Text>
                  <p className="whitespace-pre-line text-sm text-muted-foreground">{tr(active.body)}</p>
                </Panel>
              ) : null}
            </Section>

            <Section title={tr("Frequently asked")}>
              <Accordion type="single" collapsible className="rounded-xl border border-border px-4">
                {data.faqs.map((faq) => (
                  <AccordionItem key={faq.id} value={faq.id}>
                    <AccordionTrigger className="text-start">{tr(faq.question)}</AccordionTrigger>
                    <AccordionContent className="text-muted-foreground">{tr(faq.answer)}</AccordionContent>
                  </AccordionItem>
                ))}
              </Accordion>
            </Section>

            <Section title={tr("Your tickets")}>
              <div className="grid gap-3">
                {data.tickets.length ? (
                  data.tickets.map((ticket) => (
                    <Panel key={ticket.id} className="space-y-2">
                      <div className="flex flex-wrap items-center justify-between gap-2">
                        <p className="font-medium">{ticket.subject}</p>
                        <div className="flex gap-2">
                          <Badge variant="outline" className="capitalize">
                            {tr(ticket.priority)}
                          </Badge>
                          <StatusPill status={ticket.status} />
                        </div>
                      </div>
                      <KeyValue
                        items={[
                          { label: "Category", value: ticket.category },
                          { label: "Opened", value: ticket.createdAt },
                          { label: "Updated", value: ticket.updatedAt },
                          { label: "Resolution", value: ticket.resolution || "Pending" },
                        ]}
                      />
                      <ul className="space-y-2 border-s border-border ps-4">
                        {ticket.messages.map((message) => (
                          <li key={message.id} className="text-sm">
                            <span className="font-medium">{message.author}</span>{" "}
                            <span className="text-xs text-muted-foreground">{message.at}</span>
                            <p className="text-muted-foreground">{tr(message.body)}</p>
                          </li>
                        ))}
                      </ul>
                      {ticket.status !== "resolved" ? (
                        <ConfirmAction
                          trigger={
                            <Button size="sm" variant="outline">
                              {tr("Escalate")}
                            </Button>
                          }
                          title={tr("Escalate this ticket")}
                          description={tr("A senior specialist takes over. Use this when the answer so far has not resolved the issue.")}
                          details={[{ label: "Ticket", value: ticket.subject }]}
                          acknowledgement={tr("I understand escalation is for unresolved or urgent issues.")}
                          confirmLabel={tr("Escalate")}
                          onConfirm={() => undefined}
                        />
                      ) : null}
                    </Panel>
                  ))
                ) : (
                  <EmptyState title={tr("No tickets")} body={tr("Open one below if you need a person.")} />
                )}
              </div>
            </Section>

            <Section title={tr("Contact support")} description={tr("We answer within one business day, faster for urgent issues.")}>
              <Panel className="space-y-4">
                <div className="grid gap-4 sm:grid-cols-2">
                  <div className="space-y-1">
                    <Label htmlFor="ticket-subject">{tr("Subject")}</Label>
                    <Input
                      id="ticket-subject"
                      value={subject}
                      onChange={(event) => setSubject(event.target.value)}
                      placeholder={tr("Payout is delayed")}
                    />
                  </div>
                  <div className="space-y-1">
                    <Label htmlFor="ticket-category">{tr("Category")}</Label>
                    <select
                      id="ticket-category"
                      value={category}
                      onChange={(event) => setCategory(event.target.value)}
                      className="h-10 w-full rounded-md border border-input bg-background px-3 text-sm"
                    >
                      {["payments", "contracts", "projects", "account", "trust", "other"].map((option) => (
                        <option key={option} value={option}>
                          {tr(option)}
                        </option>
                      ))}
                    </select>
                  </div>
                </div>
                <div className="space-y-1">
                  <Label htmlFor="ticket-priority">{tr("Priority")}</Label>
                  <div className="flex flex-wrap gap-2">
                    {["low", "normal", "high", "urgent"].map((option) => (
                      <Button
                        key={option}
                        type="button"
                        size="sm"
                        variant={priority === option ? "default" : "outline"}
                        onClick={() => setPriority(option)}
                        aria-pressed={priority === option}
                        className="capitalize"
                      >
                        {tr(option)}
                      </Button>
                    ))}
                  </div>
                </div>
                <div className="space-y-1">
                  <Label htmlFor="ticket-body">{tr("What is happening?")}</Label>
                  <Textarea
                    id="ticket-body"
                    rows={4}
                    value={body}
                    onChange={(event) => setBody(event.target.value)}
                    placeholder={tr("Describe the issue, with references where you have them.")}
                  />
                </div>
                {error ? <p className="text-sm text-destructive">{error}</p> : null}
                {open.isSuccess ? (
                  <p className="text-sm font-medium text-success">
                    {tr("Ticket")}{" "}{open.data?.id}{" "}{tr("created. We emailed you a copy.")}
                  </p>
                ) : null}
                {open.isError ? (
                  <div className="space-y-2">
                    <p className="text-sm text-destructive">{tr("Your ticket did not go through.")}</p>
                    <Button size="sm" variant="outline" onClick={() => open.reset()}>
                      {tr("Try again")}
                    </Button>
                  </div>
                ) : null}
                <Button
                  disabled={open.isPending}
                  onClick={() => {
                    if (subject.trim().length < 4 || body.trim().length < 12) {
                      setError(tr("Add a subject and a short description (at least a sentence)."));
                      return;
                    }
                    setError(null);
                    open.mutate({ subject: subject.trim(), category, priority, body: body.trim() });
                  }}
                >
                  <LifeBuoy className="size-4" aria-hidden />
                  {open.isPending ? tr("Sending…") : tr("Open ticket")}
                </Button>
              </Panel>
            </Section>
          </div>
        )}
      </AsyncState>
    </PlatformSurface>
  );
}
