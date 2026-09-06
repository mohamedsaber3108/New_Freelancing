/** Messaging: inbox, search, filters, thread, AI summary, suggested replies, scheduling. */
import { Archive, AtSign, CalendarClock, Mic, Paperclip, Search, Send, Sparkles } from "lucide-react";
import { useMemo, useState } from "react";

import { AsyncState, CardSkeleton, EmptyState } from "@/components/states/state-views";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { ScrollArea } from "@/components/ui/scroll-area";
import { Textarea } from "@/components/ui/textarea";
import { Panel, Text } from "@/design-system/primitives";
import { AIPanel, Bullets, ConfirmAction, Section } from "@/features/org/kit";
import { PlatformSurface, type SurfacePersona } from "@/features/platform/surface";
import { cn } from "@/lib/utils";
import { useConversations, useThread } from "@/hooks/use-platform";

type Filter = "all" | "unread" | "mentions" | "attachments" | "archived";

const FILTERS: { id: Filter; label: string }[] = [
  { id: "all", label: "All" },
  { id: "unread", label: "Unread" },
  { id: "mentions", label: "Mentions" },
  { id: "attachments", label: "Attachments" },
  { id: "archived", label: "Archived" },
];

export function MessagingView({ persona }: { persona?: SurfacePersona }) {
  const conversations = useConversations();
  const [filter, setFilter] = useState<Filter>("all");
  const [term, setTerm] = useState("");
  const [activeId, setActiveId] = useState<string | null>(null);
  const [draft, setDraft] = useState("");
  const [sent, setSent] = useState<string[]>([]);
  const [scheduled, setScheduled] = useState<string | null>(null);

  const items = useMemo(() => {
    const all = conversations.data?.results ?? [];
    return all.filter((conversation) => {
      const matchesTerm =
        !term.trim() ||
        `${conversation.title} ${conversation.lastMessage} ${conversation.project ?? ""}`
          .toLowerCase()
          .includes(term.trim().toLowerCase());
      const matchesFilter =
        filter === "all"
          ? !conversation.archived
          : filter === "unread"
            ? conversation.unread > 0 && !conversation.archived
            : filter === "mentions"
              ? conversation.mentions > 0
              : filter === "attachments"
                ? conversation.attachments > 0
                : conversation.archived;
      return matchesTerm && matchesFilter;
    });
  }, [conversations.data, filter, term]);

  const selectedId = activeId ?? items[0]?.id ?? null;

  return (
    <PlatformSurface
      persona={persona}
      title="Messages"
      description="Every conversation with providers, teams and support — linked to the work it belongs to."
    >
      <div className="grid gap-6 lg:grid-cols-[minmax(0,340px)_minmax(0,1fr)]">
        <div className="space-y-3">
          <div className="relative">
            <Search className="pointer-events-none absolute start-3 top-1/2 size-4 -translate-y-1/2 text-muted-foreground" aria-hidden />
            <Input
              value={term}
              onChange={(event) => setTerm(event.target.value)}
              placeholder="Search conversations"
              aria-label="Search conversations"
              className="ps-9"
            />
          </div>
          <div className="flex flex-wrap gap-2">
            {FILTERS.map((option) => (
              <Button
                key={option.id}
                size="sm"
                variant={filter === option.id ? "default" : "outline"}
                onClick={() => {
                  setFilter(option.id);
                  setActiveId(null);
                }}
                aria-pressed={filter === option.id}
              >
                {option.label}
              </Button>
            ))}
          </div>

          <AsyncState query={conversations} skeleton={<CardSkeleton rows={5} />}>
            {() =>
              items.length ? (
                <ScrollArea className="h-[520px] rounded-xl border border-border/70">
                  <ul className="divide-y divide-border/70">
                    {items.map((conversation) => (
                      <li key={conversation.id}>
                        <button
                          type="button"
                          onClick={() => setActiveId(conversation.id)}
                          className={cn(
                            "w-full space-y-1 p-4 text-start transition-colors hover:bg-muted/60",
                            selectedId === conversation.id && "bg-primary/5",
                          )}
                          aria-current={selectedId === conversation.id}
                        >
                          <div className="flex items-center justify-between gap-2">
                            <span className="text-sm font-medium">{conversation.title}</span>
                            {conversation.unread ? (
                              <Badge className="h-5 min-w-5 justify-center px-1">{conversation.unread}</Badge>
                            ) : null}
                          </div>
                          <p className="line-clamp-1 text-xs text-muted-foreground">{conversation.lastMessage}</p>
                          <div className="flex flex-wrap items-center gap-2 text-[11px] text-muted-foreground">
                            <span>{conversation.lastAt}</span>
                            {conversation.project ? <Badge variant="outline">{conversation.project}</Badge> : null}
                            {conversation.mentions ? (
                              <span className="inline-flex items-center gap-1">
                                <AtSign className="size-3" aria-hidden />
                                {conversation.mentions}
                              </span>
                            ) : null}
                            {conversation.attachments ? (
                              <span className="inline-flex items-center gap-1">
                                <Paperclip className="size-3" aria-hidden />
                                {conversation.attachments}
                              </span>
                            ) : null}
                            {conversation.archived ? (
                              <span className="inline-flex items-center gap-1">
                                <Archive className="size-3" aria-hidden />
                                Archived
                              </span>
                            ) : null}
                          </div>
                        </button>
                      </li>
                    ))}
                  </ul>
                </ScrollArea>
              ) : (
                <EmptyState
                  title="No conversations here"
                  description="Try a different filter or search term."
                />
              )
            }
          </AsyncState>
        </div>

        {selectedId ? (
          <ThreadPanel
            id={selectedId}
            draft={draft}
            setDraft={setDraft}
            sent={sent}
            onSend={(body) => {
              setSent((prev) => [...prev, body]);
              setDraft("");
            }}
            scheduled={scheduled}
            onSchedule={setScheduled}
          />
        ) : (
          <Panel variant="muted" className="text-sm text-muted-foreground">
            Choose a conversation to read it.
          </Panel>
        )}
      </div>
    </PlatformSurface>
  );
}

function ThreadPanel({
  id,
  draft,
  setDraft,
  sent,
  onSend,
  scheduled,
  onSchedule,
}: {
  id: string;
  draft: string;
  setDraft: (value: string) => void;
  sent: string[];
  onSend: (body: string) => void;
  scheduled: string | null;
  onSchedule: (label: string) => void;
}) {
  const thread = useThread(id);
  const [error, setError] = useState<string | null>(null);

  return (
    <AsyncState query={thread} skeleton={<CardSkeleton rows={8} />}>
      {(data) => (
        <div className="space-y-6">
          <Panel className="space-y-1">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <h2 className="text-lg font-semibold">{data.conversation.title}</h2>
              <Badge variant="secondary" className="capitalize">
                {data.conversation.kind} conversation
              </Badge>
            </div>
            <p className="text-sm text-muted-foreground">
              {data.conversation.participants.map((person) => `${person.name} (${person.role})`).join(" · ")}
            </p>
            {data.conversation.project ? (
              <p className="text-xs text-muted-foreground">Linked to {data.conversation.project}</p>
            ) : null}
          </Panel>

          <AIPanel title="AI summary of this conversation">
            <p className="text-sm font-medium">{data.aiSummary.headline}</p>
            <Bullets items={data.aiSummary.points} />
            {data.aiSummary.decisions.length ? (
              <>
                <Text token="label">Decisions</Text>
                <Bullets items={data.aiSummary.decisions} />
              </>
            ) : null}
            {data.aiSummary.openQuestions.length ? (
              <>
                <Text token="label">Open questions</Text>
                <Bullets items={data.aiSummary.openQuestions} />
              </>
            ) : null}
          </AIPanel>

          <Section title="Thread">
            <div className="space-y-3">
              {data.messages.map((message) => (
                <div
                  key={message.id}
                  className={cn(
                    "rounded-xl border p-4",
                    message.mine ? "border-primary/40 bg-primary/5" : "border-border/70 bg-card",
                    message.mention && "ring-1 ring-primary/40",
                  )}
                >
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <p className="text-sm font-medium">
                      {message.author} <span className="text-muted-foreground">· {message.authorRole}</span>
                    </p>
                    <span className="text-xs text-muted-foreground">{message.at}</span>
                  </div>
                  <p className="mt-1 text-sm text-muted-foreground">{message.body}</p>
                  {message.voice ? (
                    <div className="mt-3 space-y-1 rounded-lg border border-border/70 p-3">
                      <p className="inline-flex items-center gap-2 text-xs font-medium">
                        <Mic className="size-3.5" aria-hidden />
                        Voice message · {message.voice.duration}
                      </p>
                      <p className="text-xs text-muted-foreground">Transcript: {message.voice.transcript}</p>
                    </div>
                  ) : null}
                  {message.attachments?.length ? (
                    <ul className="mt-3 flex flex-wrap gap-2">
                      {message.attachments.map((file) => (
                        <li key={file.id}>
                          <Badge variant="outline" className="gap-1">
                            <Paperclip className="size-3" aria-hidden />
                            {file.name} · {file.size}
                          </Badge>
                        </li>
                      ))}
                    </ul>
                  ) : null}
                </div>
              ))}
              {sent.map((body, index) => (
                <div key={`sent-${index}`} className="rounded-xl border border-primary/40 bg-primary/5 p-4">
                  <p className="text-sm font-medium">You</p>
                  <p className="mt-1 text-sm text-muted-foreground">{body}</p>
                </div>
              ))}
            </div>
          </Section>

          <Section title="Suggested replies" description="Written by AI from this thread. Edit before sending.">
            <div className="flex flex-wrap gap-2">
              {data.suggestedReplies.map((reply) => (
                <Button key={reply.id} variant="outline" size="sm" onClick={() => setDraft(reply.body)}>
                  <Sparkles className="size-3.5" aria-hidden />
                  {reply.tone}
                </Button>
              ))}
            </div>
          </Section>

          <Panel className="space-y-3">
            <Textarea
              value={draft}
              onChange={(event) => setDraft(event.target.value)}
              rows={3}
              placeholder="Write a reply"
              aria-label="Reply"
            />
            {error ? <p className="text-sm text-destructive">{error}</p> : null}
            <div className="flex flex-wrap items-center gap-2">
              <Button
                onClick={() => {
                  if (!draft.trim()) {
                    setError("Write something before sending.");
                    return;
                  }
                  setError(null);
                  onSend(draft.trim());
                }}
              >
                <Send className="size-4" aria-hidden />
                Send
              </Button>
              <Button variant="outline" type="button">
                <Paperclip className="size-4" aria-hidden />
                Attach
              </Button>
              <Button variant="outline" type="button">
                <Mic className="size-4" aria-hidden />
                Record voice note
              </Button>
            </div>
          </Panel>

          <Section title="Schedule a meeting" description="Times shown in your timezone, taken from both calendars.">
            {scheduled ? (
              <Panel variant="muted" className="text-sm">
                Meeting requested for {scheduled}. It appears in your calendar once the other side accepts.
              </Panel>
            ) : null}
            <div className="flex flex-wrap gap-2">
              {data.meetingSlots.length ? (
                data.meetingSlots.map((slot) => (
                  <ConfirmAction
                    key={slot.id}
                    trigger={
                      <Button variant="outline" size="sm">
                        <CalendarClock className="size-3.5" aria-hidden />
                        {slot.label}
                      </Button>
                    }
                    title="Request this meeting"
                    description="An invitation is sent to everyone in this conversation and added to your calendar."
                    details={[{ label: "When", value: slot.label }]}
                    acknowledgement="I want to request this time."
                    confirmLabel="Request meeting"
                    onConfirm={() => onSchedule(slot.label)}
                  />
                ))
              ) : (
                <p className="text-sm text-muted-foreground">No shared times available this week.</p>
              )}
            </div>
          </Section>
        </div>
      )}
    </AsyncState>
  );
}
