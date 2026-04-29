import type { PayoutStatus } from "../types/payouts";

const STYLES: Record<PayoutStatus, string> = {
  pending: "border-caution/30 bg-caution/10 text-caution",
  processing: "border-accent/30 bg-accent/10 text-accent",
  paid: "border-positive/30 bg-positive/10 text-positive",
  failed: "border-negative/30 bg-negative/10 text-negative",
  cancelled: "border-slate-500/30 bg-slate-500/10 text-slate-300",
  reversed: "border-amber-300/30 bg-amber-300/10 text-amber-200",
  unknown: "border-line bg-white/5 text-inkMuted"
};

interface StatusBadgeProps {
  status: PayoutStatus;
}

export function StatusBadge({ status }: StatusBadgeProps) {
  const label = status.charAt(0).toUpperCase() + status.slice(1);

  return (
    <span
      className={`inline-flex min-w-[6.5rem] justify-center rounded-full border px-2.5 py-1 text-[11px] font-semibold uppercase tracking-[0.08em] ${STYLES[status]}`}
    >
      {label}
    </span>
  );
}
