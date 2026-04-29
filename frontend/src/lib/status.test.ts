import { describe, expect, it } from "vitest";
import { shouldPollPayoutDetail, shouldPollPayoutList } from "./status";

describe("payout polling helpers", () => {
  it("polls a list when at least one payout is pending", () => {
    expect(
      shouldPollPayoutList([
        {
          id: "1",
          createdAt: "",
          amountPaise: "100",
          destinationLabel: "Ops",
          destinationHandle: "ops@upi",
          status: "pending"
        }
      ])
    ).toBe(true);
  });

  it("stops polling detail once payout is paid", () => {
    expect(
      shouldPollPayoutDetail({
        id: "1",
        createdAt: "",
        amountPaise: "100",
        destinationLabel: "Ops",
        destinationHandle: "ops@upi",
        status: "paid",
        timeline: []
      })
    ).toBe(false);
  });
});
