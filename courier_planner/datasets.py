"""
Preset and Synthetic Datasets for Courier Planning & Performance Testing.

Provides:
  - Small curated datasets ideal for inspecting DP tables and Dijkstra traces.
  - Medium/large realistic city networks.
  - Deterministic synthetic dataset generator for Phase 4 scaling experiments.
"""

from __future__ import annotations

import math
import random
from typing import Dict, List, Tuple

from .models import CityGraph, DeliveryPoint, Parcel, RoadEdge


def _build_classroom_demo() -> Tuple[CityGraph, List[Parcel], int, str]:
    """7-node city network, 8 parcels, capacity 15 kg (ideal for full DP table study)."""
    graph = CityGraph()
    points = [
        DeliveryPoint("DEPOT", "Central Hub", 140, 210, is_depot=True),
        DeliveryPoint("A", "Sector A (Tech Park)", 290, 95),
        DeliveryPoint("B", "Sector B (Campus)", 320, 315),
        DeliveryPoint("C", "Sector C (Market)", 490, 165),
        DeliveryPoint("D", "Sector D (Hospital)", 520, 345),
        DeliveryPoint("E", "Sector E (Harbor)", 685, 110),
        DeliveryPoint("F", "Sector F (Heights)", 705, 275),
    ]
    for p in points:
        graph.add_point(p)

    edges = [
        RoadEdge("DEPOT", "A", 4.0),
        RoadEdge("DEPOT", "B", 6.0),
        RoadEdge("A", "B", 5.0),
        RoadEdge("A", "C", 4.0),
        RoadEdge("B", "C", 3.0),
        RoadEdge("B", "D", 6.0),
        RoadEdge("C", "D", 4.0),
        RoadEdge("C", "E", 5.0),
        RoadEdge("D", "F", 5.0),
        RoadEdge("E", "F", 4.0),
        RoadEdge("A", "E", 10.0),
    ]
    for e in edges:
        graph.add_edge(e)

    parcels = [
        Parcel("P1", "A", weight=3, value=14, deadline=2, priority=5, description="Medical Kit"),
        Parcel("P2", "C", weight=4, value=16, deadline=4, priority=4, description="Lab Samples"),
        Parcel("P3", "E", weight=5, value=20, deadline=3, priority=5, description="Server Hardware"),
        Parcel("P4", "B", weight=2, value=9, deadline=1, priority=5, description="Exam Papers"),
        Parcel("P5", "D", weight=6, value=22, deadline=5, priority=3, description="Surgical Gear"),
        Parcel("P6", "F", weight=4, value=15, deadline=6, priority=2, description="Office Supplies"),
        Parcel("P7", "C", weight=3, value=11, deadline=2, priority=4, description="Legal Docs"),
        Parcel("P8", "E", weight=7, value=24, deadline=7, priority=2, description="Industrial Valve"),
    ]
    return graph, parcels, 15, "Classroom Demo (7 nodes, 8 parcels, W=15kg)"


def _build_urban_rush() -> Tuple[CityGraph, List[Parcel], int, str]:
    """10-node metro grid, 14 parcels, capacity 24 kg."""
    graph = CityGraph()
    points = [
        DeliveryPoint("DEPOT", "Metro Dispatch", 110, 220, is_depot=True),
        DeliveryPoint("N1", "North Gate", 235, 90),
        DeliveryPoint("N2", "Old Town", 250, 340),
        DeliveryPoint("N3", "Civic Plaza", 385, 185),
        DeliveryPoint("N4", "Rail Terminal", 405, 360),
        DeliveryPoint("N5", "IT Corridor", 535, 85),
        DeliveryPoint("N6", "Riverside", 555, 250),
        DeliveryPoint("N7", "West Mall", 685, 150),
        DeliveryPoint("N8", "South Port", 700, 345),
        DeliveryPoint("N9", "Airport Cargo", 785, 225),
    ]
    for p in points:
        graph.add_point(p)

    edges = [
        RoadEdge("DEPOT", "N1", 3.5),
        RoadEdge("DEPOT", "N2", 4.5),
        RoadEdge("DEPOT", "N3", 6.0),
        RoadEdge("N1", "N3", 3.0),
        RoadEdge("N1", "N5", 6.5),
        RoadEdge("N2", "N3", 4.0),
        RoadEdge("N2", "N4", 3.5),
        RoadEdge("N3", "N5", 4.5),
        RoadEdge("N3", "N6", 3.5),
        RoadEdge("N4", "N6", 4.0),
        RoadEdge("N4", "N8", 7.0),
        RoadEdge("N5", "N7", 4.0),
        RoadEdge("N5", "N6", 3.0),
        RoadEdge("N6", "N7", 4.5),
        RoadEdge("N6", "N8", 4.5),
        RoadEdge("N7", "N9", 3.5),
        RoadEdge("N8", "N9", 4.0),
    ]
    for e in edges:
        graph.add_edge(e)

    parcels = [
        Parcel("P101", "N1", weight=3, value=18, deadline=1, priority=5, description="Blood Bank"),
        Parcel("P102", "N5", weight=5, value=25, deadline=2, priority=5, description="Rack Switch"),
        Parcel("P103", "N3", weight=2, value=12, deadline=3, priority=4, description="Passport Pouch"),
        Parcel("P104", "N9", weight=6, value=30, deadline=2, priority=5, description="Customs Manifest"),
        Parcel("P105", "N2", weight=4, value=14, deadline=5, priority=3, description="Bakery Crate"),
        Parcel("P106", "N6", weight=5, value=21, deadline=4, priority=4, description="Pharma Coldbox"),
        Parcel("P107", "N4", weight=3, value=11, deadline=6, priority=2, description="Stationery Box"),
        Parcel("P108", "N7", weight=4, value=19, deadline=3, priority=4, description="Retail POS"),
        Parcel("P109", "N8", weight=7, value=26, deadline=4, priority=3, description="Marine Sensor"),
        Parcel("P110", "N5", weight=2, value=15, deadline=1, priority=5, description="GPU Module"),
        Parcel("P111", "N9", weight=4, value=17, deadline=5, priority=3, description="Flight Log"),
        Parcel("P112", "N6", weight=3, value=13, deadline=7, priority=2, description="Print Media"),
        Parcel("P113", "N4", weight=6, value=20, deadline=5, priority=3, description="Tool Kit"),
        Parcel("P114", "N7", weight=2, value=10, deadline=8, priority=1, description="Gift Hamper"),
    ]
    return graph, parcels, 24, "Urban Express Rush (10 nodes, 14 parcels, W=24kg)"


def _build_regional_hub() -> Tuple[CityGraph, List[Parcel], int, str]:
    """14-node regional network, 20 parcels, capacity 35 kg."""
    graph, parcels, _, _ = generate_synthetic_dataset(
        num_parcels=20,
        num_nodes=14,
        capacity=35,
        seed=42,
    )
    return graph, parcels, 35, "Regional Logistics Hub (14 nodes, 20 parcels, W=35kg)"


def list_presets() -> List[Dict]:
    """Return metadata for built-in preset scenarios."""
    return [
        {
            "id": "classroom_demo",
            "name": "Classroom Demo",
            "subtitle": "7 nodes · 8 parcels · 15 kg (Full DP Table)",
        },
        {
            "id": "urban_rush",
            "name": "Urban Express Rush",
            "subtitle": "10 nodes · 14 parcels · 24 kg",
        },
        {
            "id": "regional_hub",
            "name": "Regional Logistics Hub",
            "subtitle": "14 nodes · 20 parcels · 35 kg",
        },
    ]


def get_preset_dataset(preset_id: str) -> Tuple[CityGraph, List[Parcel], int, str]:
    """Load one of the named preset datasets."""
    if preset_id == "classroom_demo":
        return _build_classroom_demo()
    if preset_id == "urban_rush":
        return _build_urban_rush()
    if preset_id == "regional_hub":
        return _build_regional_hub()
    raise ValueError(f"Unknown preset dataset: {preset_id}")


def generate_synthetic_dataset(
    num_parcels: int = 20,
    num_nodes: int = 12,
    capacity: int = 35,
    seed: int = 7,
) -> Tuple[CityGraph, List[Parcel], int, str]:
    """Generate a connected planar-like road graph and random parcels for testing/benchmarking."""
    rng = random.Random(seed)
    num_nodes = max(3, num_nodes)
    num_parcels = max(1, num_parcels)

    graph = CityGraph()
    width, height = 820, 420
    margin_x, margin_y = 75, 55

    # Place DEPOT on the left-center so route progression reads naturally.
    depot = DeliveryPoint("DEPOT", "Central Depot", 85, height / 2, is_depot=True)
    graph.add_point(depot)

    node_ids: List[str] = ["DEPOT"]
    coords: Dict[str, Tuple[float, float]] = {"DEPOT": (depot.x, depot.y)}

    for idx in range(1, num_nodes):
        node_id = f"S{idx}"
        # Spread nodes across columns with jitter to avoid messy overlaps.
        col_ratio = idx / max(1, num_nodes - 1)
        x = margin_x + 70 + col_ratio * (width - 2 * margin_x - 70) + rng.uniform(-35, 35)
        y = margin_y + rng.uniform(0, height - 2 * margin_y)
        x = max(140.0, min(width - 45.0, x))
        y = max(45.0, min(height - 45.0, y))
        graph.add_point(DeliveryPoint(node_id, f"Stop {idx}", round(x, 1), round(y, 1)))
        node_ids.append(node_id)
        coords[node_id] = (x, y)

    # First build a random spanning tree so the graph is guaranteed connected.
    added_edges = set()
    for idx in range(1, num_nodes):
        u = node_ids[idx]
        # Connect to one of the 2 closest earlier nodes for realistic road geometry.
        earlier = node_ids[:idx]
        earlier.sort(key=lambda v: math.hypot(coords[u][0] - coords[v][0], coords[u][1] - coords[v][1]))
        v = earlier[0] if len(earlier) == 1 else rng.choice(earlier[: min(2, len(earlier))])
        dist = max(1.0, round(math.hypot(coords[u][0] - coords[v][0], coords[u][1] - coords[v][1]) / 35.0, 1))
        edge_key = tuple(sorted((u, v)))
        if edge_key not in added_edges:
            added_edges.add(edge_key)
            graph.add_edge(RoadEdge(u, v, dist))

    # Add extra cross-links to create alternative shortest-path routes.
    for u in node_ids:
        neighbors_by_dist = [
            v for v in node_ids if v != u and tuple(sorted((u, v))) not in added_edges
        ]
        neighbors_by_dist.sort(
            key=lambda v: math.hypot(coords[u][0] - coords[v][0], coords[u][1] - coords[v][1])
        )
        for v in neighbors_by_dist[:2]:
            if rng.random() < 0.55:
                dist = max(
                    1.0,
                    round(math.hypot(coords[u][0] - coords[v][0], coords[u][1] - coords[v][1]) / 35.0, 1),
                )
                added_edges.add(tuple(sorted((u, v))))
                graph.add_edge(RoadEdge(u, v, dist))

    customer_nodes = node_ids[1:]
    categories = [
        "Express Box",
        "Medical Pack",
        "Electronics",
        "Legal File",
        "Cold Supply",
        "Retail Crate",
        "Spare Parts",
    ]
    parcels: List[Parcel] = []
    max_item_weight = max(2, min(10, capacity // 3 + 2))

    for i in range(1, num_parcels + 1):
        wt = rng.randint(1, max_item_weight)
        priority = rng.randint(1, 5)
        val = wt * rng.randint(3, 6) + priority * 2
        deadline = rng.randint(1, 12)
        dest = rng.choice(customer_nodes)
        parcels.append(
            Parcel(
                parcel_id=f"P{i}",
                destination=dest,
                weight=wt,
                value=val,
                deadline=deadline,
                priority=priority,
                description=rng.choice(categories),
            )
        )

    label = f"Synthetic ({num_nodes} nodes, {num_parcels} parcels, W={capacity}kg, seed={seed})"
    return graph, parcels, capacity, label
