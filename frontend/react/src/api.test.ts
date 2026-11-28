import { describe, expect, it } from "vitest";
import { object, rows, value } from "./api";
import { dateValue } from "./components";

describe("console state projections", () => {
  it("handles unavailable data without inventing rows", () => {
    expect(rows(undefined)).toEqual([]);
    expect(object(null)).toEqual({});
    expect(value(undefined)).toBe("—");
  });
  it("preserves synthetic labels and explicit zero counts", () => {
    expect(value({ mode: "synthetic", count: 0 })).toContain('"count":0');
    expect(value(0)).toBe("0");
    expect(dateValue(0)).toBe("—");
  });
});
