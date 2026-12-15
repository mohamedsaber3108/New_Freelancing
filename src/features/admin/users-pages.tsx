/**
 * Admin Users, Organisations and Verification queue (FRL-ADM-04).
 * Server-side paging and filters. Writes (suspend, restore, verification decision) always ask for
 * a written reason; the API also needs a fresh step-up, which the transport asks for on a 403.
 * Verification is a human decision only: nothing here calls an AI path.
 */
import { useMutation, useQuery, useQueryClient, keepPreviousData } from "@tanstack/react-query";
import { useEffect, useState, type FormEvent, type ReactNode } from "react";
import { toast } from "@/lib/toast";

import { AsyncState, EmptyState, InlineLoading } from "@/components/states/state-views";
import { Button } from "@/components/ui/button";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { DataTable } from "@/components/ui/data-table";
import { Textarea } from "@/components/ui/textarea";
import { useSession } from "@/hooks/use-session";
import { adminMessages, useAdminT, type AdminMessageKey } from "@/i18n/admin";
import { useI18n } from "@/i18n/provider";
import { IS_MOCK_TRANSPORT, toApiError } from "@/services/api-client";
import {
  staffService,
  type StaffOrganizationRow,
  type StaffUserRow,
  type StaffVerificationRow,
} from "@/services/staff";

import { visibleSections, type AdminSectionId } from "./sections";

export const PAGE_SIZE = 20;

export type T = (key: AdminMessageKey) => string;

/** Known codes get a translated label; an unknown code is shown as it came. */
export function codeLabel(t: T, prefix: string, code: string): string {
  const key = `${prefix}.${code}`;
  return key in adminMessages.en ? t(key as AdminMessageKey) : code;
}

export function Heading({ title, lead }: { title: string; lead: string }) {
  return (
    <>
      <h1 className="text-balance text-xl font-semibold tracking-[-0.02em] sm:text-2xl">{title}</h1>
      <p className="text-sm text-muted-foreground">{lead}</p>
    </>
  );
}

/** The staff endpoints do not exist in the demo transport, so show an honest empty frame. */
export function LiveOnly({ id, children }: { id: AdminSectionId; children: ReactNode }) {
  const t = useAdminT();
  const { user } = useSession();
  if (!visibleSections(user?.permissions).some((s) => s.id === id)) {
    return (
      <div data-testid="admin-section-forbidden">
        <EmptyState title={t("admin.forbidden.title")} body={t("admin.section.forbidden")} />
      </div>
    );
  }
  if (IS_MOCK_TRANSPORT) {
    return <EmptyState title={t("admin.live.only.title")} body={t("admin.live.only.body")} />;
  }
  return <>{children}</>;
}

export function Pager({
  page,
  count,
  onPage,
}: {
  page: number;
  count: number;
  onPage: (page: number) => void;
}) {
  const t = useAdminT();
  const { formatNumber } = useI18n();
  const pages = Math.max(1, Math.ceil(count / PAGE_SIZE));
  return (
    <nav
      className="flex flex-wrap items-center justify-between gap-2"
      aria-label={t("admin.table.page")}
    >
      <p className="text-sm text-muted-foreground" aria-live="polite">
        {t("admin.table.page")} <bdi>{formatNumber(page)}</bdi> {t("admin.table.of")}{" "}
        <bdi>{formatNumber(pages)}</bdi> · {t("admin.table.total")} <bdi>{formatNumber(count)}</bdi>
      </p>
      <div className="flex gap-2">
        <Button variant="outline" size="sm" disabled={page <= 1} onClick={() => onPage(page - 1)}>
          {t("admin.table.prev")}
        </Button>
        <Button
          variant="outline"
          size="sm"
          disabled={page >= pages}
          onClick={() => onPage(page + 1)}
        >
          {t("admin.table.next")}
        </Button>
      </div>
    </nav>
  );
}

/** Text search box. The query changes only on submit, so typing never fires a request. */
function SearchBox({
  label,
  onSearch,
  children,
}: {
  label: string;
  onSearch: (q: string) => void;
  children?: ReactNode;
}) {
  const t = useAdminT();
  const [text, setText] = useState("");
  const submit = (event: FormEvent) => {
    event.preventDefault();
    onSearch(text.trim());
  };
  return (
    <form className="flex flex-wrap items-end gap-2" role="search" onSubmit={submit}>
      <div className="grid gap-1">
        <Label htmlFor="admin-search">{label}</Label>
        <Input
          id="admin-search"
          type="search"
          value={text}
          maxLength={100}
          onChange={(e) => setText(e.target.value)}
          className="w-64 max-w-full"
        />
      </div>
      {children}
      <Button type="submit" variant="secondary">
        {t("admin.table.search")}
      </Button>
    </form>
  );
}

export function ListFrame<R>({
  query,
  children,
  empty,
}: {
  query: Parameters<typeof AsyncState<{ results: R[]; count: number }>>[0]["query"];
  children: (rows: R[], count: number) => ReactNode;
  empty?: ReactNode;
}) {
  const t = useAdminT();
  return (
    <AsyncState
      query={query}
      skeleton={<InlineLoading label={t("admin.table.loading")} />}
      isEmpty={(page) => page.results.length === 0}
      empty={
        empty ?? (
          <EmptyState title={t("admin.table.empty.title")} body={t("admin.table.empty.body")} />
        )
      }
    >
      {(page) => children(page.results, page.count)}
    </AsyncState>
  );
}

/** Dialog that collects the required reason, then runs the action. */
export function ReasonDialog({
  open,
  onOpenChange,
  title,
  description,
  label,
  confirmLabel,
  destructive,
  pending,
  onConfirm,
  templates,
}: {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  title: string;
  description: string;
  label: string;
  confirmLabel: string;
  destructive?: boolean;
  pending: boolean;
  onConfirm: (reason: string) => void;
  /** Ready-made reasons. Choosing one fills the box; staff can still edit the text. */
  templates?: { key: string; text: string }[];
}) {
  const t = useAdminT();
  const [reason, setReason] = useState("");
  const clean = reason.trim();
  // Clear on every close path: Cancel, Escape, outside click, or the parent closing after success.
  useEffect(() => {
    if (!open) setReason("");
  }, [open]);
  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent>
        <form
          className="grid gap-4"
          onSubmit={(e) => {
            e.preventDefault();
            if (clean) onConfirm(clean);
          }}
        >
          <DialogHeader>
            <DialogTitle>{title}</DialogTitle>
            <DialogDescription>{description}</DialogDescription>
          </DialogHeader>
          {templates && templates.length > 0 ? (
            <div
              className="flex flex-wrap gap-2"
              role="group"
              aria-label={t("admin.ctl.templates")}
            >
              {templates.map((tpl) => (
                <Button
                  key={tpl.key}
                  type="button"
                  variant="outline"
                  size="sm"
                  onClick={() => setReason(tpl.text)}
                >
                  {tpl.text.length > 40 ? `${tpl.text.slice(0, 38)}…` : tpl.text}
                </Button>
              ))}
            </div>
          ) : null}
          <div className="grid gap-1">
            <Label htmlFor="admin-reason">{label}</Label>
            <Textarea
              id="admin-reason"
              value={reason}
              maxLength={500}
              required
              aria-describedby="admin-reason-hint"
              onChange={(e) => setReason(e.target.value)}
            />
            <p id="admin-reason-hint" className="text-xs text-muted-foreground">
              {t("admin.reason.hint")}
            </p>
          </div>
          <DialogFooter className="gap-2">
            <Button type="button" variant="outline" onClick={() => onOpenChange(false)}>
              {t("admin.action.cancel")}
            </Button>
            <Button
              type="submit"
              variant={destructive ? "destructive" : "default"}
              disabled={!clean || pending}
            >
              {pending ? t("admin.action.working") : confirmLabel}
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  );
}

export function failToast(t: T, error: unknown) {
  const message = toApiError(error).message;
  toast.error(message || t("admin.action.failed"));
}

// ── Users ────────────────────────────────────────────────────────────────────

const USER_STATUSES = ["active", "pending", "suspended", "deactivated", "deleted"] as const;

function UserDialog({ uuid, onClose }: { uuid: string | null; onClose: () => void }) {
  const t = useAdminT();
  const { formatDate } = useI18n();
  const { user: me } = useSession();
  const client = useQueryClient();
  const [asking, setAsking] = useState(false);
  const detail = useQuery({
    queryKey: ["admin", "user", uuid],
    queryFn: () => staffService.user(uuid!),
    enabled: !!uuid,
  });
  const user = detail.data;
  const suspended = user?.status === "suspended";
  const isSelf = !!user && user.uuid === me?.id;

  const change = useMutation({
    mutationFn: (reason: string) => staffService.setSuspended(uuid!, !suspended, reason),
    onSuccess: () => {
      toast.success(t(suspended ? "admin.user.unsuspended.done" : "admin.user.suspended.done"));
      setAsking(false);
      void client.invalidateQueries({ queryKey: ["admin", "users"] });
      void client.invalidateQueries({ queryKey: ["admin", "user", uuid] });
    },
    onError: (error) => failToast(t, error),
  });

  return (
    <>
      <Dialog open={!!uuid} onOpenChange={(open) => !open && onClose()}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>{t("admin.user.detail")}</DialogTitle>
            <DialogDescription>
              <bdi dir="auto">{user?.email ?? ""}</bdi>
            </DialogDescription>
          </DialogHeader>
          <AsyncState query={detail} skeleton={<InlineLoading label={t("admin.table.loading")} />}>
            {(u) => (
              <div className="grid gap-4 text-sm">
                <dl className="grid grid-cols-[auto_1fr] gap-x-4 gap-y-1">
                  <dt className="text-muted-foreground">{t("admin.col.status")}</dt>
                  <dd>{codeLabel(t, "admin.status", u.status)}</dd>
                  <dt className="text-muted-foreground">{t("admin.col.role")}</dt>
                  <dd>
                    <bdi>{u.role}</bdi>
                  </dd>
                  <dt className="text-muted-foreground">{t("admin.col.joined")}</dt>
                  <dd>
                    <bdi>{formatDate(u.date_joined)}</bdi>
                  </dd>
                </dl>
                <section aria-labelledby="admin-user-orgs">
                  <h2 id="admin-user-orgs" className="mb-1 font-medium">
                    {t("admin.user.orgs")}
                  </h2>
                  {u.organisations.length === 0 ? (
                    <p className="text-muted-foreground">{t("admin.user.orgs.none")}</p>
                  ) : (
                    <ul className="grid gap-1">
                      {u.organisations.map((o) => (
                        <li key={o.uuid} className="flex flex-wrap gap-x-2">
                          <bdi dir="auto" className="font-medium">
                            {o.name}
                          </bdi>
                          <span className="text-muted-foreground">
                            <bdi>{o.role}</bdi>
                            {o.is_owner ? ` · ${t("admin.user.owner")}` : ""}
                          </span>
                        </li>
                      ))}
                    </ul>
                  )}
                </section>
                <section aria-labelledby="admin-user-risk">
                  <h2 id="admin-user-risk" className="mb-1 font-medium">
                    {t("admin.ctl.user.risk")}
                  </h2>
                  {u.risk_signals.length === 0 ? (
                    <p className="text-muted-foreground">{t("admin.ctl.user.risk.none")}</p>
                  ) : (
                    <ul className="grid gap-1" data-testid="admin-user-risk">
                      {u.risk_signals.map((r) => (
                        <li key={r.uuid} className="flex flex-wrap gap-x-2">
                          <bdi dir="ltr" className="font-medium">
                            {r.signal}
                          </bdi>
                          <span className="text-muted-foreground">
                            {codeLabel(t, "admin.ctl.user.severity", r.severity)}
                            {r.resolved ? ` · ${t("admin.ctl.user.resolved")}` : ""} ·{" "}
                            <bdi>{formatDate(r.created_at)}</bdi>
                          </span>
                        </li>
                      ))}
                    </ul>
                  )}
                </section>
                <section aria-labelledby="admin-user-sessions">
                  <h2 id="admin-user-sessions" className="mb-1 font-medium">
                    {t("admin.ctl.user.sessions")}
                  </h2>
                  {u.sessions.length === 0 ? (
                    <p className="text-muted-foreground">{t("admin.ctl.user.sessions.none")}</p>
                  ) : (
                    <ul className="grid gap-1" data-testid="admin-user-sessions">
                      {u.sessions.map((s) => (
                        <li key={s.uuid} className="text-muted-foreground">
                          <bdi dir="auto">
                            {[s.device, s.browser].filter(Boolean).join(" · ") || "—"}
                          </bdi>{" "}
                          · <bdi>{formatDate(s.last_active)}</bdi>
                          {s.revoked ? ` · ${t("admin.ctl.user.revoked")}` : ""}
                        </li>
                      ))}
                    </ul>
                  )}
                </section>
                <p className="text-xs text-muted-foreground">
                  {t(suspended ? "admin.user.unsuspend.hint" : "admin.user.suspend.hint")}
                </p>
                {isSelf && <p className="text-xs">{t("admin.user.self")}</p>}
              </div>
            )}
          </AsyncState>
          <DialogFooter>
            <Button
              variant={suspended ? "default" : "destructive"}
              disabled={!user || isSelf || (user.status !== "active" && !suspended)}
              onClick={() => setAsking(true)}
            >
              {t(suspended ? "admin.user.unsuspend" : "admin.user.suspend")}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
      <ReasonDialog
        open={asking}
        onOpenChange={setAsking}
        title={t(suspended ? "admin.user.unsuspend" : "admin.user.suspend")}
        description={t(suspended ? "admin.user.unsuspend.hint" : "admin.user.suspend.hint")}
        label={t("admin.reason.label")}
        confirmLabel={t("admin.action.confirm")}
        destructive={!suspended}
        pending={change.isPending}
        onConfirm={(reason) => change.mutate(reason)}
      />
    </>
  );
}

export function AdminUsersPage() {
  const t = useAdminT();
  const { formatDate } = useI18n();
  const [page, setPage] = useState(1);
  const [q, setQ] = useState("");
  const [status, setStatus] = useState("");
  const [open, setOpen] = useState<string | null>(null);

  const query = useQuery({
    queryKey: ["admin", "users", page, q, status],
    queryFn: () =>
      staffService.users({
        page,
        page_size: PAGE_SIZE,
        q: q || undefined,
        status: status || undefined,
      }),
    enabled: !IS_MOCK_TRANSPORT,
    placeholderData: keepPreviousData,
  });

  return (
    <>
      <Heading title={t("admin.users.title")} lead={t("admin.users.lead")} />
      <LiveOnly id="users">
        <SearchBox
          label={t("admin.users.search")}
          onSearch={(value) => {
            setQ(value);
            setPage(1);
          }}
        >
          <div className="grid gap-1">
            <Label htmlFor="admin-status">{t("admin.table.status")}</Label>
            <select
              id="admin-status"
              className="h-9 rounded-md border border-input bg-background px-2 text-sm"
              value={status}
              onChange={(e) => {
                setStatus(e.target.value);
                setPage(1);
              }}
            >
              <option value="">{t("admin.table.all")}</option>
              {USER_STATUSES.map((s) => (
                <option key={s} value={s}>
                  {t(`admin.status.${s}`)}
                </option>
              ))}
            </select>
          </div>
        </SearchBox>
        <ListFrame<StaffUserRow> query={query}>
          {(rows, count) => (
            <>
              <DataTable
                bare
                caption={t("admin.col.email")}
                rows={rows}
                rowId={(u) => String(u.uuid)}
                columns={[
                {
                  id: "c0",
                  header: t("admin.col.email"),
                  cell: (u) => (
                    <>
                      <bdi dir="auto">{u.email}</bdi>
                    </>
                  ),
                },
                {
                  id: "c1",
                  header: t("admin.col.name"),
                  cell: (u) => (
                    <>
                      <bdi dir="auto">{`${u.first_name} ${u.last_name}`.trim()}</bdi>
                    </>
                  ),
                },
                {
                  id: "c2",
                  header: t("admin.col.role"),
                  cell: (u) => (
                    <>
                      <bdi>{u.role}</bdi>
                    </>
                  ),
                },
                {
                  id: "c3",
                  header: t("admin.col.status"),
                  cell: (u) => (
                    <>
                      {codeLabel(t, "admin.status", u.status)}
                    </>
                  ),
                },
                {
                  id: "c4",
                  header: t("admin.col.joined"),
                  cell: (u) => (
                    <>
                      <bdi>{formatDate(u.date_joined)}</bdi>
                    </>
                  ),
                },
                {
                  id: "c5",
                  header: t("admin.col.actions"),
                  cell: (u) => (
                    <>
                      <Button variant="outline" size="sm" onClick={() => setOpen(u.uuid)}>
                        {t("admin.user.open")}
                      </Button>
                    </>
                  ),
                },
                ]}
              />
              <Pager page={page} count={count} onPage={setPage} />
            </>
          )}
        </ListFrame>
        <UserDialog uuid={open} onClose={() => setOpen(null)} />
      </LiveOnly>
    </>
  );
}

// ── Organisations ────────────────────────────────────────────────────────────

export function AdminOrganizationsPage() {
  const t = useAdminT();
  const { formatNumber } = useI18n();
  const [page, setPage] = useState(1);
  const [q, setQ] = useState("");
  const query = useQuery({
    queryKey: ["admin", "organizations", page, q],
    queryFn: () => staffService.organizations({ page, page_size: PAGE_SIZE, q: q || undefined }),
    enabled: !IS_MOCK_TRANSPORT,
    placeholderData: keepPreviousData,
  });

  return (
    <>
      <Heading title={t("admin.orgs.title")} lead={t("admin.orgs.lead")} />
      <LiveOnly id="organizations">
        <SearchBox
          label={t("admin.orgs.search")}
          onSearch={(value) => {
            setQ(value);
            setPage(1);
          }}
        />
        <ListFrame<StaffOrganizationRow> query={query}>
          {(rows, count) => (
            <>
              <DataTable
                bare
                caption={t("admin.col.org")}
                rows={rows}
                rowId={(o) => String(o.uuid)}
                columns={[
                {
                  id: "c0",
                  header: t("admin.col.org"),
                  cell: (o) => (
                    <>
                      <bdi dir="auto">{o.name}</bdi>
                    </>
                  ),
                },
                {
                  id: "c1",
                  header: t("admin.col.type"),
                  cell: (o) => (
                    <>
                      <bdi>{o.org_type}</bdi>
                    </>
                  ),
                },
                {
                  id: "c2",
                  header: t("admin.col.country"),
                  cell: (o) => (
                    <>
                      <bdi dir="auto">{o.country}</bdi>
                    </>
                  ),
                },
                {
                  id: "c3",
                  header: t("admin.col.members"),
                  cell: (o) => (
                    <>
                      <bdi>{formatNumber(o.member_count)}</bdi>
                    </>
                  ),
                },
                {
                  id: "c4",
                  header: t("admin.col.status"),
                  cell: (o) => (
                    <>
                      {t(o.is_active ? "admin.status.active" : "admin.status.inactive")}
                    </>
                  ),
                },
                ]}
              />
              <Pager page={page} count={count} onPage={setPage} />
            </>
          )}
        </ListFrame>
      </LiveOnly>
    </>
  );
}

// ── Verification queue ───────────────────────────────────────────────────────

function EvidenceDialog({
  row,
  onClose,
}: {
  row: StaffVerificationRow | null;
  onClose: () => void;
}) {
  const t = useAdminT();
  const client = useQueryClient();
  const [decision, setDecision] = useState<"approve" | "reject" | null>(null);
  const { user: me } = useSession();
  // Opening the evidence is an audited read: the query runs once per opening, never in the background.
  const evidence = useQuery({
    queryKey: ["admin", "evidence", row?.uuid],
    queryFn: () => staffService.evidence(row!.uuid),
    enabled: !!row,
    staleTime: 0,
    gcTime: 0,
    refetchOnWindowFocus: false,
    refetchOnReconnect: false,
    retry: false,
  });
  const own = !!row && row.user === me?.id;

  const decide = useMutation({
    mutationFn: (reason: string) => staffService.decide(row!.uuid, decision!, reason),
    onSuccess: () => {
      toast.success(
        t(
          decision === "approve"
            ? "admin.verification.approved.done"
            : "admin.verification.rejected.done",
        ),
      );
      setDecision(null);
      onClose();
      void client.invalidateQueries({ queryKey: ["admin", "verifications"] });
      void client.invalidateQueries({ queryKey: ["admin", "metrics"] });
    },
    onError: (error) => failToast(t, error),
  });

  return (
    <>
      <Dialog open={!!row} onOpenChange={(open) => !open && onClose()}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>{t("admin.verification.evidence")}</DialogTitle>
            <DialogDescription>
              <bdi dir="auto">{row?.user_email ?? ""}</bdi>
              {row ? ` · ${codeLabel(t, "admin.tier", row.tier)}` : ""}
            </DialogDescription>
          </DialogHeader>
          <AsyncState
            query={evidence}
            skeleton={<InlineLoading label={t("admin.table.loading")} />}
          >
            {(e) => (
              <div className="grid gap-3 text-sm">
                {e.note ? (
                  <p className="whitespace-pre-wrap rounded-md border border-border p-3">
                    <bdi dir="auto">{e.note}</bdi>
                  </p>
                ) : (
                  <p className="text-muted-foreground">{t("admin.verification.note.none")}</p>
                )}
                <p className="text-xs text-muted-foreground">{t("admin.verification.audited")}</p>
              </div>
            )}
          </AsyncState>
          <p className="text-xs text-muted-foreground">{t("admin.verification.human")}</p>
          {own && <p className="text-xs">{t("admin.verification.own")}</p>}
          <DialogFooter className="gap-2">
            <Button
              variant="destructive"
              disabled={!evidence.data || own}
              onClick={() => setDecision("reject")}
            >
              {t("admin.verification.reject")}
            </Button>
            <Button disabled={!evidence.data || own} onClick={() => setDecision("approve")}>
              {t("admin.verification.approve")}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
      <ReasonDialog
        open={decision !== null}
        onOpenChange={(open) => !open && setDecision(null)}
        title={t(
          decision === "reject" ? "admin.verification.reject" : "admin.verification.approve",
        )}
        description={t("admin.verification.human")}
        label={t("admin.verification.reason")}
        confirmLabel={t("admin.action.confirm")}
        destructive={decision === "reject"}
        pending={decide.isPending}
        onConfirm={(reason) => decide.mutate(reason)}
      />
    </>
  );
}

export function AdminVerificationPage() {
  const t = useAdminT();
  const { formatDate } = useI18n();
  const [page, setPage] = useState(1);
  const [open, setOpen] = useState<StaffVerificationRow | null>(null);
  const query = useQuery({
    queryKey: ["admin", "verifications", page],
    queryFn: () => staffService.verifications({ page, page_size: PAGE_SIZE }),
    enabled: !IS_MOCK_TRANSPORT,
    placeholderData: keepPreviousData,
  });

  return (
    <>
      <Heading title={t("admin.verification.title")} lead={t("admin.verification.lead")} />
      <LiveOnly id="verification">
        <ListFrame<StaffVerificationRow>
          query={query}
          empty={
            <EmptyState
              title={t("admin.verification.empty.title")}
              body={t("admin.verification.empty.body")}
            />
          }
        >
          {(rows, count) => (
            <>
              <DataTable
                bare
                caption={t("admin.verification.title")}
                rows={rows}
                rowId={(r) => String(r.uuid)}
                columns={[
                {
                  id: "c0",
                  header: t("admin.col.user"),
                  cell: (r) => (
                    <>
                      <bdi dir="auto">{r.user_email}</bdi>
                    </>
                  ),
                },
                {
                  id: "c1",
                  header: t("admin.col.tier"),
                  cell: (r) => (
                    <>
                      {codeLabel(t, "admin.tier", r.tier)}
                    </>
                  ),
                },
                {
                  id: "c2",
                  header: t("admin.col.submitted"),
                  cell: (r) => (
                    <>
                      <bdi>{formatDate(r.created_at)}</bdi>
                    </>
                  ),
                },
                {
                  id: "c3",
                  header: t("admin.col.actions"),
                  cell: (r) => (
                    <>
                      <Button variant="outline" size="sm" onClick={() => setOpen(r)}>
                        {t("admin.verification.view")}
                      </Button>
                    </>
                  ),
                },
                ]}
              />
              <Pager page={page} count={count} onPage={setPage} />
            </>
          )}
        </ListFrame>
        <EvidenceDialog row={open} onClose={() => setOpen(null)} />
      </LiveOnly>
    </>
  );
}
