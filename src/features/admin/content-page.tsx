/**
 * Admin content (Spec 12, task 8): help centre articles. Every article is a draft until a staff
 * member presses Publish. An article written by the AI is marked "AI draft" and cannot reach the
 * public site any other way. Text is plain text in English and Arabic; publishing needs an
 * English title and body.
 */
import { keepPreviousData, useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState, type FormEvent } from "react";
import { toast } from "@/lib/toast";

import { AsyncState, InlineLoading } from "@/components/states/state-views";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { DataTable } from "@/components/ui/data-table";
import { Textarea } from "@/components/ui/textarea";
import { useAdminT, type AdminMessageKey } from "@/i18n/admin";
import { useI18n } from "@/i18n/provider";
import { IS_MOCK_TRANSPORT } from "@/services/api-client";
import {
  staffControl,
  type HelpArticleDetail,
  type HelpArticleInput,
  type HelpArticleRow,
} from "@/services/staff-control";

import {
  Heading,
  ListFrame,
  LiveOnly,
  PAGE_SIZE,
  Pager,
  codeLabel,
  failToast,
} from "./users-pages";

const TEXT_FIELDS = [
  "slug",
  "category",
  "title_en",
  "title_ar",
  "excerpt_en",
  "excerpt_ar",
] as const;
const BODY_FIELDS = ["body_en", "body_ar"] as const;
const EMPTY: HelpArticleInput = {
  slug: "",
  category: "general",
  title_en: "",
  title_ar: "",
  excerpt_en: "",
  excerpt_ar: "",
  body_en: "",
  body_ar: "",
};

function Editor({ uuid, onClose }: { uuid: string | "new" | null; onClose: () => void }) {
  const t = useAdminT();
  const client = useQueryClient();
  const isNew = uuid === "new";
  const detail = useQuery({
    queryKey: ["admin", "article", uuid],
    queryFn: () => staffControl.article(uuid!),
    enabled: !!uuid && !isNew,
  });
  return (
    <Dialog open={!!uuid} onOpenChange={(open) => !open && onClose()}>
      <DialogContent className="max-w-2xl">
        <DialogHeader>
          <DialogTitle>{t(isNew ? "admin.ctl.cms.new" : "admin.ctl.cms.edit")}</DialogTitle>
          <DialogDescription>{t("admin.ctl.cms.draftnote")}</DialogDescription>
        </DialogHeader>
        {isNew ? (
          <Form
            key="new"
            initial={EMPTY}
            article={null}
            onDone={() => {
              void client.invalidateQueries({ queryKey: ["admin", "articles"] });
              onClose();
            }}
          />
        ) : (
          <AsyncState query={detail} skeleton={<InlineLoading label={t("admin.table.loading")} />}>
            {(a) => (
              <Form
                key={a.uuid + a.updated_at}
                initial={a}
                article={a}
                onDone={() => {
                  void client.invalidateQueries({ queryKey: ["admin", "articles"] });
                  void client.invalidateQueries({ queryKey: ["admin", "article", uuid] });
                }}
              />
            )}
          </AsyncState>
        )}
      </DialogContent>
    </Dialog>
  );
}

function Form({
  initial,
  article,
  onDone,
}: {
  initial: HelpArticleInput;
  article: HelpArticleDetail | null;
  onDone: () => void;
}) {
  const t = useAdminT();
  const [draft, setDraft] = useState<HelpArticleInput>(initial);
  const save = useMutation({
    mutationFn: () =>
      article ? staffControl.updateArticle(article.uuid, draft) : staffControl.createArticle(draft),
    onSuccess: () => {
      toast.success(t("admin.ctl.cms.saved"));
      onDone();
    },
    onError: (error) => failToast(t, error),
  });
  const act = useMutation({
    mutationFn: (a: "publish" | "unpublish" | "archive") =>
      staffControl.articleAct(article!.uuid, a),
    onSuccess: (_d, a) => {
      toast.success(t(`admin.ctl.cms.${a}.done` as AdminMessageKey));
      onDone();
    },
    onError: (error) => failToast(t, error),
  });
  const submit = (e: FormEvent) => {
    e.preventDefault();
    save.mutate();
  };
  return (
    <form className="grid max-h-[70vh] gap-3 overflow-y-auto" onSubmit={submit}>
      {article?.source === "ai" ? (
        <p className="rounded-md border border-border bg-muted p-2 text-sm">
          {t("admin.ctl.cms.aidraft")}
        </p>
      ) : null}
      {TEXT_FIELDS.map((f) => (
        <div key={f} className="grid gap-1">
          <Label htmlFor={`cms-${f}`}>{t(`admin.ctl.cms.f.${f}` as AdminMessageKey)}</Label>
          <Input
            id={`cms-${f}`}
            value={draft[f] ?? ""}
            maxLength={f.startsWith("excerpt") ? 500 : 255}
            dir={f.endsWith("_ar") ? "rtl" : f === "slug" ? "ltr" : "auto"}
            onChange={(e) => setDraft({ ...draft, [f]: e.target.value })}
          />
        </div>
      ))}
      {BODY_FIELDS.map((f) => (
        <div key={f} className="grid gap-1">
          <Label htmlFor={`cms-${f}`}>{t(`admin.ctl.cms.f.${f}` as AdminMessageKey)}</Label>
          <Textarea
            id={`cms-${f}`}
            rows={6}
            value={draft[f] ?? ""}
            dir={f.endsWith("_ar") ? "rtl" : "auto"}
            onChange={(e) => setDraft({ ...draft, [f]: e.target.value })}
          />
        </div>
      ))}
      <div className="flex flex-wrap gap-2">
        <Button type="submit" disabled={save.isPending || !draft.slug || !draft.title_en}>
          {t("admin.ctl.cms.save")}
        </Button>
        {article && article.status !== "published" ? (
          <Button
            type="button"
            variant="default"
            disabled={act.isPending}
            onClick={() => act.mutate("publish")}
          >
            {t("admin.ctl.cms.publish")}
          </Button>
        ) : null}
        {article && article.status === "published" ? (
          <Button
            type="button"
            variant="outline"
            disabled={act.isPending}
            onClick={() => act.mutate("unpublish")}
          >
            {t("admin.ctl.cms.unpublish")}
          </Button>
        ) : null}
        {article && article.status !== "archived" ? (
          <Button
            type="button"
            variant="outline"
            disabled={act.isPending}
            onClick={() => act.mutate("archive")}
          >
            {t("admin.ctl.cms.archive")}
          </Button>
        ) : null}
      </div>
    </form>
  );
}

export function AdminContentPage() {
  const t = useAdminT();
  const { formatDate } = useI18n();
  const [page, setPage] = useState(1);
  const [status, setStatus] = useState("");
  const [open, setOpen] = useState<string | null>(null);
  const query = useQuery({
    queryKey: ["admin", "articles", page, status],
    queryFn: () =>
      staffControl.articles({ page, page_size: PAGE_SIZE, ...(status ? { status } : {}) }),
    enabled: !IS_MOCK_TRANSPORT,
    placeholderData: keepPreviousData,
  });
  return (
    <LiveOnly id="content">
      <Heading title={t("admin.ctl.cms.title")} lead={t("admin.ctl.cms.lead")} />
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div className="grid gap-1">
          <Label htmlFor="cms-status">{t("admin.col.status")}</Label>
          <select
            id="cms-status"
            value={status}
            onChange={(e) => {
              setStatus(e.target.value);
              setPage(1);
            }}
            className="h-9 rounded-md border border-input bg-background px-2 text-sm"
          >
            <option value="">{t("admin.ctl.filter.all")}</option>
            {(["draft", "published", "archived"] as const).map((s) => (
              <option key={s} value={s}>
                {codeLabel(t, "admin.ctl.cms.status", s)}
              </option>
            ))}
          </select>
        </div>
        <Button onClick={() => setOpen("new")}>{t("admin.ctl.cms.new")}</Button>
      </div>
      <ListFrame<HelpArticleRow> query={query}>
        {(rows, count) => (
          <>
            <DataTable
              bare
              testId="admin-articles-table"
              caption={t("admin.ctl.cms.title")}
              rows={rows}
              rowId={(r) => String(r.uuid)}
              columns={[
              {
                id: "c0",
                header: t("admin.ctl.cms.f.title_en"),
                cell: (r) => (
                  <>
                    <Button variant="link" className="h-auto p-0" onClick={() => setOpen(r.uuid)}>
                      <bdi dir="auto">{r.title_en}</bdi>
                    </Button>
                  </>
                ),
              },
              {
                id: "c1",
                header: t("admin.ctl.cms.f.category"),
                cell: (r) => (
                  <>
                    <bdi dir="ltr">{r.category}</bdi>
                  </>
                ),
              },
              {
                id: "c2",
                header: t("admin.col.status"),
                cell: (r) => (
                  <>
                    <Badge variant={r.status === "published" ? "default" : "secondary"}>
                      {codeLabel(t, "admin.ctl.cms.status", r.status)}
                    </Badge>
                  </>
                ),
              },
              {
                id: "c3",
                header: t("admin.ctl.cms.source"),
                cell: (r) => (
                  <>
                    {codeLabel(t, "admin.ctl.cms.source", r.source)}
                  </>
                ),
              },
              {
                id: "c4",
                header: t("admin.ctl.fin.col.when"),
                cell: (r) => (
                  <>
                    <bdi>{formatDate(r.updated_at)}</bdi>
                  </>
                ),
              },
              ]}
            />
            <Pager page={page} count={count} onPage={setPage} />
          </>
        )}
      </ListFrame>
      <Editor uuid={open} onClose={() => setOpen(null)} />
    </LiveOnly>
  );
}
