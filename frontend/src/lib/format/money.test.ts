import { describe, expect, it } from "vitest";
import { formatMoneyFromPaise } from "./money";

describe("formatMoneyFromPaise", () => {
  it("formats paise into an INR string", () => {
    expect(formatMoneyFromPaise("125050")).toBe("INR 1,250.50");
  });

  it("applies Indian digit grouping for larger values", () => {
    expect(formatMoneyFromPaise("1234567890")).toBe("INR 1,23,45,678.90");
  });

  it("supports negative values", () => {
    expect(formatMoneyFromPaise("-500")).toBe("-INR 5.00");
  });
});
