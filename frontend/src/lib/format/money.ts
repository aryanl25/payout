const DIGITS_ONLY = /[^\d-]/g;

function normalizePaiseString(value: string | number | bigint | null | undefined): string {
  if (typeof value === "bigint") {
    return value.toString();
  }

  if (typeof value === "number") {
    if (!Number.isFinite(value)) {
      return "0";
    }

    return String(Math.trunc(value));
  }

  if (value == null) {
    return "0";
  }

  const trimmed = String(value).trim();
  if (!trimmed) {
    return "0";
  }

  const sign = trimmed.startsWith("-") ? "-" : "";
  const digits = trimmed.replace(DIGITS_ONLY, "");
  const normalizedDigits = digits.replace(/^-/, "") || "0";
  return `${sign}${normalizedDigits}`;
}

function formatIndianWholeNumber(whole: string): string {
  if (whole.length <= 3) {
    return whole;
  }

  const tail = whole.slice(-3);
  let head = whole.slice(0, -3);
  const groups: string[] = [];

  while (head.length > 2) {
    groups.unshift(head.slice(-2));
    head = head.slice(0, -2);
  }

  if (head) {
    groups.unshift(head);
  }

  return `${groups.join(",")},${tail}`;
}

export function formatMoneyFromPaise(value: string | number | bigint | null | undefined): string {
  const normalized = normalizePaiseString(value);
  const negative = normalized.startsWith("-");
  const absolute = negative ? normalized.slice(1) : normalized;
  const padded = absolute.padStart(3, "0");
  const whole = padded.slice(0, -2).replace(/^0+(?=\d)/, "") || "0";
  const fraction = padded.slice(-2);
  const formatted = `INR ${formatIndianWholeNumber(whole)}.${fraction}`;
  return negative ? `-${formatted}` : formatted;
}
