import type { Payout } from "../types/payouts";
import { formatDateTime } from "../lib/date";
import { MoneyText } from "./MoneyText";
import { StatusBadge } from "./StatusBadge";

interface PayoutHistoryTableProps {
  payouts: Payout[];
  selectedPayoutId: string | null;
  onSelect: (payoutId: string) => void;
}

export function PayoutHistoryTable({
  payouts,
  selectedPayoutId,
  onSelect
}: PayoutHistoryTableProps) {
  return (
    <section className="rounded-lg border border-line bg-panel shadow-panel">
      <div className="flex items-center justify-between gap-4 border-b border-line px-5 py-4">
        <div>
          <h2 className="text-lg font-semibold text-ink">Payout history</h2>
          <p className="mt-1 text-sm text-inkMuted">Select a row to inspect live status details.</p>
        </div>
        <p className="text-xs uppercase tracking-[0.08em] text-inkMuted">{payouts.length} records</p>
      </div>

      <div className="overflow-x-auto">
        <table className="min-w-full border-collapse text-left">
          <thead className="bg-white/[0.03] text-xs uppercase tracking-[0.08em] text-inkMuted">
            <tr>
              <th className="px-5 py-3 font-medium">Submitted</th>
              <th className="px-5 py-3 font-medium">Counterparty</th>
              <th className="px-5 py-3 font-medium">Rail</th>
              <th className="px-5 py-3 font-medium">Amount</th>
              <th className="px-5 py-3 font-medium">Status</th>
              <th className="px-5 py-3 font-medium">Reference</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-line text-sm">
            {payouts.length === 0 ? (
              <tr>
                <td colSpan={6} className="px-5 py-8 text-center text-inkMuted">
                  No payouts have been submitted yet.
                </td>
              </tr>
            ) : (
              payouts.map((payout) => {
                const isSelected = payout.id === selectedPayoutId;

                return (
                  <tr
                    key={payout.id}
                    onClick={() => onSelect(payout.id)}
                    className={`cursor-pointer transition ${
                      isSelected ? "bg-accent/10" : "hover:bg-white/[0.03]"
                    }`}
                  >
                    <td className="px-5 py-4 text-inkMuted">{formatDateTime(payout.createdAt)}</td>
                    <td className="px-5 py-4">
                      <div className="font-medium text-ink">{payout.destinationLabel}</div>
                    </td>
                    <td className="px-5 py-4 text-inkMuted">{payout.destinationHandle}</td>
                    <td className="px-5 py-4 font-medium text-ink">
                      <MoneyText amountPaise={payout.amountPaise} />
                    </td>
                    <td className="px-5 py-4">
                      <StatusBadge status={payout.status} />
                    </td>
                    <td className="px-5 py-4 text-inkMuted">{payout.reference || "--"}</td>
                  </tr>
                );
              })
            )}
          </tbody>
        </table>
      </div>
    </section>
  );
}
