import type { Bench } from "../types/bench";

interface BenchFeature {
  geometry: {
    type: string;
    coordinates: number[];
  } | null;

  properties: {
    id: string;
    address: string;
    status: string;
  };
}

interface BenchGeoJSON {
  type: string;
  features: BenchFeature[];
}

export async function getBenches(): Promise<Bench[]> {
  const response = await fetch("/data/benches.active.geojson");

  if (!response.ok) {
    throw new Error("Failed to load bench data");
  }

  const data: BenchGeoJSON = await response.json();

  if (
    data.type !== "FeatureCollection" ||
    !Array.isArray(data.features)
  ) {
    throw new Error("Invalid processed bench dataset");
  }

  const benches: Bench[] = [];
  const seenIds = new Set<string>();

  for (const feature of data.features) {
    const geometry = feature.geometry;
    const properties = feature.properties;

    if (
      !geometry ||
      geometry.type !== "Point" ||
      !Array.isArray(geometry.coordinates) ||
      geometry.coordinates.length !== 2
    ) {
      throw new Error("Unexpected geometry in processed dataset");
    }

    const [longitude, latitude] = geometry.coordinates;

    if (
      !Number.isFinite(longitude) ||
      !Number.isFinite(latitude)
    ) {
      throw new Error("Invalid coordinates in processed dataset");
    }

    if (!properties || typeof properties.id !== "string") {
      throw new Error("Missing bench ID");
    }

    if (seenIds.has(properties.id)) {
      throw new Error(`Duplicate bench ID: ${properties.id}`);
    }

    if (properties.status !== "Existing") {
      throw new Error(`Unexpected status for ${properties.id}`);
    }

    seenIds.add(properties.id);

    benches.push({
      id: properties.id,
      latitude,
      longitude,
      address: properties.address || "Address unavailable",
      status: properties.status
    });
  }

  return benches;
}
