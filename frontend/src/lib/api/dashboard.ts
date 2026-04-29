import { useQuery } from "@tanstack/react-query";
import type { DashboardData } from "../../types/payouts";
import { apiFetch } from "./client";
import { normalizeDashboardPayload } from "./normalizers";

async function fetchDashboard(): Promise<DashboardData> {
  const payload = await apiFetch<unknown>("/api/v1/dashboard/");
  return normalizeDashboardPayload(payload);
}

export function useDashboardQuery() {
  return useQuery({
    queryKey: ["dashboard"],
    queryFn: fetchDashboard,
    refetchInterval: (query) => {
      const data = query.state.data;
      return data && data.summary.activePayoutCount > 0 ? 5_000 : false;
    }
  });
}
