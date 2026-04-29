import { useEffect, useMemo, useState } from "react";
import { AlertTriangle, LoaderCircle, RefreshCw, ShieldCheck } from "lucide-react";
import { BalanceSummaryCards } from "../components/BalanceSummaryCards";
import { PayoutDetailPanel } from "../components/PayoutDetailPanel";
import { PayoutFormCard } from "../components/PayoutFormCard";
import { PayoutHistoryTable } from "../components/PayoutHistoryTable";
import { RecentLedgerList } from "../components/RecentLedgerList";
import { useCreatePayoutMutation, usePayoutDetailQuery, usePayoutsQuery } from "../lib/api/payouts";
import { useDashboardQuery } from "../lib/api/dashboard";
import type { CreatePayoutInput } from "../types/payouts";

export function DashboardPage() {
  const dashboardQuery = useDashboardQuery();
  const payoutsQuery = usePayoutsQuery();
  const createPayoutMutation = useCreatePayoutMutation();
  const [selectedPayoutId, setSelectedPayoutId] = useState<string | null>(null);

  const payoutDetailQuery = usePayoutDetailQuery(selectedPayoutId);

  useEffect(() => {
    if (!selectedPayoutId && payoutsQuery.data && payoutsQuery.data.length > 0) {
      setSelectedPayoutId(payoutsQuery.data[0].id);
    }
  }, [payoutsQuery.data, selectedPayoutId]);

  const onCreatePayout = async (payload: CreatePayoutInput) => {
    const createdPayout = await createPayoutMutation.mutateAsync(payload);
    setSelectedPayoutId(createdPayout.id);
  };

  const statusLine = useMemo(() => {
    if (dashboardQuery.isLoading || payoutsQuery.isLoading) {
      return "Loading balances and payout book...";
    }

    if (dashboardQuery.isError || payoutsQuery.isError) {
      return "One or more data feeds failed to refresh.";
    }

    if (dashboardQuery.data?.summary.activePayoutCount) {
      return `Polling live instructions every 5 seconds while ${dashboardQuery.data.summary.activePayoutCount} payout(s) remain active.`;
    }

    return "Balances are stable. Polling will resume automatically when a payout re-enters motion.";
  }, [
    dashboardQuery.data?.summary.activePayoutCount,
    dashboardQuery.isError,
    dashboardQuery.isLoading,
    payoutsQuery.isError,
    payoutsQuery.isLoading
  ]);

  const topError = dashboardQuery.error ?? payoutsQuery.error ?? createPayoutMutation.error ?? payoutDetailQuery.error;

  return (
    <div className="min-h-screen bg-canvas text-ink">
      <header className="border-b border-line bg-panel">
        <div className="mx-auto flex max-w-[1560px] flex-col gap-4 px-6 py-5 lg:flex-row lg:items-end lg:justify-between">
          <div>
            <p className="text-xs uppercase tracking-[0.14em] text-accent">Playto Payout Engine</p>
            <h1 className="mt-2 text-3xl font-semibold tracking-tight text-ink">Payout control dashboard</h1>
            <p className="mt-2 max-w-3xl text-sm leading-6 text-inkMuted">
              Monitor cash availability, submit beneficiary instructions, and keep pending settlement states under active watch.
            </p>
          </div>
          <div className="flex items-center gap-3 rounded-lg border border-line bg-canvas px-4 py-3 text-sm text-inkMuted">
            {dashboardQuery.isFetching || payoutsQuery.isFetching || payoutDetailQuery.isFetching ? (
              <RefreshCw className="h-4 w-4 animate-spin text-accent" />
            ) : (
              <ShieldCheck className="h-4 w-4 text-positive" />
            )}
            <span>{statusLine}</span>
          </div>
        </div>
      </header>

      <main className="mx-auto max-w-[1560px] px-6 py-6">
        {topError ? (
          <div className="mb-6 flex items-start gap-3 rounded-lg border border-negative/30 bg-negative/10 px-4 py-3 text-sm text-negative">
            <AlertTriangle className="mt-0.5 h-4 w-4" />
            <span>{topError instanceof Error ? topError.message : "Dashboard request failed."}</span>
          </div>
        ) : null}

        {dashboardQuery.isLoading ? (
          <div className="flex min-h-[18rem] items-center justify-center rounded-lg border border-line bg-panel text-sm text-inkMuted shadow-panel">
            <LoaderCircle className="mr-2 h-4 w-4 animate-spin" />
            Loading dashboard surface...
          </div>
        ) : (
          <div className="space-y-6">
            <BalanceSummaryCards
              summary={
                dashboardQuery.data?.summary ?? {
                  availablePaise: "0",
                  heldPaise: "0",
                  processingPaise: "0",
                  reservedPaise: "0",
                  paidTodayPaise: "0",
                  failedTodayCount: 0,
                  activePayoutCount: 0
                }
              }
            />

            <div className="grid gap-6 xl:grid-cols-[minmax(0,1.45fr)_minmax(360px,0.85fr)]">
              <div className="space-y-6">
                <RecentLedgerList entries={dashboardQuery.data?.recentLedger ?? []} />
                <PayoutHistoryTable
                  payouts={payoutsQuery.data ?? []}
                  selectedPayoutId={selectedPayoutId}
                  onSelect={setSelectedPayoutId}
                />
              </div>

              <div className="space-y-6">
                <PayoutFormCard
                  availablePaise={dashboardQuery.data?.summary.availablePaise ?? "0"}
                  bankAccounts={dashboardQuery.data?.bankAccounts ?? []}
                  isSubmitting={createPayoutMutation.isPending}
                  onSubmit={onCreatePayout}
                />
                <PayoutDetailPanel
                  payout={payoutDetailQuery.data}
                  isLoading={payoutDetailQuery.isLoading || payoutDetailQuery.isFetching}
                />
              </div>
            </div>
          </div>
        )}
      </main>
    </div>
  );
}
