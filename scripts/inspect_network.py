
import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

FILE = ROOT / "data/raw/pedestrian_network.geojson"

# Read the original GeoJSON.
with open(FILE, "r", encoding="utf-8") as file:
    data = json.load(file)

if data.get("type") != "FeatureCollection":
    raise ValueError("Expected a GeoJSON FeatureCollection")

features = data.get("features")

if not isinstance(features, list):
    raise ValueError("Missing features array")

print("=== PEDESTRIAN NETWORK INSPECTION ===")

print("\nTotal features:", len(features))

# Count the different geometry types.
geometry_types = Counter()

for feature in features:
    geometry = feature.get("geometry") or {}
    geometry_type = geometry.get("type", "Missing")

    geometry_types[geometry_type] += 1

print("\nGeometry types:")
for geometry_type, count in geometry_types.items():
    print(f"  {geometry_type}: {count}")

# Inspect the first feature.
if features:
    first = features[0]

    print("\nAvailable fields:")
    for field in (first.get("properties") or {}).keys():
        print(" ", field)

    print("\nFirst feature properties:")
    print(first.get("properties"))

    geometry = first.get("geometry") or {}

    print("\nFirst geometry type:")
    print(geometry.get("type"))

    print("\nFirst geometry coordinates (preview):")
    print(str(geometry.get("coordinates"))[:500])

print("\nDeclared coordinate reference system:")
print(data.get("crs", "Not explicitly declared"))
