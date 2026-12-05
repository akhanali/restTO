
import { describe, it, expect } from "vitest";
import { calculateDistance, findNearestBenches } from "./geo";
import type { Bench } from "../types/bench";

describe("calculateDistance", () => {
  it("returns zero for identical locations", () => {
    const location = {
      latitude: 43.65,
      longitude: -79.38
    };

    expect(calculateDistance(location, location)).toBe(0);
  });

  it("calculates a known geographical distance", () => {
    const point1 = { latitude: 0, longitude: 0 };
    const point2 = { latitude: 0, longitude: 1 };

    const distance = calculateDistance(point1, point2);

    // One degree of longitude at the equator is ~111.2 km.
    expect(distance).toBeCloseTo(111195, -2);
  });
});

describe("findNearestBenches", () => {
  const location = { latitude: 43.65, longitude: -79.38 };

  const benches: Bench[] = [
    {
      id: "far",
      latitude: 43.70,
      longitude: -79.38,
      address: "Far bench",
      status: "Existing"
    },
    {
      id: "near",
      latitude: 43.651,
      longitude: -79.38,
      address: "Near bench",
      status: "Existing"
    },
    {
      id: "middle",
      latitude: 43.66,
      longitude: -79.38,
      address: "Middle bench",
      status: "Existing"
    }
  ];

  it("sorts benches from nearest to farthest", () => {
    const results = findNearestBenches(location, benches);

    expect(results.map((result) => result.bench.id)).toEqual([
      "near",
      "middle",
      "far"
    ]);
  });

  it("respects the result limit", () => {
    const results = findNearestBenches(location, benches, 2);

    expect(results).toHaveLength(2);
  });

  it("handles an empty dataset", () => {
    expect(findNearestBenches(location, [])).toEqual([]);
  });
});
