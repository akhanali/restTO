
import { readFileSync } from "node:fs";

// Read the downloaded Toronto bench dataset.
const file = readFileSync("public/data/benches.geojson", "utf8");
const data = JSON.parse(file);

const geometryCounts = {};
const statusCounts = {};

const seenIds = new Set();

let duplicateIds = 0;
let missingCoordinates = 0;
let multipleLocations = 0;
let outsideToronto = 0;

for (const feature of data.features) {
    const properties = feature.properties ?? {};

    if (properties.STATUS !== "Existing") {
        continue;
    }

    const geometry = feature.geometry;

    // Count the geometry types.
    const type = geometry?.type ?? "Missing";
    geometryCounts[type] = (geometryCounts[type] ?? 0) + 1;

    // Count the different bench statuses.
    const status = properties.STATUS ?? "Unknown";
    statusCounts[status] = (statusCounts[status] ?? 0) + 1;

    // Check for duplicate bench identifiers.
    const id = properties.ID;

    if (id != null) {
        if (seenIds.has(id)) {
            duplicateIds++;
        } else {
            seenIds.add(id);
        }
    }

    // Extract the coordinates.
    let coordinates = null;

    if (type === "Point") {
        coordinates = geometry.coordinates;
    } else if (type === "MultiPoint") {
        coordinates = geometry.coordinates[0];

        if (geometry.coordinates.length > 1) {
            multipleLocations++;
        }
    }

    if (
        !Array.isArray(coordinates) ||
        coordinates.length < 2 ||
        !Number.isFinite(coordinates[0]) ||
        !Number.isFinite(coordinates[1])
    ) {
        missingCoordinates++;
        continue;
    }

    const [longitude, latitude] = coordinates;

    // Approximate Toronto bounding box for detecting suspicious data.
    if (
        latitude < 43.55 ||
        latitude > 43.90 ||
        longitude < -79.65 ||
        longitude > -79.10
    ) {
        outsideToronto++;
    }
}

console.log("Total records:", data.features.length);
console.log("Geometry types:", geometryCounts);
console.log("Bench statuses:", statusCounts);
console.log("Duplicate IDs:", duplicateIds);
console.log("Missing/invalid coordinates:", missingCoordinates);
console.log("MultiPoints with multiple locations:", multipleLocations);
console.log("Outside approximate Toronto bounds:", outsideToronto);
