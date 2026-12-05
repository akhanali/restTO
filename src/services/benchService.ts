
import type { Bench } from "../types/bench";

interface BenchFeature {

    geometry:
    | {
        type: "Point";
        coordinates: number[];
    }
    | {
        type: "MultiPoint";
        coordinates: number[][];
    }
    | null;


    properties: {
        OBJECTID?: number;
        ID?: string;
        ADDRESSNUMBERTEXT?: string | null;
        ADDRESSSTREET?: string | null;
        STATUS?: string | null;
    };
}

interface BenchGeoJSON {
    features: BenchFeature[];
}

export async function getBenches(): Promise<Bench[]> {
    const response = await fetch("/data/benches.geojson");

    if (!response.ok) {
        throw new Error("Failed to load bench data");
    }

    const data: BenchGeoJSON = await response.json();

    console.log("Number of features:", data.features?.length);
    console.log("First feature:", data.features?.[0]);
    console.log("First geometry:", data.features?.[0]?.geometry);


    if (!Array.isArray(data.features)) {
        throw new Error("Invalid GeoJSON: missing features");
    }

    const benches: Bench[] = [];

    for (let i = 0; i < data.features.length; i++) {
        const feature = data.features[i];


        if (!feature.geometry) {
            continue;
        }

        let coordinates: number[];

        if (feature.geometry.type === "Point") {
            coordinates = feature.geometry.coordinates;
        } else if (feature.geometry.type === "MultiPoint") {
            if (feature.geometry.coordinates.length === 0) {
                continue;
            }

            coordinates = feature.geometry.coordinates[0];
        } else {
            continue;
        }

        const [longitude, latitude] = coordinates;


        if (!Number.isFinite(latitude) || !Number.isFinite(longitude)) {
            continue;
        }

        const properties = feature.properties;

        const address = [
            properties.ADDRESSNUMBERTEXT,
            properties.ADDRESSSTREET
        ].filter(Boolean).join(" ");

        benches.push({
            id: String(properties.ID ?? properties.OBJECTID ?? i),
            latitude: latitude,
            longitude: longitude,
            address: address || "Address unavailable",
            status: properties.STATUS ?? null
        });
    }


    const geometryTypes: Record<string, number> = {};
    const statuses = new Set<string>();
    let multiPointWithMultipleLocations = 0;

    for (const feature of data.features) {
        const type = feature.geometry?.type ?? "Missing";

        geometryTypes[type] = (geometryTypes[type] ?? 0) + 1;

        statuses.add(feature.properties.STATUS ?? "Unknown");

        if (
            feature.geometry?.type === "MultiPoint" &&
            feature.geometry.coordinates.length > 1
        ) {
            multiPointWithMultipleLocations++;
        }
    }

    console.log("Total dataset records:", data.features.length);
    console.log("Valid mapped benches:", benches.length);
    console.log("Geometry types:", geometryTypes);
    console.log("Status values:", [...statuses]);
    console.log(
        "MultiPoints with multiple locations:",
        multiPointWithMultipleLocations
    );


    return benches;
}
