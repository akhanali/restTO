from __future__ import annotations

import json
import math
from pathlib import Path

import networkx as nx
from pyproj import Geod

ROOT = Path(__file__).resolve().parents[1]
GRAPH_FILE = ROOT / "data/processed/pedestrian_graph.graphml"
SOURCE_FILE = ROOT / "data/raw/pedestrian_network.geojson"
GEOD = Geod(ellps="WGS84")


def inspect_components() -> None:
    graph = nx.read_graphml(GRAPH_FILE)
    components = sorted(nx.connected_components(graph), key=len, reverse=True)

    print("=== GRAPH CONNECTIVITY ===")
    print(f"Nodes: {graph.number_of_nodes():,}")
    print(f"Edges: {graph.number_of_edges():,}")
    print(f"Connected components: {len(components)}")

    for index, nodes in enumerate(components, start=1):
        lats = [float(graph.nodes[node]["latitude"]) for node in nodes]
        lons = [float(graph.nodes[node]["longitude"]) for node in nodes]
        print(f"\nComponent {index}: {len(nodes):,} nodes ({100 * len(nodes) / graph.number_of_nodes():.3f}%)")
        print(f"  Latitudes:  {min(lats):.6f} to {max(lats):.6f}")
        print(f"  Longitudes: {min(lons):.6f} to {max(lons):.6f}")
        if index > 1:
            example = next(iter(nodes))
            print(f"  Example node: {example}")


def inspect_lengths() -> None:
    data = json.loads(SOURCE_FILE.read_text(encoding="utf-8"))
    outliers = []
    comparable = 0
    for index, feature in enumerate(data["features"]):
        props = feature.get("properties") or {}
        parts = (feature.get("geometry") or {}).get("coordinates") or []
        source_length = props.get("LENGTH")
        if not isinstance(source_length, (int, float)) or source_length <= 0:
            continue

        total = 0.0
        valid = True
        for part in parts:
            if len(part) < 2:
                valid = False
                break
            for start, end in zip(part, part[1:]):
                if not all(isinstance(v, (int, float)) and math.isfinite(v) for v in [*start[:2], *end[:2]]):
                    valid = False
                    break
                _, _, length = GEOD.inv(start[0], start[1], end[0], end[1])
                total += length
            if not valid:
                break
        if not valid:
            continue
        comparable += 1
        discrepancy_pct = abs(total - source_length) / source_length * 100
        if discrepancy_pct > 20:
            outliers.append((props.get("OBJECTID"), index, source_length, total, discrepancy_pct))

    print("\n=== SOURCE LENGTH CHECK ===")
    print(f"Compared: {comparable:,} features")
    print(f"Features differing by more than 20%: {len(outliers)}")
    for object_id, index, reported, calculated, pct in sorted(outliers, key=lambda row: row[-1], reverse=True):
        print(f"  OBJECTID={object_id} feature_index={index}: LENGTH={reported:.2f} m, calculated={calculated:.2f} m, difference={pct:.1f}%")


if __name__ == "__main__":
    inspect_components()
    inspect_lengths()
