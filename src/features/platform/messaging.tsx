/** Messaging: inbox, search, filters, thread, AI summary, suggested replies, scheduling. */
import { Archive, AtSign, CalendarClock, Mic, Paperclip, Reply, Search, Send, Sparkles } from "lucide-react";
import { useMemo, useRef, useState } from "react";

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
import {
  useConversations,
  useDeleteMessage,
  useEditMessage,
  useLoadOlder,
  useSendMessage,
  useThread,
} from "@/hooks/use-platform";
import { useConversationTopic, useMarkRead, useRealtimeStatus, useTyping } from "@/hooks/use-realtime";
import { VirtualThread } from "@/features/platform/virtual-thread";
import { OfferCard, SendOfferForm } from "@/features/workspace/offer-card";
import { useI18n } from "@/i18n/provider";
import { fileLink, uploadFile } from "@/services/files";
import type { ChatMessage } from "@/types/platform";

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
                <ScrollArea className="h-[520px] rounded-xl border border-border">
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
                  body="Try a different filter or search term."
                />
              )
            }
          </AsyncState>
        </div>

        {selectedId ? (
          <ThreadPanel key={selectedId} id={selectedId} scheduled={scheduled} onSchedule={setScheduled} />
        ) : (
          <Panel variant="muted" className="text-sm text-muted-foreground">
            Choose a conversation to read it.
          </Panel>
        )}
      </div>
    </PlatformSurface>
  );
}

const EDIT_WINDOW_MS = 15 * 60 * 1000;

function clock(at: string, locale: string): string {
  const d = new Date(at);
  if (Number.isNaN(d.getTime())) return at; // the mock adapter sends "10:42"
  return d.toLocaleString(locale === "ar" ? "ar-EG" : "en-US", {
    hour: "2-digit",
    minute: "2-digit",
    day: "numeric",
    month: "short",
  });
}

function sizeLabel(bytes: number): string {
  if (bytes >= 1024 * 1024) return `${(bytes / 1024 / 1024).toFixed(1)} MB`;
  return `${Math.max(1, Math.round(bytes / 1024))} KB`;
}

function MessageBubble({
  message,
  quoted,
  onReply,
  onEdit,
  onDelete,
}: {
  message: ChatMessage;
  quoted: ChatMessage | undefined;
  onReply: (m: ChatMessage) => void;
  onEdit: (m: ChatMessage, body: string) => Promise<void>;
  onDelete: (m: ChatMessage) => Promise<void>;
}) {
  const { tr, locale } = useI18n();
  const [editing, setEditing] = useState(false);
  const [text, setText] = useState(message.body);
  const [confirming, setConfirming] = useState(false);
  const [busy, setBusy] = useState(false);
  const [problem, setProblem] = useState<string | null>(null);
  const real = message.seq !== undefined && !message.pending;
  const canEdit =
    message.mine &&
    real &&
    !message.deleted &&
    message.kind !== "file" &&
    Date.now() - new Date(message.at).getTime() < EDIT_WINDOW_MS;

  const run = async (action: () => Promise<void>, done: () => void) => {
    setBusy(true);
    setProblem(null);
    try {
      await action();
      done();
    } catch {
      setProblem(tr("Could not save the change. Try again."));
    } finally {
      setBusy(false);
    }
  };

  return (
    <div
      className={cn(
        "rounded-xl border p-4",
        message.mine ? "border-primary/40 bg-primary/5" : "border-border bg-card",
        message.mention && "ring-1 ring-primary/40",
        message.pending && "opacity-70",
      )}
    >
      <div className="flex flex-wrap items-center justify-between gap-2">
        <p className="text-sm font-medium">
          {message.author || tr("You")}{" "}
          {message.authorRole ? <span className="text-muted-foreground">· {message.authorRole}</span> : null}
        </p>
        <span className="text-xs text-muted-foreground">{clock(message.at, locale)}</span>
      </div>
      {quoted ? (
        <p className="mt-2 border-s-2 border-border ps-3 text-xs text-muted-foreground">
          {quoted.deleted ? tr("This message was deleted") : quoted.body.slice(0, 140)}
        </p>
      ) : null}
      {message.deleted ? (
        <p className="mt-1 text-sm italic text-muted-foreground">{tr("This message was deleted")}</p>
      ) : editing ? (
        <div className="mt-2 space-y-2">
          <Textarea
            value={text}
            onChange={(event) => setText(event.target.value)}
            rows={2}
            aria-label={tr("Edit")}
          />
          <div className="flex gap-2">
            <Button
              size="sm"
              disabled={busy || !text.trim()}
              onClick={() => void run(() => onEdit(message, text.trim()), () => setEditing(false))}
            >
              {tr("Save")}
            </Button>
            <Button size="sm" variant="outline" onClick={() => setEditing(false)}>
              {tr("Cancel")}
            </Button>
          </div>
        </div>
      ) : (
        <p className="mt-1 whitespace-pre-wrap text-sm text-muted-foreground">{message.body}</p>
      )}
      {message.voice ? (
        <div className="mt-3 space-y-1 rounded-lg border border-border p-3">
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
      {!message.deleted && message.kind === "offer" && message.payload?.offer ? (
        <OfferCard messageId={message.id} offer={message.payload.offer} mine={message.mine} />
      ) : null}
      {!message.deleted && message.payload?.files?.length ? (
        <ul className="mt-3 flex flex-wrap gap-2">
          {message.payload.files.map((file) => (
            <li key={file.id}>
              <Button
                size="sm"
                variant="outline"
                onClick={() =>
                  void fileLink(file.id)
                    .then((link) => window.open(link.url, "_blank", "noopener,noreferrer"))
                    .catch(() => setProblem(tr("Could not open the file.")))
                }
              >
                <Paperclip className="size-3.5" aria-hidden />
                {file.name} · {sizeLabel(file.size)}
              </Button>
            </li>
          ))}
        </ul>
      ) : null}
      {problem ? (
        <p role="alert" className="mt-2 text-xs text-destructive">
          {problem}
        </p>
      ) : null}
      <div className="mt-2 flex flex-wrap items-center gap-3 text-xs text-muted-foreground">
        {message.editedAt && !message.deleted ? <span>{tr("Edited")}</span> : null}
        {message.mine ? (
          <span>{message.pending ? tr("Sending…") : message.read ? tr("Seen") : tr("Sent")}</span>
        ) : null}
        {real && !message.deleted ? (
          <button type="button" className="inline-flex items-center gap-1 hover:underline" onClick={() => onReply(message)}>
            <Reply className="size-3" aria-hidden />
            {tr("Reply")}
          </button>
        ) : null}
        {canEdit && !editing ? (
          <button type="button" className="hover:underline" onClick={() => setEditing(true)}>
            {tr("Edit")}
          </button>
        ) : null}
        {message.mine && real && !message.deleted ? (
          confirming ? (
            <span className="inline-flex items-center gap-2">
              <span>{tr("Delete this message?")}</span>
              <button
                type="button"
                className="font-medium text-destructive hover:underline"
                disabled={busy}
                onClick={() => void run(() => onDelete(message), () => setConfirming(false))}
              >
                {tr("Delete")}
              </button>
              <button type="button" className="hover:underline" onClick={() => setConfirming(false)}>
                {tr("Cancel")}
              </button>
            </span>
          ) : (
            <button type="button" className="hover:underline" onClick={() => setConfirming(true)}>
              {tr("Delete")}
            </button>
          )
        ) : null}
      </div>
    </div>
  );
}

function ThreadPanel({
  id,
  scheduled,
  onSchedule,
}: {
  id: string;
  scheduled: string | null;
  onSchedule: (label: string) => void;
}) {
  const { tr } = useI18n();
  const thread = useThread(id);
  const send = useSendMessage(id);
  const edit = useEditMessage(id);
  const remove = useDeleteMessage(id);
  const older = useLoadOlder(id);
  const status = useRealtimeStatus();
  const { someoneTyping, notifyTyping } = useTyping(id);
  const [draft, setDraft] = useState("");
  const [replyTo, setReplyTo] = useState<ChatMessage | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState(false);
  const [progress, setProgress] = useState<number | null>(null);
  const fileInput = useRef<HTMLInputElement>(null);

  useConversationTopic(id);
  useMarkRead(id, thread.data?.messages);

  const submit = async (attachments?: string[]) => {
    const body = draft.trim();
    if (!body && !attachments?.length) {
      setError(tr("Write something before sending."));
      return;
    }
    setError(null);
    setDraft("");
    notifyTyping(false);
    const reply = replyTo;
    setReplyTo(null);
    try {
      const sent = await send.mutateAsync({
        body,
        ...(reply ? { replyTo: reply.id } : {}),
        ...(attachments?.length ? { attachments } : {}),
      });
      if (sent.maskedNotice) setNotice(true);
    } catch {
      setDraft(body); // keep what they wrote
      setError(tr("Could not send. Try again."));
    }
  };

  const attach = async (file: File) => {
    setError(null);
    setProgress(0);
    try {
      const stored = await uploadFile(file, { scope: "message", contextId: id, onProgress: setProgress });
      await submit([stored.id]);
    } catch {
      setError(tr("Could not upload the file. Try again."));
    } finally {
      setProgress(null);
      if (fileInput.current) fileInput.current.value = "";
    }
  };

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
            <SendOfferForm conversationId={id} />
            {status === "closed" || status === "connecting" ? (
              <p role="status" className="text-xs text-muted-foreground">
                {tr("Reconnecting…")}
              </p>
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
            <div className="space-y-3" aria-live="polite">
              {data.page?.hasMore ? (
                <Button variant="outline" size="sm" disabled={older.isPending} onClick={() => older.mutate()}>
                  {tr("Load older messages")}
                </Button>
              ) : null}
              <VirtualThread
                items={data.messages}
                label={tr("Thread")}
                render={(message) => (
                  <MessageBubble
                    key={message.id}
                    message={message}
                    quoted={message.replyTo ? data.messages.find((m) => m.id === message.replyTo) : undefined}
                    onReply={setReplyTo}
                    onEdit={async (m, body) => {
                      const done = await edit.mutateAsync({ messageId: m.id, body });
                      if (done.maskedNotice) setNotice(true);
                    }}
                    onDelete={async (m) => {
                      await remove.mutateAsync(m.id);
                    }}
                  />
                )}
              />
              {someoneTyping ? (
                <p className="text-xs text-muted-foreground" role="status">
                  {tr("Typing…")}
                </p>
              ) : null}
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
            {replyTo ? (
              <p className="flex items-center justify-between gap-2 rounded-lg bg-muted/60 px-3 py-2 text-xs text-muted-foreground">
                <span className="line-clamp-1">
                  {tr("Replying to")} {replyTo.body.slice(0, 80)}
                </span>
                <button type="button" className="hover:underline" onClick={() => setReplyTo(null)}>
                  {tr("Cancel")}
                </button>
              </p>
            ) : null}
            <Textarea
              value={draft}
              onChange={(event) => {
                setDraft(event.target.value);
                notifyTyping(event.target.value.length > 0);
              }}
              rows={3}
              placeholder="Write a reply"
              aria-label="Reply"
            />
            {notice ? (
              <p role="status" className="rounded-lg bg-muted/60 px-3 py-2 text-xs text-muted-foreground">
                {tr(
                  "Phone numbers, emails and links are hidden until you have a contract on USAM. Your message was sent with that part hidden.",
                )}
              </p>
            ) : null}
            {error ? (
              <p role="alert" className="text-sm text-destructive">
                {error}
              </p>
            ) : null}
            {progress !== null ? (
              <p role="status" className="text-xs text-muted-foreground">
                {tr("Uploading")} {Math.round(progress * 100)}%
              </p>
            ) : null}
            <div className="flex flex-wrap items-center gap-2">
              <Button disabled={send.isPending} onClick={() => void submit()}>
                <Send className="size-4" aria-hidden />
                Send
              </Button>
              <input
                ref={fileInput}
                type="file"
                className="sr-only"
                tabIndex={-1}
                aria-label={tr("Attach a file")}
                onChange={(event) => {
                  const file = event.target.files?.[0];
                  if (file) void attach(file);
                }}
              />
              <Button
                variant="outline"
                type="button"
                disabled={progress !== null}
                onClick={() => fileInput.current?.click()}
              >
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
