from __future__ import annotations

import json
import math
from collections import Counter
from pathlib import Path

import networkx as nx
import pandas as pd
from pyproj import Transformer
from shapely.geometry import LineString, Point
from shapely.strtree import STRtree

ROOT = Path(__file__).resolve().parents[1]
GRAPH_FILE = ROOT / "data/processed/pedestrian_graph.graphml"
BENCH_FILE = ROOT / "data/processed/benches.clean.csv"
NODE_MATCHES_FILE = ROOT / "data/processed/bench_node_matches.csv"
OUTPUT = ROOT / "data/processed/bench_edge_matches.csv"
REVIEW_OUTPUT = ROOT / "data/processed/bench_edge_matches_review.csv"
REPORT_FILE = ROOT / "data/reports/bench_edge_matching_report.json"

REVIEW_THRESHOLD_METRES = 50.0

TO_METRES = Transformer.from_crs("EPSG:4326", "EPSG:26917", always_xy=True)
TO_LONLAT = Transformer.from_crs("EPSG:26917", "EPSG:4326", always_xy=True)


def analyze(graph_path: Path, bench_path: Path,
            node_matches_path: Path | None = None) -> tuple[pd.DataFrame, dict]:
    """Find nearest position on any modeled graph edge for each existing bench."""
    graph = nx.read_graphml(graph_path)
    if not isinstance(graph, nx.Graph) or graph.is_directed():
        raise ValueError("Expected an undirected pedestrian graph")
    if graph.number_of_edges() == 0:
        raise ValueError("Pedestrian graph contains no edges")

    components = sorted(nx.connected_components(graph), key=len, reverse=True)
    component_by_node = {
        node: component_number
        for component_number, nodes in enumerate(components, start=1)
        for node in nodes
    }

    # Convert every graph node once, retaining its original GraphML node ID.
    node_xy = {}
    for node_id, attributes in graph.nodes(data=True):
        lon = float(attributes["longitude"])
        lat = float(attributes["latitude"])
        if not (math.isfinite(lon) and math.isfinite(lat)
                and -180 <= lon <= 180 and -90 <= lat <= 90):
            raise ValueError(f"Invalid graph coordinate at {node_id}")
        x, y = TO_METRES.transform(lon, lat)
        node_xy[node_id] = (x, y)

    edge_geometries: list[LineString] = []
    edge_metadata: list[tuple[str, str, float]] = []
    for start_node, end_node, attributes in graph.edges(data=True):
        line = LineString([node_xy[start_node], node_xy[end_node]])
        if line.is_empty or line.length == 0:
            raise ValueError(f"Degenerate graph edge {start_node} -> {end_node}")
        edge_geometries.append(line)
        edge_metadata.append((start_node, end_node, float(attributes["length_m"])))

   
    tree = STRtree(edge_geometries)

    benches = pd.read_csv(bench_path, dtype={"id": "string", "ward": "string"})
    needed = {"id", "latitude", "longitude", "status"}
    missing = needed.difference(benches.columns)
    if missing:
        raise ValueError(f"Missing bench columns: {sorted(missing)}")
    existing = benches.loc[benches["status"] == "Existing"].copy()
    if existing.empty:
        raise ValueError("No existing benches found")
    if existing["id"].isna().any() or existing["id"].duplicated().any():
        raise ValueError("Existing bench IDs must be present and unique")

    for col in ("latitude", "longitude"):
        existing[col] = pd.to_numeric(existing[col], errors="coerce")
    if not existing[["latitude", "longitude"]].notna().all().all():
        raise ValueError("Missing or non-numeric bench coordinates")

    rows = []
    for _, bench in existing.iterrows():
        latitude = float(bench["latitude"])
        longitude = float(bench["longitude"])
        if not (math.isfinite(latitude) and math.isfinite(longitude)
                and -90 <= latitude <= 90 and -180 <= longitude <= 180):
            raise ValueError(f"Invalid coordinate for bench {bench['id']}")

        x, y = TO_METRES.transform(longitude, latitude)
        bench_point = Point(x, y)
        edge_index = int(tree.nearest(bench_point))
        line = edge_geometries[edge_index]
        start_id, end_id, graph_length_metres = edge_metadata[edge_index]

        distance_along_segment = line.project(bench_point)
        nearest_point = line.interpolate(distance_along_segment)
        offset = bench_point.distance(nearest_point)
        fraction = distance_along_segment / line.length
        snapped_lon, snapped_lat = TO_LONLAT.transform(nearest_point.x, nearest_point.y)

        rows.append({
            "benchId": str(bench["id"]),
            "address": "" if pd.isna(bench.get("address")) else str(bench.get("address")),
            "ward": "" if pd.isna(bench.get("ward")) else str(bench.get("ward")),
            "benchLatitude": latitude,
            "benchLongitude": longitude,
            "edgeStartNodeId": start_id,
            "edgeEndNodeId": end_id,
            "edgeLengthMetres": round(graph_length_metres, 2),
            "fractionAlongEdge": round(fraction, 6),
            "alongEdgeFromStartMetres": round(graph_length_metres * fraction, 2),
            "snappedLatitude": round(snapped_lat, 8),
            "snappedLongitude": round(snapped_lon, 8),
            "component": component_by_node[start_id],
            "offsetMetres": round(offset, 2),
            "needsReview": bool(offset > REVIEW_THRESHOLD_METRES),
        })

    matches = pd.DataFrame(rows)
    report = {
        "method": "nearest geometric graph segment using Shapely STRtree (EPSG:26917)",
        "bench_status": "Existing",
        "matched_benches": len(matches),
        "graph_edges": len(edge_geometries),
        "graph_components": len(components),
        "benches_by_edge_component": {
            str(i): int((matches["component"] == i).sum())
            for i in range(1, len(components) + 1)
        },
        "offset_median_m": round(float(matches["offsetMetres"].median()), 2),
        "offset_p90_m": round(float(matches["offsetMetres"].quantile(0.90)), 2),
        "offset_p95_m": round(float(matches["offsetMetres"].quantile(0.95)), 2),
        "offset_max_m": round(float(matches["offsetMetres"].max()), 2),
        "offset_over_25m": int((matches["offsetMetres"] > 25).sum()),
        "offset_over_50m": int((matches["offsetMetres"] > 50).sum()),
        "offset_over_100m": int((matches["offsetMetres"] > 100).sum()),
        "review_threshold_m": REVIEW_THRESHOLD_METRES,
        "notes": [
            "Closest geometric edge can be inaccessible because of walls, fences, bridges, road sides, or other barriers.",
            "Projection onto an edge is a diagnostic; this does not insert snapped points into the routing graph.",
            "The base graph must be validated for pedestrian access, connectivity and up-to-date conditions before routing.",
            "The closest edge may change when several edges are equally distant.",
            "No existing benches, network edges, or source records are deleted or modified.",
        ],
    }

    if node_matches_path is not None and node_matches_path.exists():
        nodes = pd.read_csv(node_matches_path, dtype={"benchId": "string"})
        if {"benchId", "offsetMetres"}.issubset(nodes.columns):
            node_offsets = nodes[["benchId", "offsetMetres"]].rename(
                columns={"offsetMetres": "nodeOffsetMetres"}
            )
            matches = matches.merge(node_offsets, on="benchId", how="left", validate="one_to_one")
            matches["vertexMinusEdgeMetres"] = (
                matches["nodeOffsetMetres"] - matches["offsetMetres"]
            ).round(2)
            report["vertex_offset_median_m"] = round(float(matches["nodeOffsetMetres"].median()), 2)
            report["median_vertex_minus_edge_m"] = round(float(matches["vertexMinusEdgeMetres"].median()), 2)
            report["vertex_vs_edge_note"] = (
                "Comparison uses vertex matches from an earlier run; regenerate both after network changes."
            )

    return matches.sort_values("offsetMetres", ascending=False), report


def main() -> None:
    matches, report = analyze(GRAPH_FILE, BENCH_FILE, NODE_MATCHES_FILE)
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    REPORT_FILE.parent.mkdir(parents=True, exist_ok=True)
    matches.to_csv(OUTPUT, index=False)
    matches.loc[matches["needsReview"]].to_csv(REVIEW_OUTPUT, index=False)
    REPORT_FILE.write_text(json.dumps(report, indent=2), encoding="utf-8")

    print("=== RESTTO: BENCH → GRAPH EDGE PROXIMITY ===")
    for key in ("matched_benches", "offset_median_m", "offset_p90_m",
                "offset_p95_m", "offset_max_m", "offset_over_25m",
                "offset_over_50m", "offset_over_100m"):
        print(f"{key}: {report[key]}")
    print("benches_by_edge_component:", report["benches_by_edge_component"])
    if "vertex_offset_median_m" in report:
        print("vertex_offset_median_m:", report["vertex_offset_median_m"])
        print("median_vertex_minus_edge_m:", report["median_vertex_minus_edge_m"])
    print("\n5 benches farthest from their nearest graph edge:")
    print(matches[["benchId", "address", "component", "offsetMetres"]].head(5).to_string(index=False))
    print("\nSaved:", OUTPUT)
    print("Review:", REVIEW_OUTPUT)
    print("Report:", REPORT_FILE)
    print("\nCAUTION: Nearest graph edge is NOT necessarily a pedestrian-accessible route.")


if __name__ == "__main__":
    main()
