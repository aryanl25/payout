export type PayoutStatus =
  | "pending"
  | "processing"
  | "paid"
  | "failed"
  | "cancelled"
  | "reversed"
  | "unknown";

export interface BalanceSummary {
  availablePaise: string;
  heldPaise: string;
  processingPaise: string;
  reservedPaise: string;
  paidTodayPaise: string;
  failedTodayCount: number;
  activePayoutCount: number;
}

export interface LedgerEntry {
  id: string;
  createdAt: string;
  description: string;
  amountPaise: string;
  balanceAfterPaise?: string | null;
  direction: "credit" | "debit";
  status: PayoutStatus;
}

export interface DashboardData {
  summary: BalanceSummary;
  recentLedger: LedgerEntry[];
  bankAccounts: BankAccount[];
}

export interface BankAccount {
  id: string;
  label: string;
  accountHolderName: string;
  accountNumberLast4: string;
  ifsc: string;
}

export interface Payout {
  id: string;
  createdAt: string;
  updatedAt?: string | null;
  amountPaise: string;
  destinationLabel: string;
  destinationHandle: string;
  reference?: string | null;
  status: PayoutStatus;
  statusMessage?: string | null;
}

export interface PayoutTimelineEvent {
  id: string;
  label: string;
  at: string;
  detail?: string | null;
}

export interface PayoutDetail extends Payout {
  bankReference?: string | null;
  failureReason?: string | null;
  timeline: PayoutTimelineEvent[];
}

export interface CreatePayoutInput {
  amountPaise: string;
  bankAccountId: string;
  reference?: string | null;
}
