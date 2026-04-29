import { AlertCircle, CheckCircle2, Landmark, RefreshCw } from "lucide-react";
import type { PayoutDetail } from "../types/payouts";
import { formatDateTime } from "../lib/date";
import { isLivePayoutStatus } from "../lib/status";
import { MoneyText } from "./MoneyText";
import { StatusBadge } from "./StatusBadge";

interface PayoutDetailPanelProps {
  payout?: PayoutDetail;
  isLoading: boolean;
}

function StateIcon({ live, failed }: { live: boolean; failed: boolean }) {
  if (failed) {
    return <AlertCircle className="h-4 w-4" />;
  }

  if (live) {
    return <RefreshCw className="h-4 w-4 animate-spin" />;
  }

  return <CheckCircle2 className="h-4 w-4" />;
}

export function PayoutDetailPanel({ payout, isLoading }: PayoutDetailPanelProps) {
  return (
    <section className="rounded-lg border border-line bg-panel px-5 py-5 shadow-panel">
      <div className="flex items-start justify-between gap-4">
        <div>
          <h2 className="text-lg font-semibold text-ink">Selected payout</h2>
          <p className="mt-1 text-sm text-inkMuted">Endpoint detail view for the highlighted instruction.</p>
        </div>
        <span className="rounded-md border border-white/10 bg-white/5 p-2 text-inkMuted">
          <Landmark className="h-4 w-4" />
        </span>
      </div>

      {!payout && !isLoading ? (
        <div className="mt-5 rounded-lg border border-dashed border-line px-4 py-6 text-sm text-inkMuted">
          Choose a payout from the history table to review its latest status and timeline.
        </div>
      ) : null}

      {isLoading ? (
        <div className="mt-5 rounded-lg border border-line bg-canvas px-4 py-6 text-sm text-inkMuted">
          Refreshing payout details...
        </div>
      ) : null}

      {payout ? (
        <div className="mt-5 space-y-4">
          <div className="rounded-lg border border-line bg-canvas px-4 py-4">
            <div className="flex items-start justify-between gap-3">
              <div>
                <p className="text-sm text-inkMuted">{payout.destinationLabel}</p>
                <MoneyText amountPaise={payout.amountPaise} className="mt-2 block text-2xl font-semibold text-ink" />
                <p className="mt-2 text-sm text-inkMuted">{payout.destinationHandle}</p>
              </div>
              <StatusBadge status={payout.status} />
            </div>
            <div className="mt-4 grid gap-3 text-sm text-inkMuted md:grid-cols-2">
              <div>
                <p className="text-xs uppercase tracking-[0.08em]">Submitted</p>
                <p className="mt-1 text-ink">{formatDateTime(payout.createdAt)}</p>
              </div>
              <div>
                <p className="text-xs uppercase tracking-[0.08em]">Last update</p>
                <p className="mt-1 text-ink">{formatDateTime(payout.updatedAt || payout.createdAt)}</p>
              </div>
              <div>
                <p className="text-xs uppercase tracking-[0.08em]">Reference</p>
                <p className="mt-1 text-ink">{payout.reference || "--"}</p>
              </div>
              <div>
                <p className="text-xs uppercase tracking-[0.08em]">Bank reference</p>
                <p className="mt-1 text-ink">{payout.bankReference || "--"}</p>
              </div>
            </div>
          </div>

          {payout.statusMessage || payout.failureReason ? (
            <div className="rounded-lg border border-white/10 bg-white/[0.03] px-4 py-3 text-sm text-inkMuted">
              {payout.failureReason || payout.statusMessage}
            </div>
          ) : null}

          <div className="rounded-lg border border-line bg-canvas">
            <div className="border-b border-line px-4 py-3">
              <p className="text-sm font-medium text-ink">Status timeline</p>
            </div>
            <div className="divide-y divide-line">
              {payout.timeline.length === 0 ? (
                <div className="px-4 py-4 text-sm text-inkMuted">No timeline events were returned.</div>
              ) : (
                payout.timeline.map((event) => {
                  const failed = payout.status === "failed";
                  const live = isLivePayoutStatus(payout.status);

                  return (
                    <div key={event.id} className="flex gap-3 px-4 py-3">
                      <span
                        className={`mt-0.5 rounded-md border p-2 ${
                          failed
                            ? "border-negative/30 bg-negative/10 text-negative"
                            : live
                              ? "border-accent/30 bg-accent/10 text-accent"
                              : "border-positive/30 bg-positive/10 text-positive"
                        }`}
                      >
                        <StateIcon failed={failed} live={live} />
                      </span>
                      <div>
                        <p className="text-sm font-medium text-ink">{event.label}</p>
                        <p className="mt-1 text-xs text-inkMuted">{formatDateTime(event.at)}</p>
                        {event.detail ? <p className="mt-2 text-sm text-inkMuted">{event.detail}</p> : null}
                      </div>
                    </div>
                  );
                })
              )}
            </div>
          </div>
        </div>
      ) : null}
    </section>
  );
}
