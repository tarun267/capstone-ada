"""
Intelligent Courier Planning System — Core Data Models (Phase 1).

Defines structured, typed representations for parcels, delivery points,
road network edges, city graphs, and algorithm outputs across all phases.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple


@dataclass(frozen=True)
class Parcel:
    """Represents a single customer parcel awaiting dispatch.

    Attributes:
        parcel_id: Unique identifier (e.g., "P1").
        destination: Node ID of the delivery point in the city graph.
        weight: Integer weight in kg (used as constraint in 0/1 Knapsack).
        value: Business priority / delivery utility score (maximized in DP).
        deadline: Delivery deadline in hours from dispatch (lower = more urgent).
        priority: Explicit tier from 1 (standard) to 5 (critical).
        description: Optional human-readable label.
    """

    parcel_id: str
    destination: str
    weight: int
    value: int
    deadline: int
    priority: int = 3
    description: str = ""

    def to_dict(self) -> Dict:
        """Serialize parcel to a JSON-compatible dictionary."""
        return {
            "parcel_id": self.parcel_id,
            "destination": self.destination,
            "weight": self.weight,
            "value": self.value,
            "deadline": self.deadline,
            "priority": self.priority,
            "description": self.description,
            "value_per_kg": round(self.value / self.weight, 2) if self.weight > 0 else 0.0,
        }


@dataclass(frozen=True)
class DeliveryPoint:
    """Represents a node (depot or customer location) in the delivery graph."""

    node_id: str
    label: str
    x: float
    y: float
    is_depot: bool = False

    def to_dict(self) -> Dict:
        return {
            "node_id": self.node_id,
            "label": self.label,
            "x": self.x,
            "y": self.y,
            "is_depot": self.is_depot,
        }


@dataclass(frozen=True)
class RoadEdge:
    """Represents a weighted road connection between two delivery points."""

    source: str
    target: str
    distance: float
    bidirectional: bool = True

    def to_dict(self) -> Dict:
        return {
            "source": self.source,
            "target": self.target,
            "distance": self.distance,
            "bidirectional": self.bidirectional,
        }


@dataclass
class CityGraph:
    """Weighted graph modeled as an adjacency list for Dijkstra & TSP."""

    points: Dict[str, DeliveryPoint] = field(default_factory=dict)
    edges: List[RoadEdge] = field(default_factory=list)
    adjacency: Dict[str, List[Tuple[str, float]]] = field(default_factory=dict)

    def add_point(self, point: DeliveryPoint) -> None:
        self.points[point.node_id] = point
        self.adjacency.setdefault(point.node_id, [])

    def add_edge(self, edge: RoadEdge) -> None:
        if edge.distance < 0:
            raise ValueError(f"Dijkstra requires non-negative weights, got {edge.distance}")
        self.edges.append(edge)
        self.adjacency.setdefault(edge.source, []).append((edge.target, edge.distance))
        self.adjacency.setdefault(edge.target, [])
        if edge.bidirectional:
            self.adjacency[edge.target].append((edge.source, edge.distance))

    def get_depot_id(self) -> str:
        for node_id, point in self.points.items():
            if point.is_depot:
                return node_id
        if "DEPOT" in self.points:
            return "DEPOT"
        return next(iter(self.points))

    def to_dict(self) -> Dict:
        return {
            "points": [p.to_dict() for p in self.points.values()],
            "edges": [e.to_dict() for e in self.edges],
            "adjacency": {
                node: [{"neighbor": nbr, "distance": dist} for nbr, dist in nbrs]
                for node, nbrs in self.adjacency.items()
            },
        }


@dataclass
class SortResult:
    """Output and telemetry from Phase 2 Merge Sort prioritization."""

    sorted_parcels: List[Parcel]
    criteria: str
    comparisons: int
    merge_operations: int
    runtime_ms: float

    def to_dict(self) -> Dict:
        return {
            "sorted_parcels": [p.to_dict() for p in self.sorted_parcels],
            "criteria": self.criteria,
            "comparisons": self.comparisons,
            "merge_operations": self.merge_operations,
            "runtime_ms": round(self.runtime_ms, 4),
        }


@dataclass
class PackingResult:
    """Output and DP evidence from Phase 2 0/1 Knapsack optimization."""

    capacity: int
    selected_parcels: List[Parcel]
    excluded_parcels: List[Parcel]
    total_weight: int
    total_value: int
    utilization_pct: float
    dp_table: Optional[List[List[int]]]
    dp_table_truncated: bool
    backtrack_steps: List[Dict]
    runtime_ms: float

    def to_dict(self) -> Dict:
        return {
            "capacity": self.capacity,
            "selected_parcels": [p.to_dict() for p in self.selected_parcels],
            "excluded_parcels": [p.to_dict() for p in self.excluded_parcels],
            "total_weight": self.total_weight,
            "total_value": self.total_value,
            "utilization_pct": round(self.utilization_pct, 2),
            "dp_table": self.dp_table,
            "dp_table_truncated": self.dp_table_truncated,
            "backtrack_steps": self.backtrack_steps,
            "runtime_ms": round(self.runtime_ms, 4),
        }


@dataclass
class RouteLeg:
    """One leg of the Nearest-Neighbor TSP tour, expanded to road-graph nodes."""

    step: int
    from_stop: str
    to_stop: str
    distance: float
    shortest_path_nodes: List[str]

    def to_dict(self) -> Dict:
        return {
            "step": self.step,
            "from_stop": self.from_stop,
            "to_stop": self.to_stop,
            "distance": round(self.distance, 2),
            "shortest_path_nodes": self.shortest_path_nodes,
        }


@dataclass
class RouteResult:
    """Output from Phase 3 Dijkstra + Nearest-Neighbor TSP routing."""

    depot_id: str
    stops_to_visit: List[str]
    dijkstra_from_depot: Dict[str, Dict]
    pairwise_matrix: Dict[str, Dict[str, float]]
    tour_sequence: List[str]
    legs: List[RouteLeg]
    total_distance: float
    unreachable_stops: List[str]
    dijkstra_runtime_ms: float
    tsp_runtime_ms: float

    def to_dict(self) -> Dict:
        return {
            "depot_id": self.depot_id,
            "stops_to_visit": self.stops_to_visit,
            "dijkstra_from_depot": self.dijkstra_from_depot,
            "pairwise_matrix": self.pairwise_matrix,
            "tour_sequence": self.tour_sequence,
            "legs": [leg.to_dict() for leg in self.legs],
            "total_distance": round(self.total_distance, 2),
            "unreachable_stops": self.unreachable_stops,
            "dijkstra_runtime_ms": round(self.dijkstra_runtime_ms, 4),
            "tsp_runtime_ms": round(self.tsp_runtime_ms, 4),
        }
