import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import type { CreatePayoutInput, Payout, PayoutDetail } from "../../types/payouts";
import { shouldPollPayoutDetail, shouldPollPayoutList } from "../status";
import { apiFetch } from "./client";
import { normalizePayoutDetailPayload, normalizePayoutListPayload } from "./normalizers";

async function fetchPayouts(): Promise<Payout[]> {
  const payload = await apiFetch<unknown>("/api/v1/payouts/");
  return normalizePayoutListPayload(payload);
}

async function fetchPayoutDetail(payoutId: string): Promise<PayoutDetail> {
  const payload = await apiFetch<unknown>(`/api/v1/payouts/${payoutId}/`);
  return normalizePayoutDetailPayload(payload);
}

async function createPayout(input: CreatePayoutInput): Promise<PayoutDetail> {
  const payload = await apiFetch<unknown>("/api/v1/payouts/", {
    method: "POST",
    headers: {
      "Idempotency-Key": crypto.randomUUID()
    },
    body: JSON.stringify({
      amount_paise: input.amountPaise,
      bank_account_id: input.bankAccountId,
      client_reference: input.reference ?? ""
    })
  });

  return normalizePayoutDetailPayload(payload);
}

export function usePayoutsQuery() {
  return useQuery({
    queryKey: ["payouts"],
    queryFn: fetchPayouts,
    refetchInterval: (query) => (shouldPollPayoutList(query.state.data) ? 5_000 : false)
  });
}

export function usePayoutDetailQuery(payoutId: string | null) {
  return useQuery({
    queryKey: ["payouts", payoutId],
    queryFn: () => fetchPayoutDetail(payoutId!),
    enabled: Boolean(payoutId),
    refetchInterval: (query) => (shouldPollPayoutDetail(query.state.data) ? 3_000 : false)
  });
}

export function useCreatePayoutMutation() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: createPayout,
    onSuccess: (createdPayout) => {
      queryClient.setQueryData(["payouts", createdPayout.id], createdPayout);
      void queryClient.invalidateQueries({ queryKey: ["dashboard"] });
      void queryClient.invalidateQueries({ queryKey: ["payouts"] });
    }
  });
}
