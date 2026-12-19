export function sum(values: readonly number[]): number {
  let total = 0;
  for (const value of values) {
    total += value;
  }
  return total;
}

export function mean(values: readonly number[]): number {
  if (values.length === 0) {
    throw new RangeError("Cannot compute mean of an empty array");
  }
  return sum(values) / values.length;
}
