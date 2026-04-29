import { ArrowDownRight, ArrowUpRight } from "lucide-react";
import type { LedgerEntry } from "../types/payouts";
import { formatDateTime } from "../lib/date";
import { MoneyText } from "./MoneyText";
import { StatusBadge } from "./StatusBadge";

interface RecentLedgerListProps {
  entries: LedgerEntry[];
}

export function RecentLedgerList({ entries }: RecentLedgerListProps) {
  return (
    <section className="rounded-lg border border-line bg-panel shadow-panel">
      <div className="border-b border-line px-5 py-4">
        <h2 className="text-lg font-semibold text-ink">Recent ledger</h2>
        <p className="mt-1 text-sm text-inkMuted">Latest balance movements and settlement signals.</p>
      </div>

      <div className="divide-y divide-line">
        {entries.length === 0 ? (
          <div className="px-5 py-8 text-sm text-inkMuted">No ledger movements are available yet.</div>
        ) : (
          entries.map((entry) => {
            const Icon = entry.direction === "credit" ? ArrowDownRight : ArrowUpRight;

            return (
              <article
                key={entry.id}
                className="grid gap-3 px-5 py-4 md:grid-cols-[minmax(0,1fr)_auto_auto] md:items-center"
              >
                <div className="flex items-start gap-3">
                  <span
                    className={`mt-0.5 rounded-md border p-2 ${
                      entry.direction === "credit"
                        ? "border-positive/30 bg-positive/10 text-positive"
                        : "border-caution/30 bg-caution/10 text-caution"
                    }`}
                  >
                    <Icon className="h-4 w-4" />
                  </span>
                  <div>
                    <p className="text-sm font-medium text-ink">{entry.description}</p>
                    <p className="mt-1 text-xs text-inkMuted">{formatDateTime(entry.createdAt)}</p>
                    {entry.balanceAfterPaise ? (
                      <p className="mt-2 text-xs text-inkMuted">
                        Balance after entry: <MoneyText amountPaise={entry.balanceAfterPaise} />
                      </p>
                    ) : null}
                  </div>
                </div>

                <MoneyText
                  amountPaise={entry.amountPaise}
                  className={`text-sm font-semibold ${
                    entry.direction === "credit" ? "text-positive" : "text-caution"
                  }`}
                />

                <div className="md:justify-self-end">
                  <StatusBadge status={entry.status} />
                </div>
              </article>
            );
          })
        )}
      </div>
    </section>
  );
}
