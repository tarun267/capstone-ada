"""Comprehensive unit & integration tests for the Intelligent Courier Planning System."""

import unittest

from courier_planner import (
    CityGraph,
    DeliveryPoint,
    Parcel,
    RoadEdge,
    compute_delivery_route,
    dijkstra_shortest_paths,
    get_preset_dataset,
    knapsack_dp,
    merge_sort_parcels,
    run_courier_plan,
    run_scaling_benchmark,
)


class TestMergeSort(unittest.TestCase):
    def test_sort_by_deadline_and_stability(self):
        parcels = [
            Parcel("P3", "A", 2, 10, deadline=4, priority=3),
            Parcel("P1", "B", 3, 15, deadline=1, priority=5),
            Parcel("P2", "C", 2, 10, deadline=4, priority=3),
            Parcel("P4", "D", 1, 8, deadline=2, priority=4),
        ]
        res = merge_sort_parcels(parcels, criteria="deadline")
        ids = [p.parcel_id for p in res.sorted_parcels]
        # P1 (deadline 1), P4 (deadline 2), then P2 before P3 by tie-breaker ID.
        self.assertEqual(ids, ["P1", "P4", "P2", "P3"])
        self.assertGreater(res.comparisons, 0)
        self.assertGreater(res.merge_operations, 0)

    def test_sort_by_priority(self):
        parcels = [
            Parcel("P1", "A", 2, 10, deadline=2, priority=2),
            Parcel("P2", "B", 2, 10, deadline=5, priority=5),
            Parcel("P3", "C", 2, 10, deadline=1, priority=5),
        ]
        res = merge_sort_parcels(parcels, criteria="priority")
        self.assertEqual([p.parcel_id for p in res.sorted_parcels], ["P3", "P2", "P1"])


class TestKnapsackDP(unittest.TestCase):
    def test_optimal_knapsack_selection(self):
        # Classic instance: capacity 7, optimal subset is P2 (3kg, 14) + P3 (4kg, 16) = 30
        parcels = [
            Parcel("P1", "A", weight=5, value=20, deadline=2, priority=3),
            Parcel("P2", "B", weight=3, value=14, deadline=3, priority=4),
            Parcel("P3", "C", weight=4, value=16, deadline=1, priority=5),
            Parcel("P4", "D", weight=2, value=7, deadline=4, priority=2),
        ]
        res = knapsack_dp(parcels, capacity=7, include_table=True)
        self.assertEqual(res.total_value, 30)
        self.assertEqual(res.total_weight, 7)
        self.assertEqual({p.parcel_id for p in res.selected_parcels}, {"P2", "P3"})
        self.assertIsNotNone(res.dp_table)
        self.assertEqual(res.dp_table[len(parcels)][7], 30)

    def test_zero_capacity_or_empty(self):
        parcels = [Parcel("P1", "A", 3, 10, 1)]
        res = knapsack_dp(parcels, capacity=0)
        self.assertEqual(res.total_value, 0)
        self.assertEqual(res.selected_parcels, [])

    def test_large_capacity_compact_mode(self):
        # Force compact rolling DP branch (n * W > 250,000)
        parcels = [Parcel(f"P{i}", "A", weight=100 + i, value=50 + i * 2, deadline=3) for i in range(60)]
        res = knapsack_dp(parcels, capacity=5000, include_table=True)
        self.assertTrue(res.dp_table_truncated)
        self.assertLessEqual(res.total_weight, 5000)
        self.assertGreater(res.total_value, 0)


class TestGraphRouting(unittest.TestCase):
    def test_dijkstra_and_tsp_tour(self):
        graph = CityGraph()
        for nid, x, y, depot in [
            ("DEPOT", 0, 0, True),
            ("A", 10, 0, False),
            ("B", 20, 0, False),
            ("C", 10, 10, False),
        ]:
            graph.add_point(DeliveryPoint(nid, nid, x, y, is_depot=depot))

        graph.add_edge(RoadEdge("DEPOT", "A", 2.0))
        graph.add_edge(RoadEdge("A", "B", 3.0))
        graph.add_edge(RoadEdge("DEPOT", "B", 10.0))  # Indirect via A is shorter (5.0)
        graph.add_edge(RoadEdge("B", "C", 4.0))
        graph.add_edge(RoadEdge("C", "DEPOT", 6.0))

        dists, _ = dijkstra_shortest_paths(graph, "DEPOT")
        self.assertEqual(dists["B"], 5.0)

        route = compute_delivery_route(graph, ["B", "C"])
        self.assertEqual(route.tour_sequence[0], "DEPOT")
        self.assertEqual(route.tour_sequence[-1], "DEPOT")
        self.assertEqual(set(route.stops_to_visit), {"B", "C"})
        # DEPOT->B (5) + B->C (4) + C->DEPOT (6) = 15
        self.assertAlmostEqual(route.total_distance, 15.0)

    def test_unreachable_node_handled(self):
        graph = CityGraph()
        graph.add_point(DeliveryPoint("DEPOT", "Depot", 0, 0, is_depot=True))
        graph.add_point(DeliveryPoint("A", "A", 1, 1))
        graph.add_point(DeliveryPoint("ISLAND", "Island", 5, 5))
        graph.add_edge(RoadEdge("DEPOT", "A", 3.0))

        route = compute_delivery_route(graph, ["A", "ISLAND"])
        self.assertEqual(route.stops_to_visit, ["A"])
        self.assertEqual(route.unreachable_stops, ["ISLAND"])
        self.assertAlmostEqual(route.total_distance, 6.0)


class TestEndToEndPipeline(unittest.TestCase):
    def test_classroom_demo_end_to_end(self):
        graph, parcels, cap, _ = get_preset_dataset("classroom_demo")
        result = run_courier_plan(graph, parcels, cap, sort_criteria="deadline")
        summary = result["summary"]
        self.assertLessEqual(summary["packed_weight_kg"], cap)
        self.assertGreater(summary["selected_count"], 0)
        self.assertEqual(result["phase3_routing"]["tour_sequence"][0], "DEPOT")
        self.assertEqual(result["phase3_routing"]["tour_sequence"][-1], "DEPOT")

    def test_benchmark_runs_cleanly(self):
        bench = run_scaling_benchmark(sizes=[10, 25])
        self.assertEqual(len(bench["benchmarks"]), 2)
        self.assertGreater(bench["benchmarks"][0]["total_ms"], 0.0)


if __name__ == "__main__":
    unittest.main()
