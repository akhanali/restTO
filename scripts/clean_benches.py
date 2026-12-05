from __future__ import annotations

import hashlib
import json
import math
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else ROOT / "data/raw/benches.geojson"
OUT_DIR = ROOT / "data/processed"
REPORT = ROOT / "data/reports/cleaning_report.md"
WEB_COPY = ROOT / "public/data/benches.active.geojson"

ID_FIELD = "ID"
STATUS_FIELD = "STATUS"
ACTIVE_STATUS = "Existing"

TORONTO_BBOX = {"lat_min": 43.55, "lat_max": 43.90, "lng_min": -79.65, "lng_max": -79.10}
DEDUP_METRES = 2.0  
M_PER_DEG_LAT = 111_320.0
M_PER_DEG_LNG = 111_320.0 * math.cos(math.radians(43.7))

COLUMNS = [
    "id", "sourceId", "latitude", "longitude", "address", "status",
    "assetType", "ward", "frontingStreet", "side",
    "sourceFeature", "sourcePart", "outsideApproximateBounds",
    "possibleSpatialDuplicate",
]
REJECTED_COLUMNS = ["sourceFeature", "sourcePart", "sourceId", "reason"]
steps: list[tuple[str, int, str]] = []


def log(step: str, rows: int, note: str = "") -> None:
    steps.append((step, rows, note))
    print(f"{step:<45} {rows:>7,}  {note}")


def clean_text(value: object) -> str | None:
    if value is None:
        return None
    text = str(value).strip()
    return " ".join(text.split()) or None


def valid_coordinates(point: object) -> tuple[float, float] | None:
    if not isinstance(point, (list, tuple)) or len(point) < 2:
        return None
    lng, lat = point[:2]
    if any(isinstance(v, bool) or not isinstance(v, (int, float)) for v in (lng, lat)):
        return None
    if not math.isfinite(lng) or not math.isfinite(lat):
        return None
    if not (-180 <= lng <= 180 and -90 <= lat <= 90):
        return None
    return float(lng), float(lat)


def is_outside_bbox(lat: float, lng: float) -> bool:
    b = TORONTO_BBOX
    return not (
        b["lat_min"] <= lat <= b["lat_max"]
        and b["lng_min"] <= lng <= b["lng_max"]
    )


def extract_rows(features: list[dict]) -> tuple[list[dict], list[dict], Counter, int]:
    rows: list[dict] = []
    rejected: list[dict] = []
    geometries: Counter = Counter()
    expanded_points = 0
    seen_source_ids: dict[str, int] = {}

    for feature_index, feature in enumerate(features):
        if not isinstance(feature, dict):
            rejected.append({"sourceFeature": feature_index, "sourcePart": 0,
                             "sourceId": None, "reason": "Feature is not an object"})
            continue

        properties = feature.get("properties") or {}
        if not isinstance(properties, dict):
            properties = {}
        source_id = clean_text(properties.get(ID_FIELD))

       
        if source_id:
            if source_id in seen_source_ids:
                previous = seen_source_ids[source_id]
                raise ValueError(
                    f"Duplicate {ID_FIELD} '{source_id}' at features "
                    f"{previous} and {feature_index}; inspect the raw data."
                )
            seen_source_ids[source_id] = feature_index

        geometry = feature.get("geometry") or {}
        if not isinstance(geometry, dict):
            geometry = {}
        geometry_type = geometry.get("type", "Missing")
        geometries[str(geometry_type)] += 1
        coordinates = geometry.get("coordinates")

        if geometry_type == "Point":
            points = [coordinates]
        elif geometry_type == "MultiPoint" and isinstance(coordinates, list):
            points = coordinates if coordinates else [None]
        else:
            points = [None]
        expanded_points += len(points)

        for part_index, point in enumerate(points):
            reason = None
            location = valid_coordinates(point)
            if not source_id:
                reason = "Missing source ID"
            elif geometry_type not in ("Point", "MultiPoint"):
                reason = f"Unsupported geometry: {geometry_type}"
            elif location is None:
                reason = "Missing or invalid coordinates"

            if reason:
                rejected.append({
                    "sourceFeature": feature_index,
                    "sourcePart": part_index,
                    "sourceId": source_id,
                    "reason": reason,
                })
                continue

            assert location is not None and source_id is not None
            longitude, latitude = location
            number = clean_text(properties.get("ADDRESSNUMBERTEXT"))
            street = clean_text(properties.get("ADDRESSSTREET"))
            address = clean_text(" ".join(x for x in (number, street) if x))
            address = address or clean_text(properties.get("ADDRESS")) or "Address unavailable"
            status = clean_text(properties.get(STATUS_FIELD)) or "Unknown"

            location_id = (
                source_id if len(points) == 1 else f"{source_id}-part{part_index + 1}"
            )
            rows.append({
                "id": location_id,
                "sourceId": source_id,
                "latitude": latitude,
                "longitude": longitude,
                "address": address,
                "status": status,
                "assetType": clean_text(properties.get("ASSETTYPE")),
                "ward": clean_text(properties.get("WARD")),
                "frontingStreet": clean_text(properties.get("FRONTINGSTREET")),
                "side": clean_text(properties.get("SIDE")),
                "sourceFeature": feature_index,
                "sourcePart": part_index,
                "outsideApproximateBounds": is_outside_bbox(latitude, longitude),
                "possibleSpatialDuplicate": False,
            })

    return rows, rejected, geometries, expanded_points


def nearby_flags(df: pd.DataFrame, metres: float) -> list[bool]:

    x = df["longitude"].to_numpy() * M_PER_DEG_LNG
    y = df["latitude"].to_numpy() * M_PER_DEG_LAT
    grid: dict[tuple[int, int], list[int]] = {}
    flags = [False] * len(df)

    for i in range(len(df)):
        cx, cy = math.floor(x[i] / metres), math.floor(y[i] / metres)
        hit = False
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                for other in grid.get((cx + dx, cy + dy), []):
                    if math.hypot(x[i] - x[other], y[i] - y[other]) <= metres:
                        hit = True
                        break
                if hit:
                    break
            if hit:
                break
        flags[i] = hit
        grid.setdefault((cx, cy), []).append(i)

    return flags


def to_geojson(df: pd.DataFrame) -> dict:
    features = []
    for record in df.to_dict("records"):
        properties = {key: value for key, value in record.items()
                      if key not in ("latitude", "longitude")}
        for key, value in properties.items():
            if pd.isna(value):
                properties[key] = None
        features.append({
            "type": "Feature",
            "geometry": {
                "type": "Point",
                "coordinates": [record["longitude"], record["latitude"]],
            },
            "properties": properties,
        })
    return {"type": "FeatureCollection", "features": features}


def main() -> None:
    if not RAW.is_file():
        raise FileNotFoundError(f"Raw dataset not found: {RAW}")

    raw_bytes = RAW.read_bytes()
    source_hash = hashlib.sha256(raw_bytes).hexdigest()
    source = json.loads(raw_bytes)
    if not isinstance(source, dict) or source.get("type") != "FeatureCollection":
        raise ValueError("Input must be a GeoJSON FeatureCollection")
    features = source.get("features")
    if not isinstance(features, list):
        raise ValueError("GeoJSON must contain a features array")

    log("1. Raw features", len(features))
    rows, rejected, geometry_counts, point_count = extract_rows(features)
    log("2. Extracted point locations", point_count)

    df = pd.DataFrame(rows, columns=COLUMNS)
    rejected_df = pd.DataFrame(rejected, columns=REJECTED_COLUMNS)
    log("3. Valid locations with source IDs", len(df), f"{len(rejected_df)} rejected")

    if df["id"].duplicated().any():
        duplicate = df.loc[df["id"].duplicated(), "id"].iloc[0]
        raise ValueError(f"Generated location ID is not unique: {duplicate}")

    outside_count = int(df["outsideApproximateBounds"].sum())
    log("4. Toronto bounding-box warning", len(df), f"{outside_count} flagged; 0 removed")
    log("5. Preserve all status values", len(df), "no status records removed")
    log("6. Unique source and location IDs", len(df), "conflicts fail the pipeline")

    if len(df):
        df["possibleSpatialDuplicate"] = nearby_flags(df, DEDUP_METRES)
    nearby_count = int(df["possibleSpatialDuplicate"].sum())
    log("7. Flag nearby locations", len(df), f"{nearby_count} flagged; 0 removed")
    log("8. Standardized columns", len(df))

    active = df[df["status"] == ACTIVE_STATUS].copy()
    log("9. Existing-only map subset", len(active), f"status == '{ACTIVE_STATUS}'")

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    WEB_COPY.parent.mkdir(parents=True, exist_ok=True)

    df.to_csv(OUT_DIR / "benches.clean.csv", index=False)
    rejected_df.to_csv(OUT_DIR / "benches.rejected.csv", index=False)
    df[df["possibleSpatialDuplicate"]].to_csv(OUT_DIR / "benches.nearby.csv", index=False)
    WEB_COPY.write_text(
        json.dumps(to_geojson(active), ensure_ascii=False, separators=(",", ":")),
        encoding="utf-8",
    )

    status_counts = df["status"].value_counts().to_dict()
    asset_type_counts = df["assetType"].fillna("Unknown").value_counts().to_dict()
    reject_reason_counts = rejected_df["reason"].value_counts().to_dict()

    report_lines = [
        "# RestTO — bench data cleaning report",
        "",
        f"- Source file: `{RAW}`",
        f"- Source SHA-256: `{source_hash}`",
        f"- Generated (UTC): {datetime.now(timezone.utc):%Y-%m-%d %H:%M:%S}",
        "- Source: [City of Toronto — Street Furniture - Bench](https://open.toronto.ca/dataset/street-furniture-bench/)",
        "",
        "## Pipeline counts",
        "",
        "| Step | Rows remaining | Notes |",
        "|---|---:|---|",
        *[f"| {label} | {count:,} | {note} |" for label, count, note in steps],
        "",
        "## Raw geometry types (source features)",
        "",
        *[f"- {name}: {count:,}" for name, count in sorted(geometry_counts.items())],
        "",
        "## Status distribution (all valid locations)",
        "",
        *[f"- {name}: {count:,}" for name, count in sorted(status_counts.items())],
        "",
        "## Asset types (all valid locations)",
        "",
        *[f"- {name}: {count:,}" for name, count in sorted(asset_type_counts.items())],
        "",
        "## Rejected locations (not exported to the map or analysis CSV)",
        "",
        f"- Total rejected: {len(rejected_df):,}",
        *[f"- {name}: {count:,}" for name, count in sorted(reject_reason_counts.items())],
        "",
        "## Choices and limitations",
        "",
        f"- Locations within {DEDUP_METRES:g} metres are **flagged, not deleted**. Nearby records may represent different real benches.",
        "- Locations outside the approximate Toronto bounding box are **flagged, not deleted**. An authoritative city boundary may be used later.",
        "- All valid bench statuses are retained in `benches.clean.csv`; only `Existing` records are exported to the website GeoJSON.",
        "- Source IDs must be unique across raw features; conflicting IDs stop the pipeline for manual review.",
        "- Records lacking IDs or valid point coordinates are written to `benches.rejected.csv` instead of being silently discarded.",
        "- The source is not a complete inventory of public seating. A missing record does not prove a missing bench.",
        "- The City's `Existing` status does not independently confirm that a bench is currently present or usable.",
        "",
        "## Generated files",
        "",
        "- `data/processed/benches.clean.csv`: full validated dataset",
        "- `data/processed/benches.rejected.csv`: rejected locations and reasons",
        "- `data/processed/benches.nearby.csv`: possible spatial duplicates for review",
        "- `public/data/benches.active.geojson`: Existing-only features for RestTO",
    ]
    REPORT.write_text("\n".join(report_lines) + "\n", encoding="utf-8")

    print("\nProcessing complete.")
    print(f"Valid: {len(df):,}; Existing: {len(active):,}; Rejected: {len(rejected_df):,}")
    print(f"Map data: {WEB_COPY.relative_to(ROOT)}")
    print(f"Report: {REPORT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
