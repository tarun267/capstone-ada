"""
Phase 3: Route Maker and Graph Processing.

1. Dijkstra's Shortest-Path Algorithm (with binary min-heap / heapq):
   Computes single-source shortest paths from the depot and between every
   pair of selected delivery stops in O((V + E) log V) per source.

2. Nearest-Neighbor TSP Approximation:
   Uses the shortest-path distance matrix over the k selected delivery stops
   to construct a closed courier tour starting and ending at the depot in O(k^2).
"""

from __future__ import annotations

import heapq
import math
import time
from typing import Dict, List, Optional, Tuple

from .models import CityGraph, RouteLeg, RouteResult


def dijkstra_shortest_paths(
    graph: CityGraph,
    source: str,
) -> Tuple[Dict[str, float], Dict[str, Optional[str]]]:
    """Run Dijkstra's algorithm from `source` on a non-negative weighted CityGraph.

    Returns:
        distances: Mapping node_id -> shortest path distance from `source` (inf if unreachable).
        predecessors: Mapping node_id -> previous node_id along the shortest path.
    """
    if source not in graph.adjacency:
        raise KeyError(f"Source node '{source}' not found in CityGraph.")

    distances: Dict[str, float] = {node: math.inf for node in graph.adjacency}
    predecessors: Dict[str, Optional[str]] = {node: None for node in graph.adjacency}
    distances[source] = 0.0

    # Min-heap stores (current_best_distance, node_id).
    pq: List[Tuple[float, str]] = [(0.0, source)]

    while pq:
        curr_dist, u = heapq.heappop(pq)
        # Skip stale heap entries whose distance has already been improved.
        if curr_dist > distances[u]:
            continue

        for neighbor, weight in graph.adjacency[u]:
            candidate = curr_dist + weight
            if candidate < distances[neighbor]:
                distances[neighbor] = candidate
                predecessors[neighbor] = u
                heapq.heappush(pq, (candidate, neighbor))

    return distances, predecessors


def reconstruct_path(
    predecessors: Dict[str, Optional[str]],
    source: str,
    target: str,
) -> List[str]:
    """Reconstruct the node sequence from `source` to `target` using predecessors."""
    if source == target:
        return [source]
    path: List[str] = []
    curr: Optional[str] = target
    visited = set()

    while curr is not None:
        if curr in visited:
            return []
        visited.add(curr)
        path.append(curr)
        if curr == source:
            break
        curr = predecessors.get(curr)

    if not path or path[-1] != source:
        return []
    path.reverse()
    return path


def compute_delivery_route(
    graph: CityGraph,
    delivery_destinations: List[str],
    depot_id: Optional[str] = None,
) -> RouteResult:
    """Compute shortest paths (Dijkstra) and approximate TSP route (Nearest-Neighbor).

    Args:
        graph: Weighted city road network.
        delivery_destinations: Node IDs required by packed parcels.
        depot_id: Starting & ending depot node ID (auto-detected if omitted).

    Returns:
        RouteResult containing Dijkstra outputs, pairwise matrix, TSP sequence,
        expanded road-network legs, and exact runtime telemetry.
    """
    depot = depot_id or graph.get_depot_id()

    # Deduplicate target delivery stops while preserving deterministic order.
    unique_stops: List[str] = []
    seen = {depot}
    for dest in delivery_destinations:
        if dest in graph.adjacency and dest not in seen:
            seen.add(dest)
            unique_stops.append(dest)

    # --- Step 3A: Dijkstra's Algorithm for all relevant stops ---
    dijkstra_start = time.perf_counter_ns()
    all_nodes_needed = [depot] + unique_stops
    all_distances: Dict[str, Dict[str, float]] = {}
    all_predecessors: Dict[str, Dict[str, Optional[str]]] = {}

    for src in all_nodes_needed:
        dists, preds = dijkstra_shortest_paths(graph, src)
        all_distances[src] = dists
        all_predecessors[src] = preds

    dijkstra_ms = (time.perf_counter_ns() - dijkstra_start) / 1_000_000.0

    # Format single-source Dijkstra table from the depot for Phase 3 evidence.
    depot_dists = all_distances[depot]
    depot_preds = all_predecessors[depot]
    dijkstra_from_depot: Dict[str, Dict] = {}
    for node_id in sorted(graph.adjacency.keys()):
        dist = depot_dists[node_id]
        path = reconstruct_path(depot_preds, depot, node_id) if math.isfinite(dist) else []
        dijkstra_from_depot[node_id] = {
            "distance": round(dist, 2) if math.isfinite(dist) else None,
            "predecessor": depot_preds[node_id],
            "path": path,
            "reachable": math.isfinite(dist),
        }

    # Filter out any stops unreachable from the depot.
    reachable_stops = [s for s in unique_stops if math.isfinite(depot_dists[s])]
    unreachable_stops = [s for s in unique_stops if not math.isfinite(depot_dists[s])]

    # Build pairwise shortest-path distance matrix over [depot] + reachable_stops.
    matrix_nodes = [depot] + reachable_stops
    pairwise_matrix: Dict[str, Dict[str, float]] = {}
    for u in matrix_nodes:
        pairwise_matrix[u] = {}
        for v in matrix_nodes:
            d = all_distances[u][v]
            pairwise_matrix[u][v] = round(d, 2) if math.isfinite(d) else -1.0

    # --- Step 3B: Nearest-Neighbor TSP Approximation ---
    tsp_start = time.perf_counter_ns()
    tour_sequence: List[str] = [depot]
    legs: List[RouteLeg] = []
    total_distance = 0.0

    unvisited = set(reachable_stops)
    current = depot
    step_num = 1

    while unvisited:
        # Greedily pick the unvisited stop with minimum shortest-path distance.
        next_stop = min(
            unvisited,
            key=lambda candidate: (all_distances[current][candidate], candidate),
        )
        leg_dist = all_distances[current][next_stop]
        if not math.isfinite(leg_dist):
            # Disconnected component safeguard.
            unreachable_stops.append(next_stop)
            unvisited.remove(next_stop)
            continue

        leg_path = reconstruct_path(all_predecessors[current], current, next_stop)
        legs.append(
            RouteLeg(
                step=step_num,
                from_stop=current,
                to_stop=next_stop,
                distance=leg_dist,
                shortest_path_nodes=leg_path,
            )
        )
        total_distance += leg_dist
        tour_sequence.append(next_stop)
        unvisited.remove(next_stop)
        current = next_stop
        step_num += 1

    # Close the TSP tour by returning to the depot if we visited at least one stop.
    if len(tour_sequence) > 1:
        return_dist = all_distances[current][depot]
        if math.isfinite(return_dist):
            return_path = reconstruct_path(all_predecessors[current], current, depot)
            legs.append(
                RouteLeg(
                    step=step_num,
                    from_stop=current,
                    to_stop=depot,
                    distance=return_dist,
                    shortest_path_nodes=return_path,
                )
            )
            total_distance += return_dist
            tour_sequence.append(depot)

    tsp_ms = (time.perf_counter_ns() - tsp_start) / 1_000_000.0

    return RouteResult(
        depot_id=depot,
        stops_to_visit=reachable_stops,
        dijkstra_from_depot=dijkstra_from_depot,
        pairwise_matrix=pairwise_matrix,
        tour_sequence=tour_sequence,
        legs=legs,
        total_distance=total_distance,
        unreachable_stops=unreachable_stops,
        dijkstra_runtime_ms=dijkstra_ms,
        tsp_runtime_ms=tsp_ms,
    )
