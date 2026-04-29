import type { Payout, PayoutDetail, PayoutStatus } from "../types/payouts";

const LIVE_STATUSES = new Set<PayoutStatus>(["pending", "processing"]);

export function normalizeStatus(status: string | null | undefined): PayoutStatus {
  switch ((status ?? "").toLowerCase()) {
    case "pending":
      return "pending";
    case "processing":
      return "processing";
    case "paid":
    case "completed":
    case "settled":
      return "paid";
    case "failed":
    case "rejected":
      return "failed";
    case "cancelled":
      return "cancelled";
    case "reversed":
      return "reversed";
    default:
      return "unknown";
  }
}

export function isLivePayoutStatus(status: PayoutStatus): boolean {
  return LIVE_STATUSES.has(status);
}

export function shouldPollPayoutList(payouts: Payout[] | undefined): boolean {
  return Boolean(payouts?.some((payout) => isLivePayoutStatus(payout.status)));
}

export function shouldPollPayoutDetail(payout: PayoutDetail | undefined): boolean {
  return Boolean(payout && isLivePayoutStatus(payout.status));
}
