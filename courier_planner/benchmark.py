"""
Phase 4: Performance Testing & Scaling Benchmark Suite.

Evaluates the Intelligent Courier Planning pipeline across increasing input sizes
(parcels N, graph nodes V, and vehicle capacity W), recording per-algorithm
runtimes in milliseconds and providing optimization recommendations.
"""

from __future__ import annotations

import time
from typing import Dict, List

from .datasets import generate_synthetic_dataset
from .graph_routing import compute_delivery_route
from .knapsack import knapsack_dp
from .sorting import merge_sort_parcels


DEFAULT_SIZES = [10, 25, 50, 100, 200, 350]


def run_scaling_benchmark(sizes: List[int] | None = None, seed: int = 101) -> Dict:
    """Measure runtime of each major algorithm step across increasing input sizes."""
    target_sizes = sizes if sizes else list(DEFAULT_SIZES)
    results: List[Dict] = []

    for n in target_sizes:
        # Scale graph vertices and knapsack capacity proportionally with parcel count.
        num_nodes = max(6, min(40, int(n * 0.3) + 5))
        capacity = max(20, min(250, n * 2))

        graph, parcels, cap, _ = generate_synthetic_dataset(
            num_parcels=n,
            num_nodes=num_nodes,
            capacity=capacity,
            seed=seed + n,
        )

        total_start = time.perf_counter_ns()
        sort_res = merge_sort_parcels(parcels, criteria="deadline")
        pack_res = knapsack_dp(sort_res.sorted_parcels, capacity=cap, include_table=False)
        destinations = [p.destination for p in pack_res.selected_parcels]
        route_res = compute_delivery_route(graph, destinations)
        total_ms = (time.perf_counter_ns() - total_start) / 1_000_000.0

        results.append(
            {
                "num_parcels": n,
                "num_nodes": num_nodes,
                "num_edges": len(graph.edges),
                "capacity": cap,
                "selected_parcels": len(pack_res.selected_parcels),
                "stops_visited": len(route_res.stops_to_visit),
                "comparisons": sort_res.comparisons,
                "merge_sort_ms": round(sort_res.runtime_ms, 4),
                "knapsack_dp_ms": round(pack_res.runtime_ms, 4),
                "dijkstra_ms": round(route_res.dijkstra_runtime_ms, 4),
                "tsp_ms": round(route_res.tsp_runtime_ms, 4),
                "total_ms": round(total_ms, 4),
                "total_route_distance": round(route_res.total_distance, 2),
            }
        )

    optimizations = [
        {
            "component": "0/1 Knapsack Dynamic Programming",
            "bottleneck": "O(n * W) time and space grows rapidly when parcel weights or truck capacity W are large (e.g., grams instead of kg).",
            "improvement": "Use a 1D rolling DP array O(W) when table inspection isn't needed, scale/quantize weights by GCD, or apply Branch-and-Bound / FPTAS when W >> n.",
        },
        {
            "component": "Merge Sort Prioritization",
            "bottleneck": "Recursive slice allocations incur O(n) memory churn on very large parcel batches.",
            "improvement": "Use bottom-up iterative Merge Sort with a single reusable auxiliary buffer, or hybrid Timsort switching to Insertion Sort for runs <= 32.",
        },
        {
            "component": "Dijkstra Shortest-Path Matrix",
            "bottleneck": "Running single-source Dijkstra k+1 times costs O((k+1) * (V + E) log V).",
            "improvement": "Apply bidirectional Dijkstra / A* with Euclidean distance heuristic (since coordinates are known) and cache static road-segment distances.",
        },
        {
            "component": "Nearest-Neighbor TSP Approximation",
            "bottleneck": "Greedy Nearest-Neighbor can leave expensive cross-city return legs (up to O(log k) worse than optimal in worst case).",
            "improvement": "Post-process the Nearest-Neighbor tour with 2-opt or 3-opt local edge swaps, or use Christofides' 1.5-approximation algorithm on metric graphs.",
        },
    ]

    complexity_summary = [
        {
            "step": "Merge Sort Prioritization",
            "time_complexity": "O(n log n)",
            "space_complexity": "O(n)",
            "role": "Stable ordering by deadline / priority",
        },
        {
            "step": "0/1 Knapsack DP",
            "time_complexity": "O(n * W)",
            "space_complexity": "O(n * W) / O(W)",
            "role": "Exact optimal single-trip box packing",
        },
        {
            "step": "Dijkstra's Algorithm (k+1 runs)",
            "time_complexity": "O(k * (V + E) log V)",
            "space_complexity": "O(V + E)",
            "role": "Exact shortest road paths among stops",
        },
        {
            "step": "Nearest-Neighbor TSP",
            "time_complexity": "O(k^2)",
            "space_complexity": "O(k^2)",
            "role": "Fast tour approximation over selected stops",
        },
    ]

    return {
        "benchmarks": results,
        "complexity_summary": complexity_summary,
        "optimizations": optimizations,
    }
