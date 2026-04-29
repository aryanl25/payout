import { ArrowDownRight, ArrowRightLeft, Landmark, Wallet } from "lucide-react";
import type { BalanceSummary } from "../types/payouts";
import { MoneyText } from "./MoneyText";

interface BalanceSummaryCardsProps {
  summary: BalanceSummary;
}

const CARDS = [
  {
    key: "availablePaise",
    label: "Available balance",
    hint: "Funds clear for new payout instructions.",
    icon: Wallet
  },
  {
    key: "processingPaise",
    label: "Held balance",
    hint: "Funds reserved for pending or processing payouts.",
    icon: ArrowRightLeft
  },
  {
    key: "reservedPaise",
    label: "Payout orbit",
    hint: "Same held funds, shown as the settlement watchlist.",
    icon: Landmark
  },
  {
    key: "paidTodayPaise",
    label: "Paid today",
    hint: "Settled value confirmed during the current day.",
    icon: ArrowDownRight
  }
] as const;

export function BalanceSummaryCards({ summary }: BalanceSummaryCardsProps) {
  return (
    <section className="grid gap-4 md:grid-cols-2 xl:grid-cols-4">
      {CARDS.map((card) => {
        const Icon = card.icon;
        const amountPaise = summary[card.key];

        return (
          <article
            key={card.key}
            className="rounded-lg border border-line bg-panel px-5 py-4 shadow-panel"
          >
            <div className="flex items-start justify-between gap-3">
              <div>
                <p className="text-sm font-medium text-inkMuted">{card.label}</p>
                <MoneyText amountPaise={amountPaise} className="mt-3 block text-2xl font-semibold text-ink" />
              </div>
              <span className="rounded-md border border-white/10 bg-white/5 p-2 text-inkMuted">
                <Icon className="h-4 w-4" />
              </span>
            </div>
            <p className="mt-3 text-xs leading-5 text-inkMuted">{card.hint}</p>
            {card.key === "processingPaise" ? (
              <p className="mt-2 text-xs font-medium text-accent">
                {summary.activePayoutCount} active payout{summary.activePayoutCount === 1 ? "" : "s"} under watch
              </p>
            ) : null}
            {card.key === "paidTodayPaise" ? (
              <p className="mt-2 text-xs font-medium text-negative">
                {summary.failedTodayCount} failed instruction{summary.failedTodayCount === 1 ? "" : "s"} today
              </p>
            ) : null}
          </article>
        );
      })}
    </section>
  );
}
