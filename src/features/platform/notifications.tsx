/** Notification center with categories, read/unread, archive and preferences. */
import { BellOff, CheckCheck, Inbox } from "lucide-react";
import { useMemo, useState } from "react";

import { AsyncState, CardSkeleton, EmptyState } from "@/components/states/state-views";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Switch } from "@/components/ui/switch";
import { Panel, Text } from "@/design-system/primitives";
import { Section } from "@/features/org/kit";
import { PlatformSurface, type SurfacePersona } from "@/features/platform/surface";
import { WhatsAppOptIn } from "@/features/platform/whatsapp-optin";
import {
  useNotificationPreferences,
  useNotifications,
  useReadAllNotifications,
  useSaveNotificationPreferences,
  useUpdateNotification,
} from "@/hooks/use-platform";
import { cn } from "@/lib/utils";
import type { NotificationCategory } from "@/types/platform";
import { useTr } from "@/i18n/provider";

const CATEGORIES: { id: NotificationCategory | "all"; label: string }[] = [
  { id: "all", label: "All" },
  { id: "messages", label: "Messages" },
  { id: "projects", label: "Projects" },
  { id: "payments", label: "Payments" },
  { id: "approvals", label: "Approvals" },
  { id: "opportunities", label: "Opportunities" },
  { id: "matches", label: "Matches" },
  { id: "contracts", label: "Contracts" },
  { id: "security", label: "Security" },
  { id: "system", label: "System" },
  { id: "ai", label: "AI" },
];

export function NotificationsView({ persona }: { persona?: SurfacePersona }) {
  const tr = useTr();
  const notifications = useNotifications();
  const update = useUpdateNotification();
  const readAll = useReadAllNotifications();
  const [category, setCategory] = useState<NotificationCategory | "all">("all");
  const [showArchived, setShowArchived] = useState(false);

  const items = useMemo(() => {
    const all = notifications.data?.results ?? [];
    return all.filter(
      (item) =>
        item.archived === showArchived && (category === "all" || item.category === category),
    );
  }, [notifications.data, category, showArchived]);

  const unread = (notifications.data?.results ?? []).filter((item) => !item.read && !item.archived).length;

  return (
    <PlatformSurface
      persona={persona}
      title={tr("Notifications")}
      description={tr("Everything that needs your attention, grouped by what it affects.")}
    >
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex flex-wrap gap-2">
          {CATEGORIES.map((option) => (
            <Button
              key={option.id}
              size="sm"
              variant={category === option.id ? "default" : "outline"}
              onClick={() => setCategory(option.id)}
              aria-pressed={category === option.id}
            >
              {tr(option.label)}
            </Button>
          ))}
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <Badge variant="secondary">{unread}{" "}{tr("unread")}</Badge>
          <Button size="sm" variant="outline" onClick={() => setShowArchived((value) => !value)}>
            {showArchived ? <Inbox className="size-4" aria-hidden /> : <BellOff className="size-4" aria-hidden />}
            {showArchived ? tr("Show inbox") : tr("Show archived")}
          </Button>
          <Button
            size="sm"
            onClick={() => readAll.mutate()}
            disabled={readAll.isPending || !unread}
          >
            <CheckCheck className="size-4" aria-hidden />
            {tr("Mark all read")}
          </Button>
        </div>
      </div>

      <AsyncState query={notifications} skeleton={<CardSkeleton rows={6} />}>
        {() =>
          items.length ? (
            <ul className="space-y-3">
              {items.map((item) => (
                <li key={item.id}>
                  <Panel
                    className={cn(
                      "flex flex-wrap items-start justify-between gap-4",
                      !item.read && "border-primary/40 bg-primary/5",
                    )}
                  >
                    <div className="min-w-0 space-y-1">
                      <div className="flex flex-wrap items-center gap-2">
                        <p className="font-medium">{tr(item.title)}</p>
                        <Badge variant="outline" className="capitalize">
                          {tr(item.category)}
                        </Badge>
                        {item.important ? <Badge variant="destructive">{tr("Important")}</Badge> : null}
                      </div>
                      <p className="text-sm text-muted-foreground">{tr(item.body)}</p>
                      <p className="text-xs text-muted-foreground">{item.at}</p>
                    </div>
                    <div className="flex flex-wrap gap-2">
                      <Button
                        size="sm"
                        variant="outline"
                        onClick={() => update.mutate({ id: item.id, read: !item.read })}
                      >
                        {tr("Mark")}{" "}{item.read ? tr("unread") : tr("read")}
                      </Button>
                      <Button
                        size="sm"
                        variant="ghost"
                        onClick={() => update.mutate({ id: item.id, archived: !item.archived })}
                      >
                        {item.archived ? tr("Restore") : tr("Archive")}
                      </Button>
                    </div>
                  </Panel>
                </li>
              ))}
            </ul>
          ) : (
            <EmptyState
              title={showArchived ? tr("Nothing archived") : tr("You are all caught up")}
              body={tr("New activity for this category will appear here.")}
            />
          )
        }
      </AsyncState>

      <NotificationPreferencesPanel />
    </PlatformSurface>
  );
}

export function NotificationPreferencesPanel() {
  const tr = useTr();
  const prefs = useNotificationPreferences();
  const save = useSaveNotificationPreferences();

  return (
    <Section
      title={tr("Notification preferences")}
      description={tr("Choose how each kind of update reaches you. SMS is ready for when you add a verified number.")}
    >
      <AsyncState query={prefs} skeleton={<CardSkeleton rows={4} />}>
        {(data) => (
          <div className="space-y-4">
            <Panel padding="none" className="overflow-x-auto">
              <table className="w-full min-w-[560px] text-sm">
                <thead>
                  <tr className="border-b border-border">
                    {["Category", "Email", "Push", "In-app", "SMS"].map((column) => (
                      <th
                        key={column}
                        scope="col"
                        className="px-4 py-3 text-start text-xs font-semibold uppercase tracking-[0.08em] text-muted-foreground"
                      >
                        {tr(column)}
                      </th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {data.channels.map((row) => (
                    <tr key={row.category} className="border-b border-border last:border-0">
                      <td className="px-4 py-3 font-medium capitalize">{tr(row.category)}</td>
                      {(["email", "push", "inApp", "sms"] as const).map((channel) => (
                        <td key={channel} className="px-4 py-3">
                          <Switch
                            checked={row[channel]}
                            aria-label={`${row.category} ${channel}`}
                            onCheckedChange={(checked) =>
                              save.mutate({
                                channels: data.channels.map((item) =>
                                  item.category === row.category ? { ...item, [channel]: checked } : item,
                                ),
                              })
                            }
                          />
                        </td>
                      ))}
                    </tr>
                  ))}
                </tbody>
              </table>
            </Panel>

            <div className="grid gap-4 sm:grid-cols-2">
              <Panel className="space-y-3">
                <Text token="label">{tr("Digest")}</Text>
                <div className="flex flex-wrap gap-2">
                  {(["off", "daily", "weekly"] as const).map((option) => (
                    <Button
                      key={option}
                      size="sm"
                      variant={data.digest === option ? "default" : "outline"}
                      onClick={() => save.mutate({ digest: option })}
                      aria-pressed={data.digest === option}
                      className="capitalize"
                    >
                      {tr(option)}
                    </Button>
                  ))}
                </div>
              </Panel>
              <Panel className="space-y-3">
                <Text token="label">{tr("Quiet hours")}</Text>
                <label className="flex items-center justify-between gap-3 text-sm">
                  <span className="text-muted-foreground">
                    {tr("Mute non-urgent alerts")}{" "}{data.quietHours.from}–{data.quietHours.to} ({data.quietHours.timezone})
                  </span>
                  <Switch
                    checked={data.quietHours.enabled}
                    aria-label={tr("Quiet hours")}
                    onCheckedChange={(checked) =>
                      save.mutate({ quietHours: { ...data.quietHours, enabled: checked } })
                    }
                  />
                </label>
              </Panel>
            </div>
            <WhatsAppOptIn />
            {save.isError ? (
              <p className="text-sm text-destructive">
                {tr("We could not save that. Try again in a moment.")}
              </p>
            ) : null}
          </div>
        )}
      </AsyncState>
    </Section>
  );
}
