"""
Unified Courier Planning Pipeline (Phases 1 -> 2 -> 3).

Coordinates:
  1. Parcel Prioritization via Merge Sort
  2. Optimal Box Packing via 0/1 Knapsack Dynamic Programming
  3. Shortest Path Matrix via Dijkstra's Algorithm
  4. Overall Delivery Tour via Nearest-Neighbor TSP Approximation
"""

from __future__ import annotations

import time
from typing import Dict, List, Optional

from .graph_routing import compute_delivery_route
from .knapsack import knapsack_dp
from .models import CityGraph, Parcel
from .sorting import merge_sort_parcels


def run_courier_plan(
    graph: CityGraph,
    parcels: List[Parcel],
    capacity: int,
    sort_criteria: str = "deadline",
    include_dp_table: bool = True,
    depot_id: Optional[str] = None,
) -> Dict:
    """Execute the complete Intelligent Courier Planning pipeline and return structured results."""
    pipeline_start = time.perf_counter_ns()

    # Phase 2A: Sort parcels by deadline / priority using Merge Sort.
    sort_result = merge_sort_parcels(parcels, criteria=sort_criteria)

    # Phase 2B: Determine optimal subset of parcels for one trip using 0/1 Knapsack DP.
    packing_result = knapsack_dp(
        sort_result.sorted_parcels,
        capacity=capacity,
        include_table=include_dp_table,
    )

    # Phase 3: Compute Dijkstra shortest paths and Nearest-Neighbor TSP route.
    target_destinations = [p.destination for p in packing_result.selected_parcels]
    route_result = compute_delivery_route(
        graph=graph,
        delivery_destinations=target_destinations,
        depot_id=depot_id,
    )

    total_runtime_ms = (time.perf_counter_ns() - pipeline_start) / 1_000_000.0

    return {
        "summary": {
            "total_parcels": len(parcels),
            "selected_count": len(packing_result.selected_parcels),
            "excluded_count": len(packing_result.excluded_parcels),
            "capacity_kg": capacity,
            "packed_weight_kg": packing_result.total_weight,
            "utilization_pct": round(packing_result.utilization_pct, 2),
            "total_utility_value": packing_result.total_value,
            "unique_stops_visited": len(route_result.stops_to_visit),
            "total_route_distance": round(route_result.total_distance, 2),
            "total_runtime_ms": round(total_runtime_ms, 4),
            "step_timings_ms": {
                "merge_sort": round(sort_result.runtime_ms, 4),
                "knapsack_dp": round(packing_result.runtime_ms, 4),
                "dijkstra": round(route_result.dijkstra_runtime_ms, 4),
                "nearest_neighbor_tsp": round(route_result.tsp_runtime_ms, 4),
            },
        },
        "graph": graph.to_dict(),
        "input_parcels": [p.to_dict() for p in parcels],
        "phase2_sorting": sort_result.to_dict(),
        "phase2_packing": packing_result.to_dict(),
        "phase3_routing": route_result.to_dict(),
    }
