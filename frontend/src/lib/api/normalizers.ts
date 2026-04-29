import type {
  BalanceSummary,
  BankAccount,
  DashboardData,
  LedgerEntry,
  Payout,
  PayoutDetail,
  PayoutTimelineEvent
} from "../../types/payouts";
import { normalizeStatus } from "../status";

type UnknownRecord = Record<string, unknown>;

function asRecord(value: unknown): UnknownRecord | null {
  return value && typeof value === "object" && !Array.isArray(value) ? (value as UnknownRecord) : null;
}

function asArray(value: unknown): unknown[] {
  return Array.isArray(value) ? value : [];
}

function firstValue(record: UnknownRecord | null, keys: string[]): unknown {
  if (!record) {
    return undefined;
  }

  for (const key of keys) {
    if (key in record && record[key] != null) {
      return record[key];
    }
  }

  return undefined;
}

function readString(record: UnknownRecord | null, keys: string[], fallback = ""): string {
  const value = firstValue(record, keys);
  if (typeof value === "string") {
    return value;
  }

  if (typeof value === "number" || typeof value === "bigint") {
    return String(value);
  }

  return fallback;
}

function readIntegerString(record: UnknownRecord | null, keys: string[], fallback = "0"): string {
  const value = readString(record, keys, fallback).trim();
  const sign = value.startsWith("-") ? "-" : "";
  const digits = value.replace(/[^\d]/g, "");
  return digits ? `${sign}${digits}` : fallback;
}

function readNumber(record: UnknownRecord | null, keys: string[], fallback = 0): number {
  const value = firstValue(record, keys);
  if (typeof value === "number" && Number.isFinite(value)) {
    return value;
  }

  if (typeof value === "string" && value.trim()) {
    const parsed = Number.parseInt(value, 10);
    return Number.isFinite(parsed) ? parsed : fallback;
  }

  return fallback;
}

function normalizeLedgerEntry(raw: unknown, index: number): LedgerEntry {
  const record = asRecord(raw);
  const amountPaise = readIntegerString(record, ["amountPaise", "amount_paise", "amount"], "0");
  const direction = readString(record, ["direction"], amountPaise.startsWith("-") ? "debit" : "credit") === "credit"
    ? "credit"
    : "debit";

  return {
    id: readString(record, ["id", "entry_id"], `ledger-${index}`),
    createdAt: readString(record, ["createdAt", "created_at", "timestamp"], ""),
    description: readString(record, ["description", "narrative", "label"], "Ledger movement"),
    amountPaise,
    balanceAfterPaise: readString(record, ["balanceAfterPaise", "balance_after_paise"], ""),
    direction,
    status: normalizeStatus(readString(record, ["status"], "paid"))
  };
}

function normalizeBankAccount(raw: unknown, index: number): BankAccount {
  const record = asRecord(raw);
  return {
    id: readString(record, ["id", "public_id"], `bank-account-${index}`),
    label: readString(record, ["label"], "Primary account"),
    accountHolderName: readString(record, ["accountHolderName", "account_holder_name"], ""),
    accountNumberLast4: readString(record, ["accountNumberLast4", "account_number_last4"], ""),
    ifsc: readString(record, ["ifsc"], "")
  };
}

function normalizePayout(raw: unknown, index: number): Payout {
  const record = asRecord(raw);
  const destination = asRecord(firstValue(record, ["destination", "beneficiary"]));

  return {
    id: readString(record, ["id", "payout_id"], `payout-${index}`),
    createdAt: readString(record, ["createdAt", "created_at", "submitted_at"], ""),
    updatedAt: readString(record, ["updatedAt", "updated_at"], ""),
    amountPaise: readIntegerString(record, ["amountPaise", "amount_paise", "amount"], "0"),
    destinationLabel: readString(
      destination ?? record,
      ["destinationLabel", "destination_label", "label", "name", "beneficiary_name"],
      "Unassigned beneficiary"
    ),
    destinationHandle: readString(
      destination ?? record,
      ["destinationHandle", "destination_handle", "handle", "upi", "account_number"],
      "--"
    ),
    reference: readString(record, ["reference", "note", "memo"], ""),
    status: normalizeStatus(readString(record, ["status", "state"], "unknown")),
    statusMessage: readString(record, ["statusMessage", "status_message", "message"], "")
  };
}

function normalizeTimelineEvent(raw: unknown, index: number): PayoutTimelineEvent {
  const record = asRecord(raw);
  return {
    id: readString(record, ["id"], `event-${index}`),
    label: readString(record, ["label", "title", "status"], "Status update"),
    at: readString(record, ["at", "createdAt", "created_at", "timestamp"], ""),
    detail: readString(record, ["detail", "description", "message"], "")
  };
}

export function normalizeDashboardPayload(payload: unknown): DashboardData {
  const root = asRecord(payload);
  const summaryRecord = asRecord(firstValue(root, ["summary", "balances", "balance_summary"])) ?? root;
  const summary: BalanceSummary = {
    availablePaise: readIntegerString(summaryRecord, ["availablePaise", "available_paise"], "0"),
    heldPaise: readIntegerString(summaryRecord, ["heldPaise", "held_paise"], "0"),
    processingPaise: readIntegerString(summaryRecord, ["processingPaise", "processing_paise", "inflight_paise"], "0"),
    reservedPaise: readIntegerString(summaryRecord, ["reservedPaise", "reserved_paise"], "0"),
    paidTodayPaise: readIntegerString(summaryRecord, ["paidTodayPaise", "paid_today_paise"], "0"),
    failedTodayCount: readNumber(summaryRecord, ["failedTodayCount", "failed_today_count"], 0),
    activePayoutCount: readNumber(summaryRecord, ["activePayoutCount", "active_payout_count"], 0)
  };

  const ledgerArray = asArray(firstValue(root, ["recentLedger", "recent_ledger", "ledger"]));
  const bankAccounts = asArray(firstValue(root, ["bankAccounts", "bank_accounts"]));

  return {
    summary,
    recentLedger: ledgerArray.map(normalizeLedgerEntry),
    bankAccounts: bankAccounts.map(normalizeBankAccount)
  };
}

export function normalizePayoutListPayload(payload: unknown): Payout[] {
  const root = asRecord(payload);
  const collection = asArray(firstValue(root, ["items", "payouts", "data"]) ?? payload);
  return collection.map(normalizePayout);
}

export function normalizePayoutDetailPayload(payload: unknown): PayoutDetail {
  const root = asRecord(payload);
  const payoutRecord = asRecord(firstValue(root, ["payout", "data"])) ?? asRecord(payload);
  const payout = normalizePayout(payoutRecord, 0);
  const timelineArray = asArray(firstValue(root, ["timeline", "events"]) ?? firstValue(payoutRecord, ["timeline", "events"]));

  return {
    ...payout,
    bankReference: readString(payoutRecord, ["bankReference", "bank_reference", "utr"], ""),
    failureReason: readString(payoutRecord, ["failureReason", "failure_reason"], ""),
    timeline: timelineArray.map(normalizeTimelineEvent)
  };
}
