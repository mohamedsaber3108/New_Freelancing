/**
 * Vetting queue (Spec 09 task 6). Lists the USAM Verified Pro cases by stage. For an interview
 * the page shows the rule score and its concerns next to the answers; the score is advice. Staff
 * pass or fail the interview, then approve or reject the portfolio. Approving awards the badge.
 * Each decision needs a note and a fresh step-up.
 */
import { keepPreviousData, useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import { toast } from "sonner";

import { EmptyState } from "@/components/states/state-views";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { useAdminT } from "@/i18n/admin";
import { useI18n } from "@/i18n/provider";
import { IS_MOCK_TRANSPORT } from "@/services/api-client";
import { staffVettingService, type StaffVettingCase } from "@/services/trust";

import { VETTING_STAGES, awardsBadge, vettingDecisions, type VettingDecision } from "./queues";
import {
  Heading,
  ListFrame,
  LiveOnly,
  PAGE_SIZE,
  Pager,
  ReasonDialog,
  codeLabel,
  failToast,
} from "./users-pages";

function Detail({ c }: { c: StaffVettingCase }) {
  const t = useAdminT();
  const concerns = c.interview?.baseline?.concerns ?? [];
  const answers = Object.entries(c.interview?.answers ?? {});
  if (!c.interview) return null;
  return (
    <div className="grid gap-2 rounded-md border p-3 text-sm" data-testid="admin-vetting-detail">
      {concerns.length > 0 ? (
        <div>
          <p className="font-medium">{t("admin.vetting.concerns")}</p>
          <ul className="list-disc ps-5">
            {concerns.map((x) => (
              <li key={x}>
                <bdi dir="auto">{x}</bdi>
              </li>
            ))}
          </ul>
        </div>
      ) : null}
      <div>
        <p className="font-medium">{t("admin.vetting.answers")}</p>
        <ul className="grid gap-1">
          {answers.map(([id, text]) => (
            <li key={id}>
              <bdi dir="auto">{text}</bdi>
            </li>
          ))}
        </ul>
      </div>
    </div>
  );
}

export function AdminVettingPage() {
  const t = useAdminT();
  const { formatDate } = useI18n();
  const client = useQueryClient();
  const [stage, setStage] = useState<string>("");
  const [page, setPage] = useState(1);
  const [open, setOpen] = useState<string | null>(null);
  const [pending, setPending] = useState<{ c: StaffVettingCase; d: VettingDecision } | null>(null);
  const query = useQuery({
    queryKey: ["admin", "vetting", stage, page],
    queryFn: () => staffVettingService.cases(stage ? { page, page_size: PAGE_SIZE, stage } : { page, page_size: PAGE_SIZE }),
    enabled: !IS_MOCK_TRANSPORT,
    placeholderData: keepPreviousData,
  });
  const decide = useMutation({
    mutationFn: (note: string) => staffVettingService.decide(pending!.c.uuid, pending!.d, note),
    onSuccess: () => {
      toast.success(t("admin.vetting.done"));
      setPending(null);
      void client.invalidateQueries({ queryKey: ["admin", "vetting"] });
    },
    onError: (error) => failToast(t, error),
  });
  return (
    <LiveOnly id="vetting">
      <Heading title={t("admin.vetting.title")} lead={t("admin.vetting.lead")} />
      <div className="flex flex-wrap items-center gap-2" role="group" aria-label={t("admin.vetting.filter.stage")}>
        {["", ...VETTING_STAGES].map((s) => (
          <Button
            key={s || "all"}
            size="sm"
            variant={stage === s ? "default" : "outline"}
            aria-pressed={stage === s}
            onClick={() => {
              setStage(s);
              setPage(1);
            }}
          >
            {s ? codeLabel(t, "admin.vetting.stage", s) : t("admin.vetting.stage.all")}
          </Button>
        ))}
      </div>
      <ListFrame<StaffVettingCase>
        query={query}
        empty={<EmptyState title={t("admin.vetting.empty.title")} body={t("admin.vetting.empty.body")} />}
      >
        {(rows, count) => (
          <>
            <Table data-testid="admin-vetting-table">
              <TableHeader>
                <TableRow>
                  <TableHead scope="col">{t("admin.vetting.col.provider")}</TableHead>
                  <TableHead scope="col">{t("admin.vetting.col.role")}</TableHead>
                  <TableHead scope="col">{t("admin.vetting.col.stage")}</TableHead>
                  <TableHead scope="col">{t("admin.vetting.col.score")}</TableHead>
                  <TableHead scope="col">{t("admin.vetting.col.opened")}</TableHead>
                  <TableHead scope="col">
                    <span className="sr-only">{t("admin.col.actions")}</span>
                  </TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {rows.map((c) => (
                  <TableRow key={c.uuid}>
                    <TableCell>
                      <bdi dir="ltr" className="text-xs">
                        {c.provider}
                      </bdi>
                    </TableCell>
                    <TableCell>
                      <bdi dir="auto">{c.role}</bdi>
                    </TableCell>
                    <TableCell>
                      <Badge variant="secondary">{codeLabel(t, "admin.vetting.stage", c.stage)}</Badge>
                    </TableCell>
                    <TableCell>
                      {typeof c.interview?.baseline?.score === "number" ? (
                        <bdi>{c.interview.baseline.score}</bdi>
                      ) : (
                        t("admin.vetting.score.none")
                      )}
                    </TableCell>
                    <TableCell>
                      <bdi>{formatDate(c.created_at)}</bdi>
                    </TableCell>
                    <TableCell>
                      <div className="flex flex-wrap gap-2">
                        {c.interview ? (
                          <Button size="sm" variant="ghost" onClick={() => setOpen(open === c.uuid ? null : c.uuid)}>
                            {t("admin.vetting.view")}
                          </Button>
                        ) : null}
                        {vettingDecisions(c).map((d) => (
                          <Button
                            key={d}
                            size="sm"
                            variant={d === "fail" || d === "reject" ? "destructive" : "outline"}
                            onClick={() => setPending({ c, d })}
                          >
                            {t(`admin.vetting.${d}`)}
                          </Button>
                        ))}
                      </div>
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
            {rows.filter((c) => c.uuid === open).map((c) => <Detail key={c.uuid} c={c} />)}
            <Pager page={page} count={count} onPage={setPage} />
          </>
        )}
      </ListFrame>
      <ReasonDialog
        open={pending !== null}
        onOpenChange={(o) => !o && setPending(null)}
        title={pending ? t(`admin.vetting.${pending.d}`) : ""}
        description={`${t("admin.vetting.dialog.body")}${pending && awardsBadge(pending.d) ? ` ${t("admin.vetting.badge.warning")}` : ""}`}
        label={t("admin.vetting.dialog.note")}
        confirmLabel={pending ? t(`admin.vetting.${pending.d}`) : ""}
        destructive={pending?.d === "fail" || pending?.d === "reject"}
        pending={decide.isPending}
        onConfirm={(note) => decide.mutate(note)}
      />
    </LiveOnly>
  );
}
