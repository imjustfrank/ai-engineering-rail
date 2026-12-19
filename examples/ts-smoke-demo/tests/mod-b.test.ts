import { describe, expect, it } from "vitest";
import { mean, sum } from "../src/mod-b/math.js";

describe("mod-b math", () => {
  describe("sum", () => {
    it("returns 0 for an empty array", () => {
      expect(sum([])).toBe(0);
    });

    it("sums positive, negative, and decimal numbers", () => {
      expect(sum([1, 2, 3, 4])).toBe(10);
      expect(sum([-2, 5, -3])).toBe(0);
      expect(sum([0.5, 1.5, 2])).toBe(4);
    });
  });

  describe("mean", () => {
    it("throws RangeError for an empty array", () => {
      expect(() => mean([])).toThrow(RangeError);
    });

    it("computes the arithmetic mean", () => {
      expect(mean([42])).toBe(42);
      expect(mean([1, 2, 3, 4])).toBe(2.5);
      expect(mean([-4, 4])).toBe(0);
    });
  });
});
