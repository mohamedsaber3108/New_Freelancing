/** Documents library and secure project data room. */
import { Download, FileText, Lock, Search, Share2 } from "lucide-react";
import { useMemo, useState } from "react";

import { AsyncState, CardSkeleton, EmptyState } from "@/components/states/state-views";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Panel, Text } from "@/design-system/primitives";
import { ConfirmAction, DataTable, KeyValue, Section } from "@/features/org/kit";
import { PlatformSurface, type SurfacePersona } from "@/features/platform/surface";
import { useDataRoom, useDocuments } from "@/hooks/use-platform";
import { cn } from "@/lib/utils";
import { useTr } from "@/i18n/provider";

export function DocumentsView({ persona }: { persona?: SurfacePersona }) {
  const tr = useTr();
  const documents = useDocuments();
  const [folder, setFolder] = useState<string>("all");
  const [tag, setTag] = useState<string>("all");
  const [term, setTerm] = useState("");
  const [openId, setOpenId] = useState<string | null>(null);
  const [shared, setShared] = useState<string | null>(null);

  const files = useMemo(() => {
    const all = documents.data?.files ?? [];
    return all.filter(
      (file) =>
        (folder === "all" || file.folder === folder) &&
        (tag === "all" || file.tags.includes(tag)) &&
        (!term.trim() || file.name.toLowerCase().includes(term.trim().toLowerCase())),
    );
  }, [documents.data, folder, tag, term]);

  const active = files.find((file) => file.id === openId) ?? null;

  return (
    <PlatformSurface
      persona={persona}
      title={tr("Documents")}
      description={tr("Files, versions, permissions and activity for every engagement.")}
    >
      <AsyncState query={documents} skeleton={<CardSkeleton rows={6} />}>
        {(data) => (
          <div className="space-y-6">
            <div className="grid gap-3 lg:grid-cols-[minmax(0,1fr)_auto]">
              <div className="relative">
                <Search className="pointer-events-none absolute start-3 top-1/2 size-4 -translate-y-1/2 text-muted-foreground" aria-hidden />
                <Input
                  value={term}
                  onChange={(event) => setTerm(event.target.value)}
                  placeholder={tr("Search files")}
                  aria-label={tr("Search files")}
                  className="ps-9"
                />
              </div>
              <div className="flex flex-wrap gap-2">
                <Button
                  size="sm"
                  variant={folder === "all" ? "default" : "outline"}
                  onClick={() => setFolder("all")}
                >
                  {tr("All folders")}
                </Button>
                {data.folders.map((item) => (
                  <Button
                    key={item.id}
                    size="sm"
                    variant={folder === item.name ? "default" : "outline"}
                    onClick={() => setFolder(item.name)}
                  >
                    {tr(item.name)} ({item.count})
                  </Button>
                ))}
              </div>
            </div>

            <div className="flex flex-wrap gap-2">
              <Button size="sm" variant={tag === "all" ? "secondary" : "ghost"} onClick={() => setTag("all")}>
                {tr("All tags")}
              </Button>
              {data.tags.map((item) => (
                <Button
                  key={item}
                  size="sm"
                  variant={tag === item ? "secondary" : "ghost"}
                  onClick={() => setTag(item)}
                >
                  #{tr(item)}
                </Button>
              ))}
            </div>

            {files.length ? (
              <div className="grid gap-3 md:grid-cols-2 xl:grid-cols-3">
                {files.map((file) => (
                  <Panel
                    key={file.id}
                    className={cn("space-y-2", active?.id === file.id && "border-primary/50")}
                  >
                    <div className="flex items-start justify-between gap-2">
                      <div className="min-w-0">
                        <p className="truncate font-medium">{file.name}</p>
                        <p className="text-xs text-muted-foreground">
                          {tr(file.folder)} · {file.type} · {file.size}
                        </p>
                      </div>
                      {file.restricted ? (
                        <Badge variant="outline" className="gap-1">
                          <Lock className="size-3" aria-hidden />
                          {tr("Restricted")}
                        </Badge>
                      ) : null}
                    </div>
                    <div className="flex flex-wrap gap-1">
                      {file.tags.map((item) => (
                        <Badge key={item} variant="secondary">
                          #{tr(item)}
                        </Badge>
                      ))}
                    </div>
                    <p className="text-xs text-muted-foreground">
                      {file.owner}{" · "}{tr("updated")}{" "}{file.updatedAt}
                    </p>
                    <div className="flex flex-wrap gap-2">
                      <Button size="sm" variant="outline" onClick={() => setOpenId(file.id)}>
                        <FileText className="size-3.5" aria-hidden />
                        {tr("Preview")}
                      </Button>
                      <Button size="sm" variant="ghost">
                        <Download className="size-3.5" aria-hidden />
                        {tr("Download")}
                      </Button>
                      <ConfirmAction
                        trigger={
                          <Button size="sm" variant="ghost">
                            <Share2 className="size-3.5" aria-hidden />
                            {tr("Share")}
                          </Button>
                        }
                        title={tr("Share this file")}
                        description={tr("Anyone you share it with can see the current version and every future update.")}
                        details={[
                          { label: "File", value: file.name },
                          { label: "Access", value: "View only" },
                        ]}
                        acknowledgement={tr("I understand this makes the file visible outside my team.")}
                        confirmLabel={tr("Create share link")}
                        onConfirm={() => setShared(file.name)}
                      />
                    </div>
                  </Panel>
                ))}
              </div>
            ) : (
              <EmptyState title={tr("No files match")} body={tr("Clear the search or pick another folder.")} />
            )}

            {shared ? (
              <Panel variant="muted" className="text-sm">
                {tr("A view-only link for")}{" "}{shared}{" "}{tr("was created and copied to your clipboard.")}
              </Panel>
            ) : null}

            {active ? (
              <Section title={`${tr("Preview")} — ${active.name}`}>
                <div className="grid gap-4 lg:grid-cols-2">
                  <Panel className="space-y-2">
                    <Text token="label">{tr("Contents")}</Text>
                    <p className="whitespace-pre-line text-sm text-muted-foreground">{active.previewText}</p>
                  </Panel>
                  <Panel className="space-y-3">
                    <Text token="label">{tr("Permissions")}</Text>
                    <KeyValue
                      items={active.permissions.map((permission) => ({
                        label: permission.role,
                        value: permission.access,
                      }))}
                    />
                  </Panel>
                </div>
                <div className="grid gap-4 lg:grid-cols-2">
                  <div>
                    <Text token="label">{tr("Versions")}</Text>
                    <DataTable
                      columns={["Version", "Author", "When", "Note"]}
                      rows={active.versions.map((version) => ({
                        id: version.id,
                        cells: [version.label, version.author, version.at, version.note],
                      }))}
                    />
                  </div>
                  <div>
                    <Text token="label">{tr("Activity")}</Text>
                    <DataTable
                      columns={["When", "Who", "Action"]}
                      rows={active.activity.map((entry) => ({
                        id: entry.id,
                        cells: [entry.at, entry.actor, entry.action],
                      }))}
                    />
                  </div>
                </div>
              </Section>
            ) : null}
          </div>
        )}
      </AsyncState>
    </PlatformSurface>
  );
}

export function DataRoomView({ persona }: { persona?: SurfacePersona }) {
  const tr = useTr();
  const room = useDataRoom();
  const [requested, setRequested] = useState<string | null>(null);

  return (
    <PlatformSurface
      persona={persona}
      title={tr("Secure data room")}
      description={tr("Restricted project files with role-based access, expiry and download control.")}
    >
      <AsyncState query={room} skeleton={<CardSkeleton rows={5} />}>
        {(data) => (
          <div className="space-y-6">
            <Panel className="space-y-3">
              <KeyValue
                items={[
                  { label: "Project", value: data.project },
                  { label: "Status", value: data.status },
                  { label: tr("Access expires"), value: data.expiresAt },
                  { label: tr("Download control"), value: data.downloadControl },
                ]}
              />
            </Panel>

            <Section title={tr("Restricted files")}>
              <DataTable
                columns={["File", "Classification", "Size"]}
                rows={data.files.map((file) => ({
                  id: file.id,
                  cells: [file.name, file.classification, file.size],
                  status: data.downloadControl,
                }))}
              />
            </Section>

            <Section title={tr("Role permissions")}>
              <DataTable
                columns={["Role", "Access", "People"]}
                rows={data.roles.map((role) => ({
                  id: role.role,
                  cells: [role.role, role.access, String(role.members)],
                }))}
              />
            </Section>

            <Section
              title={tr("Access log")}
              description={tr("Every open, download and permission change is recorded.")}
              action={
                <ConfirmAction
                  trigger={<Button size="sm">{tr("Request download access")}</Button>}
                  title={tr("Request download access")}
                  description={tr("The project owner reviews this request. Downloads are watermarked with your name.")}
                  details={[{ label: tr("Data room"), value: data.project }]}
                  acknowledgement={tr("I understand my downloads are logged and watermarked.")}
                  confirmLabel={tr("Send request")}
                  onConfirm={() => setRequested(data.project)}
                />
              }
            >
              {requested ? (
                <Panel variant="muted" className="mb-3 text-sm">
                  {tr("Request sent for")}{" "}{requested}{". "}{tr("You will be notified when the owner decides.")}
                </Panel>
              ) : null}
              <DataTable
                columns={["When", "Who", "Action", "File"]}
                rows={data.accessLog.map((entry) => ({
                  id: entry.id,
                  cells: [entry.at, entry.actor, entry.action, entry.file],
                }))}
              />
            </Section>
          </div>
        )}
      </AsyncState>
    </PlatformSurface>
  );
}
