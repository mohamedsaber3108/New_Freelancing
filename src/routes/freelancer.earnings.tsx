import { createFileRoute, Link } from "@tanstack/react-router";
import { useState } from "react";

import { meta } from "@/components/marketing/page-kit";
import { AsyncState, GridSkeleton } from "@/components/states/state-views";
import { Button } from "@/components/ui/button";
import { DataTable } from "@/components/ui/data-table";
import { MoneyAmount } from "@/design-system/money-amount";
import { Panel, StatCard } from "@/design-system/primitives";
import { DownloadIcon, downloadText } from "@/features/freelancer/growth";
import { FreelancerShell, Section } from "@/features/freelancer/kit";
import { PayoutDestinationsView } from "@/features/freelancer/payout-destinations";
import { useEarningsSummary } from "@/hooks/use-freelancer";
import { useI18n } from "@/i18n/provider";
import { IS_MOCK_TRANSPORT, toApiError } from "@/services/api-client";
import { freelancerService } from "@/services";

export const Route = createFileRoute("/freelancer/earnings")({
  head: () =>
    meta(
      "Earnings — USAM freelancer",
      "Pending, in escrow, available, paid out and fees from your own ledger, with a yearly summary and CSV export.",
    ),
  component: EarningsPage,
});

function EarningsPage() {
  const { tr } = useI18n();
  const summary = useEarningsSummary();
  const [busyYear, setBusyYear] = useState<number | null>(null);
  const [failed, setFailed] = useState<string | null>(null);

  const exportYear = async (year: number) => {
    setBusyYear(year);
    setFailed(null);
    try {
      const file = await freelancerService.earningsCsv(year);
      downloadText(file.filename, file.csv);
    } catch (error) {
      setFailed(toApiError(error).message);
    } finally {
      setBusyYear(null);
    }
  };

  return (
    <FreelancerShell
      title={tr("Earnings")}
      description={tr("Where your money is, read from your own ledger.")}
      actions={
        <Button asChild size="sm" variant="outline">
          <Link to="/freelancer/invoices">{tr("Invoices")}</Link>
        </Button>
      }
    >
      <AsyncState
        query={summary}
        skeleton={<GridSkeleton count={4} />}
        isEmpty={(d) => d.currencies.length === 0}
        empty={
          <Panel className="text-center text-sm text-muted-foreground">
            {tr("No earnings yet. Released milestones and paid links appear here.")}
          </Panel>
        }
      >
        {(data) => (
          <div className="space-y-8">
            {data.currencies.map((block) => (
              <Section key={block.currency} title={`${tr("Balances")} · ${block.currency}`}>
                <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
                  <StatCard label={tr("Available")} value={<MoneyAmount amount={block.available} currency={block.currency} />} tone="success" />
                  <StatCard label={tr("In escrow")} value={<MoneyAmount amount={block.inEscrow} currency={block.currency} />} />
                  <StatCard label={tr("Held until the warranty ends")} value={<MoneyAmount amount={block.held} currency={block.currency} />} tone="warning" />
                  <StatCard label={tr("On its way to your bank")} value={<MoneyAmount amount={block.inTransit} currency={block.currency} />} tone="warning" />
                  <StatCard label={tr("Paid out")} value={<MoneyAmount amount={block.paidOut} currency={block.currency} />} />
                  <StatCard label={tr("Platform fees")} value={<MoneyAmount amount={block.fees} currency={block.currency} />} />
                  <StatCard label={tr("Earned in total")} value={<MoneyAmount amount={block.earned} currency={block.currency} />} />
                </div>
              </Section>
            ))}

            <Section
              title={tr("Year by year")}
              description={tr("Earned is after platform fees. Use the CSV for your tax records.")}
            >
              <DataTable
                rows={data.years}
                rowId={(row) => `${row.year}-${row.currency}`}
                caption={tr("Year by year")}
                searchPlaceholder={tr("Search")}
                columns={[
                  {
                    id: "year",
                    header: tr("Year"),
                    value: (row) => `${row.year} ${row.currency}`,
                    cell: (row) => (
                      <span className="font-medium">
                        <bdi>{row.year}</bdi> · {row.currency}
                      </span>
                    ),
                  },
                  { id: "gross", header: tr("Gross"), className: "text-end", value: (row) => row.gross, cell: (row) => <MoneyAmount amount={row.gross} currency={row.currency} /> },
                  { id: "fees", header: tr("Platform fees"), className: "text-end", value: (row) => row.fees, cell: (row) => <MoneyAmount amount={row.fees} currency={row.currency} /> },
                  {
                    id: "earned",
                    header: tr("Earned"),
                    className: "text-end",
                    value: (row) => row.earned,
                    cell: (row) => (
                      <span className="font-medium">
                        <MoneyAmount amount={row.earned} currency={row.currency} />
                      </span>
                    ),
                  },
                  { id: "paidOut", header: tr("Paid out"), className: "text-end", value: (row) => row.paidOut, cell: (row) => <MoneyAmount amount={row.paidOut} currency={row.currency} /> },
                  {
                    id: "csv",
                    header: tr("CSV"),
                    className: "text-end",
                    cell: (row) => (
                      <Button
                        size="sm"
                        variant="outline"
                        disabled={busyYear === row.year}
                        onClick={() => void exportYear(row.year)}
                      >
                        <DownloadIcon />
                        {busyYear === row.year ? tr("Preparing…") : tr("Export")}
                      </Button>
                    ),
                  },
                ]}
              />
              {failed ? (
                <p role="alert" className="mt-2 text-sm text-error">
                  {failed}
                </p>
              ) : null}
            </Section>

            <Panel variant="muted" className="text-sm text-muted-foreground">
              {tr(data.taxNote)}
            </Panel>
          </div>
        )}
      </AsyncState>
      {/* Outside the balances: a new freelancer with no earnings yet still needs to add an account. */}
      {IS_MOCK_TRANSPORT ? null : (
        <div className="mt-8">
          <PayoutDestinationsView />
        </div>
      )}
    </FreelancerShell>
  );
}
