from __future__ import annotations

import json
import math
from collections import Counter
from pathlib import Path

import networkx as nx
from pyproj import Geod

ROOT = Path(__file__).resolve().parents[1]
RAW_FILE = ROOT / "data/raw/pedestrian_network.geojson"
GRAPH_FILE = ROOT / "data/processed/pedestrian_graph.graphml"
REPORT_FILE = ROOT / "data/reports/pedestrian_graph_report.json"

GEOD = Geod(ellps="WGS84")
NODE_DECIMALS = 8


def valid_coordinate(point: object) -> bool:
    if not isinstance(point, (list, tuple)) or len(point) < 2:
        return False
    lon, lat = point[:2]
    return (
        type(lon) in (int, float)
        and type(lat) in (int, float)
        and math.isfinite(lon)
        and math.isfinite(lat)
        and -180 <= lon <= 180
        and -90 <= lat <= 90
    )


def node_id(point: list) -> str:
    return f"{point[0]:.{NODE_DECIMALS}f},{point[1]:.{NODE_DECIMALS}f}"


def build_graph() -> None:
    with open(RAW_FILE, encoding="utf-8") as file:
        data = json.load(file)

    if data.get("type") != "FeatureCollection" or not isinstance(data.get("features"), list):
        raise ValueError("Expected a GeoJSON FeatureCollection")

    graph = nx.Graph()
    types = Counter()
    road_types = Counter()
    sidewalk_types = Counter()
    crosswalk_types = Counter()

    skipped_segments = 0
    duplicate_edges = 0
    length_discrepancies = 0
    comparable_lengths = 0
    multi_part_features = 0
    segments_longer_than_1km = 0

    for feature in data["features"]:
        geometry = feature.get("geometry") or {}
        props = feature.get("properties") or {}
        geom_type = geometry.get("type", "Missing")
        types[geom_type] += 1
        road_types[str(props.get("ROAD_TYPE") or "Unknown")] += 1
        sidewalk_types[str(props.get("SIDEWALK_DESCRIPTION") or "Unknown")] += 1
        crosswalk_types[str(props.get("CROSSWALK_TYPE") or "Unknown").strip() or "Not specified"] += 1

        if geom_type != "MultiLineString":
            raise ValueError(f"Unexpected geometry: {geom_type}")

        parts = geometry.get("coordinates")
        if not isinstance(parts, list):
            raise ValueError("Invalid MultiLineString coordinates")
        if len(parts) > 1:
            multi_part_features += 1

        feature_geodesic_length = 0.0
        feature_valid = True

        for part in parts:
            if not isinstance(part, list) or len(part) < 2:
                feature_valid = False
                skipped_segments += 1
                continue

            for i in range(len(part) - 1):
                start, end = part[i], part[i + 1]
                if not valid_coordinate(start) or not valid_coordinate(end):
                    feature_valid = False
                    skipped_segments += 1
                    continue

                start_id = node_id(start)
                end_id = node_id(end)
                if start_id == end_id:
                    skipped_segments += 1
                    continue

                _, _, distance = GEOD.inv(start[0], start[1], end[0], end[1])
                if not math.isfinite(distance) or distance <= 0:
                    feature_valid = False
                    skipped_segments += 1
                    continue

                feature_geodesic_length += distance
                if distance > 1000:
                    segments_longer_than_1km += 1

                graph.add_node(start_id, longitude=start[0], latitude=start[1])
                graph.add_node(end_id, longitude=end[0], latitude=end[1])

                if graph.has_edge(start_id, end_id):
                    duplicate_edges += 1
                    if distance < graph[start_id][end_id]["length_m"]:
                        graph[start_id][end_id]["length_m"] = distance
                else:
                    graph.add_edge(
                        start_id,
                        end_id,
                        length_m=distance,
                        object_id=str(props.get("OBJECTID") or ""),
                        road_type=str(props.get("ROAD_TYPE") or ""),
                    )

        source_length = props.get("LENGTH")
        if feature_valid and isinstance(source_length, (int, float)) and source_length > 0:
            comparable_lengths += 1
            if abs(feature_geodesic_length - source_length) / source_length > 0.20:
                length_discrepancies += 1

    component_sizes = sorted((len(c) for c in nx.connected_components(graph)), reverse=True)
    biggest = component_sizes[0] if component_sizes else 0

    report = {
        "source_features": len(data["features"]),
        "geometry_types": dict(types),
        "multi_part_features": multi_part_features,
        "nodes": graph.number_of_nodes(),
        "edges": graph.number_of_edges(),
        "connected_components": len(component_sizes),
        "largest_component_nodes": biggest,
        "largest_component_pct_nodes": round(100 * biggest / graph.number_of_nodes(), 2) if graph.number_of_nodes() else 0,
        "duplicate_edges_collapsed_in_graph": duplicate_edges,
        "invalid_or_degenerate_segments_skipped": skipped_segments,
        "segments_longer_than_1km": segments_longer_than_1km,
        "source_lengths_compared": comparable_lengths,
        "source_length_discrepancies_over_20pct": length_discrepancies,
        "road_type_counts": dict(road_types),
        "sidewalk_description_counts": dict(sidewalk_types),
        "crosswalk_type_counts": dict(crosswalk_types),
        "notes": [
            "Edges are undirected and weighted using geodesic length of consecutive vertices.",
            "Only matching coordinates after 8-decimal rounding are connected; no automatic gap-bridging or intersection splitting.",
            "Source geometry prioritizes topology over precise sidewalk positioning.",
            "Graph is for exploratory analysis; not yet a validated, accessible pedestrian-routing network.",
        ],
    }

    GRAPH_FILE.parent.mkdir(parents=True, exist_ok=True)
    REPORT_FILE.parent.mkdir(parents=True, exist_ok=True)
    nx.write_graphml(graph, GRAPH_FILE)
    REPORT_FILE.write_text(json.dumps(report, indent=2), encoding="utf-8")

    print("=== PEDESTRIAN GRAPH REPORT ===")
    for key in (
        "source_features", "multi_part_features", "nodes", "edges", "connected_components",
        "largest_component_pct_nodes", "duplicate_edges_collapsed_in_graph",
        "invalid_or_degenerate_segments_skipped", "source_lengths_compared",
        "source_length_discrepancies_over_20pct",
    ):
        print(f"{key}: {report[key]}")
    print("Saved graph:", GRAPH_FILE)
    print("Saved report:", REPORT_FILE)


if __name__ == "__main__":
    build_graph()