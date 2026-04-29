const MONEY_INPUT_PATTERN = /^\d+(\.\d{1,2})?$/;

export function parseRupeesInputToPaise(input: string): string {
  const sanitized = input.replace(/[, ]/g, "").replace(/^INR/i, "").trim();

  if (!sanitized) {
    throw new Error("Enter an amount before submitting.");
  }

  if (!MONEY_INPUT_PATTERN.test(sanitized)) {
    throw new Error("Use digits with up to two decimal places.");
  }

  const [wholePart = "0", fractionPart = ""] = sanitized.split(".");
  const normalizedWhole = wholePart.replace(/^0+(?=\d)/, "") || "0";
  const normalizedFraction = fractionPart.padEnd(2, "0");
  const paise = `${normalizedWhole}${normalizedFraction}`;

  return paise.replace(/^0+(?=\d)/, "") || "0";
}
