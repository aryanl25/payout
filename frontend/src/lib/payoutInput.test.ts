import { describe, expect, it } from "vitest";
import { parseRupeesInputToPaise } from "./payoutInput";

describe("parseRupeesInputToPaise", () => {
  it("converts rupee decimals using string logic", () => {
    expect(parseRupeesInputToPaise("125000.50")).toBe("12500050");
  });

  it("pads a single decimal place", () => {
    expect(parseRupeesInputToPaise("42.5")).toBe("4250");
  });

  it("rejects more than two decimals", () => {
    expect(() => parseRupeesInputToPaise("42.567")).toThrow("Use digits with up to two decimal places.");
  });

  it("rejects a trailing decimal point", () => {
    expect(() => parseRupeesInputToPaise("42.")).toThrow("Use digits with up to two decimal places.");
  });
});
