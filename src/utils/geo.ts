
import type { Bench } from "../types/bench";

export interface Location {
  latitude: number;
  longitude: number;
}

export interface NearbyBench {
  bench: Bench;
  distanceMeters: number;
}

// Calculate straight-line distance between two locations.
export function calculateDistance(
  location1: Location,
  location2: Location
): number {
  const earthRadius = 6371000; // metres

  // Convert degrees into radians.
  const toRadians = (degrees: number) =>
    degrees * (Math.PI / 180);

  const lat1 = toRadians(location1.latitude);
  const lat2 = toRadians(location2.latitude);

  const latDifference = toRadians(
    location2.latitude - location1.latitude
  );

  const lonDifference = toRadians(
    location2.longitude - location1.longitude
  );

  // Haversine formula.
  const a =
    Math.sin(latDifference / 2) ** 2 +
    Math.cos(lat1) *
      Math.cos(lat2) *
      Math.sin(lonDifference / 2) ** 2;

  const c = 2 * Math.atan2(
    Math.sqrt(a),
    Math.sqrt(1 - a)
  );

  return earthRadius * c;
}

// Find the nearest benches to a selected location.
export function findNearestBenches(
  location: Location,
  benches: Bench[],
  limit = 5
): NearbyBench[] {
  const results: NearbyBench[] = [];

  for (const bench of benches) {
    const distance = calculateDistance(location, bench);

    results.push({
      bench: bench,
      distanceMeters: distance
    });
  }

  // Sort from closest to farthest.
  results.sort(
    (a, b) => a.distanceMeters - b.distanceMeters
  );

  return results.slice(0, limit);
}
