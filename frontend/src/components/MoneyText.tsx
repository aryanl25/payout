import { formatMoneyFromPaise } from "../lib/format/money";

interface MoneyTextProps {
  amountPaise: string | number | bigint | null | undefined;
  className?: string;
}

export function MoneyText({ amountPaise, className }: MoneyTextProps) {
  return <span className={className}>{formatMoneyFromPaise(amountPaise)}</span>;
}
