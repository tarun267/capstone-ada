"""
CLI Entry Point for the Intelligent Courier Planning System (ADA Capstone).

Runs Phases 1-4 in the terminal and prints formatted output traces suitable
for inspection, screenshots, and grading verification.
"""

from __future__ import annotations

import argparse

from courier_planner import get_preset_dataset, run_courier_plan, run_scaling_benchmark


def print_banner(title: str) -> None:
    print("\n" + "=" * 78)
    print(f" {title}")
    print("=" * 78)


def main() -> None:
    parser = argparse.ArgumentParser(description="Intelligent Courier Planning CLI Demo")
    parser.add_argument(
        "--preset",
        default="classroom_demo",
        choices=["classroom_demo", "urban_rush", "regional_hub"],
        help="Built-in dataset to execute",
    )
    parser.add_argument(
        "--criteria",
        default="deadline",
        choices=["deadline", "priority", "value_density", "urgency"],
        help="Merge Sort prioritization policy",
    )
    parser.add_argument("--capacity", type=int, default=None, help="Override vehicle capacity (kg)")
    parser.add_argument("--skip-benchmark", action="store_true", help="Skip Phase 4 scaling benchmark")
    args = parser.parse_args()

    graph, parcels, default_cap, label = get_preset_dataset(args.preset)
    capacity = args.capacity if args.capacity is not None else default_cap
    result = run_courier_plan(graph, parcels, capacity, sort_criteria=args.criteria)

    print_banner(f"INTELLIGENT COURIER PLANNING SYSTEM — {label}")
    summary = result["summary"]
    print(
        f"Capacity: {summary['capacity_kg']} kg | "
        f"Packed: {summary['selected_count']}/{summary['total_parcels']} parcels "
        f"({summary['packed_weight_kg']} kg, {summary['utilization_pct']}% used) | "
        f"Total Value: {summary['total_utility_value']}"
    )
    print(
        f"Route Distance: {summary['total_route_distance']} km | "
        f"Stops Visited: {summary['unique_stops_visited']} | "
        f"Total Pipeline Time: {summary['total_runtime_ms']} ms"
    )

    print_banner("PHASE 2A: MERGE SORT PRIORITIZATION")
    sort_res = result["phase2_sorting"]
    print(
        f"Criteria: {sort_res['criteria']} | Comparisons: {sort_res['comparisons']} | "
        f"Merges: {sort_res['merge_operations']} | Time: {sort_res['runtime_ms']} ms"
    )
    print(f"{'ID':<6} {'Dest':<8} {'Wt(kg)':<8} {'Value':<7} {'Deadline':<10} {'Priority':<8}")
    for p in sort_res["sorted_parcels"]:
        print(
            f"{p['parcel_id']:<6} {p['destination']:<8} {p['weight']:<8} "
            f"{p['value']:<7} {p['deadline']:<10} {p['priority']:<8}"
        )

    print_banner("PHASE 2B: 0/1 KNAPSACK DYNAMIC PROGRAMMING")
    pack_res = result["phase2_packing"]
    print(f"Selected Parcels: {[p['parcel_id'] for p in pack_res['selected_parcels']]}")
    print(f"Excluded Parcels: {[p['parcel_id'] for p in pack_res['excluded_parcels']]}")
    print(f"Optimal Utility: {pack_res['total_value']} | DP Time: {pack_res['runtime_ms']} ms")

    print_banner("PHASE 3: DIJKSTRA SHORTEST PATHS & NEAREST-NEIGHBOR TSP")
    route_res = result["phase3_routing"]
    print(f"Tour Sequence: {' -> '.join(route_res['tour_sequence'])}")
    print(f"Total Route Length: {route_res['total_distance']} km")
    for leg in route_res["legs"]:
        path_str = " -> ".join(leg["shortest_path_nodes"])
        print(
            f"  Leg {leg['step']}: {leg['from_stop']} -> {leg['to_stop']} "
            f"({leg['distance']} km) via [{path_str}]"
        )

    if not args.skip_benchmark:
        print_banner("PHASE 4: SCALING BENCHMARK")
        bench = run_scaling_benchmark()
        print(
            f"{'Parcels':<9} {'Nodes':<7} {'Cap':<6} {'Sort(ms)':<10} "
            f"{'DP(ms)':<10} {'Dijk(ms)':<10} {'TSP(ms)':<9} {'Total(ms)':<10}"
        )
        for row in bench["benchmarks"]:
            print(
                f"{row['num_parcels']:<9} {row['num_nodes']:<7} {row['capacity']:<6} "
                f"{row['merge_sort_ms']:<10} {row['knapsack_dp_ms']:<10} "
                f"{row['dijkstra_ms']:<10} {row['tsp_ms']:<9} {row['total_ms']:<10}"
            )


if __name__ == "__main__":
    main()
