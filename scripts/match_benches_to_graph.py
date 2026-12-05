from __future__ import annotations

import json
import math
from collections import Counter
from pathlib import Path

import networkx as nx
import pandas as pd
from pyproj import Transformer
from scipy.spatial import cKDTree

ROOT = Path(__file__).resolve().parents[1]
GRAPH_FILE = ROOT / "data/processed/pedestrian_graph.graphml"
BENCH_FILE = ROOT / "data/processed/benches.clean.csv"
MATCHES_FILE = ROOT / "data/processed/bench_node_matches.csv"
REVIEW_FILE = ROOT / "data/processed/bench_node_matches_review.csv"
REPORT_FILE = ROOT / "data/reports/bench_node_matching_report.json"

REVIEW_THRESHOLD_M = 50.0

PROJECT = Transformer.from_crs("EPSG:4326", "EPSG:26917", always_xy=True)


def analyze(graph_path: Path, bench_path: Path) -> tuple[pd.DataFrame, dict]:
    graph = nx.read_graphml(graph_path)
    if graph.number_of_nodes() == 0:
        raise ValueError("Pedestrian graph has no nodes")

    components = sorted(nx.connected_components(graph), key=len, reverse=True)
    component_by_node = {
        node: index
        for index, component in enumerate(components, start=1)
        for node in component
    }

    node_ids = []
    node_lons = []
    node_lats = []
    for node_id, attributes in graph.nodes(data=True):
        lon = float(attributes["longitude"])

        lat = float(attributes["latitude"])
        if not (math.isfinite(lon) and math.isfinite(lat)):
            raise ValueError(f"Non-finite coordinate at graph vertex {node_id}")
        node_ids.append(node_id)
        node_lons.append(lon)
        node_lats.append(lat)

    x_nodes, y_nodes = PROJECT.transform(node_lons, node_lats)
    node_xy = list(zip(x_nodes, y_nodes))
    tree = cKDTree(node_xy)

    benches = pd.read_csv(bench_path, dtype={"id": "string", "ward": "string"})
    required = {"id", "latitude", "longitude", "status"}
    missing = required - set(benches.columns)
    if missing:
        raise ValueError(f"Missing bench CSV columns: {sorted(missing)}")

    existing = benches.loc[benches["status"] == "Existing"].copy()
    if existing.empty:
        raise ValueError("No benches with status 'Existing' were found")
    if existing["id"].isna().any() or existing["id"].duplicated().any():
        raise ValueError("Existing bench IDs must be present and unique")

    for column in ("latitude", "longitude"):
        existing[column] = pd.to_numeric(existing[column], errors="coerce")
    if not existing[["latitude", "longitude"]].apply(lambda c: c.map(math.isfinite)).all().all():
        raise ValueError("Existing benches contain missing or invalid coordinates")

    x_benches, y_benches = PROJECT.transform(
        existing["longitude"].to_numpy(), existing["latitude"].to_numpy()
    )
    distances, positions = tree.query(list(zip(x_benches, y_benches)), k=1)

    rows = []
    for (row_index, bench), distance, position in zip(
        existing.iterrows(), distances, positions
    ):
        i = int(position)
        node_id = node_ids[i]
        rows.append({
            "benchId": str(bench["id"]),
            "address": "" if pd.isna(bench.get("address")) else str(bench.get("address")),
            "ward": "" if pd.isna(bench.get("ward")) else str(bench.get("ward")),
            "benchLatitude": float(bench["latitude"]),
            "benchLongitude": float(bench["longitude"]),
            "nearestNodeId": node_id,
            "nearestNodeLatitude": node_lats[i],
            "nearestNodeLongitude": node_lons[i],
            "component": component_by_node[node_id],
            "offsetMetres": round(float(distance), 2),
            "needsReview": bool(distance > REVIEW_THRESHOLD_M),
        })

    matches = pd.DataFrame(rows).sort_values("offsetMetres", ascending=False)
    counts = Counter(int(v) for v in matches["component"])
    report = {
        "method": "nearest graph vertex, projected to EPSG:26917 (UTM zone 17N)",
        "bench_status": "Existing",
        "matched_benches": len(matches),
        "graph_nodes": graph.number_of_nodes(),
        "graph_components": len(components),
        "component_sizes_nodes": [len(c) for c in components],
        "benches_by_nearest_node_component": {
            str(i): counts.get(i, 0) for i in range(1, len(components) + 1)
        },
        "offset_median_m": round(float(matches["offsetMetres"].median()), 2),
        "offset_p90_m": round(float(matches["offsetMetres"].quantile(0.90)), 2),
        "offset_p95_m": round(float(matches["offsetMetres"].quantile(0.95)), 2),
        "offset_max_m": round(float(matches["offsetMetres"].max()), 2),
        "offset_over_25m": int((matches["offsetMetres"] > 25).sum()),
        "offset_over_50m": int((matches["offsetMetres"] > 50).sum()),
        "offset_over_100m": int((matches["offsetMetres"] > 100).sum()),
        "review_threshold_m": REVIEW_THRESHOLD_M,
        "caveats": [
            "Nearest vertex is not necessarily nearest point on a pedestrian edge.",
            "Large offsets may simply reflect long network edges or generalized geometry.",
            "Matching does not guarantee physical, legal, or accessible pedestrian access.",
            "This script does not modify source data or the graph.",
        ],
    }
    return matches, report


def main() -> None:
    matches, report = analyze(GRAPH_FILE, BENCH_FILE)
    MATCHES_FILE.parent.mkdir(parents=True, exist_ok=True)
    REPORT_FILE.parent.mkdir(parents=True, exist_ok=True)
    matches.to_csv(MATCHES_FILE, index=False)
    matches.loc[matches["needsReview"]].to_csv(REVIEW_FILE, index=False)
    REPORT_FILE.write_text(json.dumps(report, indent=2), encoding="utf-8")

    print("=== BENCH → PEDESTRIAN GRAPH: VERTEX PROXIMITY CHECK ===")
    for key in (
        "matched_benches", "offset_median_m", "offset_p90_m", "offset_p95_m",
        "offset_max_m", "offset_over_25m", "offset_over_50m", "offset_over_100m"
    ):
        print(f"{key}: {report[key]}")
    print("benches_by_nearest_node_component:", report["benches_by_nearest_node_component"])
    print("\n5 benches farthest from their nearest graph vertex:")
    print(matches[["benchId", "address", "component", "offsetMetres"]].head(5).to_string(index=False))
    print("\nSaved:", MATCHES_FILE)
    print("Review:", REVIEW_FILE)
    print("Report:", REPORT_FILE)
    print("\nNOTE: This is a nearest-VERTEX diagnostic, NOT pedestrian access-point snapping.")


if __name__ == "__main__":
    main()
