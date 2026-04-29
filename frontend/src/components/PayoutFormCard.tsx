import { type FormEvent, useState } from "react";
import { LoaderCircle, SendHorizontal } from "lucide-react";
import type { CreatePayoutInput } from "../types/payouts";
import type { BankAccount } from "../types/payouts";
import { formatMoneyFromPaise } from "../lib/format/money";
import { parseRupeesInputToPaise } from "../lib/payoutInput";

interface PayoutFormCardProps {
  availablePaise: string;
  bankAccounts: BankAccount[];
  isSubmitting: boolean;
  onSubmit: (payload: CreatePayoutInput) => Promise<void>;
}

export function PayoutFormCard({ availablePaise, bankAccounts, isSubmitting, onSubmit }: PayoutFormCardProps) {
  const [amountInput, setAmountInput] = useState("");
  const [bankAccountId, setBankAccountId] = useState("");
  const [reference, setReference] = useState("");
  const [errorMessage, setErrorMessage] = useState<string | null>(null);

  const handleSubmit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    setErrorMessage(null);

    try {
      const amountPaise = parseRupeesInputToPaise(amountInput);

      if (!bankAccountId) {
        throw new Error("Choose a bank account before submitting.");
      }

      if (BigInt(amountPaise) > BigInt(availablePaise || "0")) {
        throw new Error("Amount exceeds available balance.");
      }

      await onSubmit({
        amountPaise,
        bankAccountId,
        reference: reference.trim() || null
      });

      setAmountInput("");
      setReference("");
    } catch (error) {
      setErrorMessage(error instanceof Error ? error.message : "Unable to create payout.");
    }
  };

  const previewPaise = amountInput ? (() => {
    try {
      return parseRupeesInputToPaise(amountInput);
    } catch {
      return null;
    }
  })() : null;

  return (
    <section className="rounded-lg border border-line bg-panel px-5 py-5 shadow-panel">
      <div className="flex items-start justify-between gap-4">
        <div>
          <h2 className="text-lg font-semibold text-ink">New payout</h2>
          <p className="mt-1 text-sm leading-6 text-inkMuted">
            Queue a beneficiary instruction with an idempotent write path and fresh status tracking.
          </p>
        </div>
        <span className="rounded-md border border-white/10 bg-white/5 p-2 text-accent">
          <SendHorizontal className="h-4 w-4" />
        </span>
      </div>

      <form className="mt-5 space-y-4" onSubmit={handleSubmit}>
        <label className="block">
          <span className="mb-2 block text-sm font-medium text-ink">Amount</span>
          <input
            value={amountInput}
            onChange={(event) => setAmountInput(event.target.value)}
            placeholder="125000.50"
            inputMode="decimal"
            className="w-full rounded-lg border border-line bg-canvas px-3 py-2.5 text-sm text-ink outline-none transition focus:border-accent"
          />
          <span className="mt-2 block text-xs text-inkMuted">
            Enter rupees with up to two decimals. Stored and submitted as paise.
          </span>
        </label>

        <label className="block">
          <span className="mb-2 block text-sm font-medium text-ink">Bank account</span>
          <select
            value={bankAccountId}
            onChange={(event) => setBankAccountId(event.target.value)}
            className="w-full rounded-lg border border-line bg-canvas px-3 py-2.5 text-sm text-ink outline-none transition focus:border-accent"
          >
            <option value="">Choose destination</option>
            {bankAccounts.map((account) => (
              <option key={account.id} value={account.id}>
                {account.label} - ****{account.accountNumberLast4} / {account.ifsc}
              </option>
            ))}
          </select>
        </label>

        <label className="block">
          <span className="mb-2 block text-sm font-medium text-ink">Reference</span>
          <textarea
            value={reference}
            onChange={(event) => setReference(event.target.value)}
            rows={3}
            placeholder="Batch 27 settlement"
            className="w-full resize-none rounded-lg border border-line bg-canvas px-3 py-2.5 text-sm text-ink outline-none transition focus:border-accent"
          />
        </label>

        <div className="rounded-lg border border-white/10 bg-canvas px-3 py-3">
          <p className="text-xs uppercase tracking-[0.08em] text-inkMuted">Submission preview</p>
          <p className="mt-2 text-lg font-semibold text-ink">
            {previewPaise ? formatMoneyFromPaise(previewPaise) : "INR 0.00"}
          </p>
          <p className="mt-1 text-xs text-inkMuted">
            A unique Idempotency-Key header is attached to each instruction request.
          </p>
          <p className="mt-1 text-xs text-inkMuted">
            Available: {formatMoneyFromPaise(availablePaise)}
          </p>
        </div>

        {errorMessage ? (
          <div className="rounded-lg border border-negative/30 bg-negative/10 px-3 py-2 text-sm text-negative">
            {errorMessage}
          </div>
        ) : null}

        <button
          type="submit"
          disabled={isSubmitting}
          className="inline-flex w-full items-center justify-center gap-2 rounded-lg bg-accent px-4 py-3 text-sm font-semibold text-slate-950 transition hover:bg-blue-300 disabled:cursor-not-allowed disabled:opacity-70"
        >
          {isSubmitting ? <LoaderCircle className="h-4 w-4 animate-spin" /> : <SendHorizontal className="h-4 w-4" />}
          {isSubmitting ? "Submitting payout" : "Submit payout"}
        </button>
      </form>
    </section>
  );
}
