# Intelligent Courier Planning System — Capstone Report

**Subject:** Design and Analysis of Algorithms (ADA)  
**Student:** Tarun (`2501060239`)  
**Total Assessment:** 100 Marks (Phases 1–5)

---

## Phase 1: Courier Problem Design and Planning (20 Marks)

### 1.1 Problem Statement
A regional courier hub dispatches a single delivery vehicle of maximum weight capacity $W$ (kg) from a central `DEPOT` across a city road network $G = (V, E)$ with non-negative road distances $d(u, v) \ge 0$. Given $n$ indivisible parcels—each having a destination $v_i \in V$, weight $w_i \in \mathbb{Z}^+$, business utility value $v_i$, delivery deadline $d_i$, and priority tier $p_i \in \{1,\dots,5\}$—the system must:
1. Prioritize parcels consistently by urgency/deadline.
2. Select an optimal subset of parcels $S$ such that $\sum_{i \in S} w_i \le W$ and $\sum_{i \in S} v_i$ is maximized.
3. Compute exact shortest paths between the depot and all delivery stops required by $S$.
4. Construct a short closed tour starting and ending at `DEPOT` visiting every stop in $S$.

### 1.2 Data Design (`courier_planner/models.py`)
- **`Parcel`**: `parcel_id`, `destination`, `weight`, `value`, `deadline`, `priority`, `description`
- **`DeliveryPoint`**: `node_id`, `label`, `x`, `y`, `is_depot`
- **`RoadEdge`**: `source`, `target`, `distance`, `bidirectional`
- **`CityGraph`**: Sparse adjacency list `Dict[str, List[Tuple[str, float]]]`

### 1.3 System Architecture & Algorithm Selection
```text
[Parcels + CityGraph]
        │
        ▼  (Phase 2A) Merge Sort — O(n log n), stable
[Sorted Parcels]
        │
        ▼  (Phase 2B) 0/1 Knapsack DP — O(n * W), exact optimal subset
[Selected Parcels & Target Stops]
        │
        ▼  (Phase 3A) Dijkstra's Algorithm — O(k * (V + E) log V), exact road distances
[Pairwise Stop Distance Matrix]
        │
        ▼  (Phase 3B) Nearest-Neighbor TSP — O(k^2), fast tour approximation
[Ordered Closed Delivery Route + Telemetry]
```

**Why these algorithms fit:**
- **Merge Sort** guarantees $O(n \log n)$ worst-case time (avoiding Quick Sort's $O(n^2)$ pivot pathology) and preserves relative order on ties (stability).
- **0/1 Knapsack DP** handles indivisible parcels cleanly; Greedy fractional packing cannot solve discrete 0/1 constraints optimally.
- **Dijkstra's Algorithm** using `heapq` is exact and optimal for sparse road graphs with non-negative distances.
- **Nearest-Neighbor TSP** bypasses the $O(k!)$ intractability of exact TSP while producing practical tours in $O(k^2)$ time.

---

## Phase 2: Package Prioritization and Box Filling (20 Marks)

- **Sorting (`courier_planner/sorting.py`)**: Recursive divide-and-conquer `merge_sort_parcels` supports `deadline`, `priority`, `value_density`, and `urgency` policies while tracking comparisons and merge operations.
- **0/1 Knapsack DP (`courier_planner/knapsack.py`)**:
  $$\text{dp}[i][w] = \begin{cases} \text{dp}[i-1][w] & \text{if } w_i > w \\ \max(\text{dp}[i-1][w],\; v_i + \text{dp}[i-1][w - w_i]) & \text{if } w_i \le w \end{cases}$$
  Reconstructs the exact `INCLUDE` / `SKIP` decisions by backtracking from $\text{dp}[n][W]$, and automatically switches to a compact $O(W)$ rolling array with byte-packed choice flags when $n \cdot W > 250{,}000$.

---

## Phase 3: Route Maker and Graph Processing (20 Marks)

- **Dijkstra's Algorithm (`courier_planner/graph_routing.py`)**: Executed from `DEPOT` and each unique stop in the packed parcel set, yielding shortest-path distances, predecessor pointers, and expanded road-segment paths.
- **Nearest-Neighbor TSP**: Starting at `DEPOT`, repeatedly selects the closest unvisited delivery stop in the metric shortest-path matrix and closes the cycle back to `DEPOT`. Disconnected nodes are gracefully isolated and reported in `unreachable_stops`.

---

## Phase 4: Performance Testing and Optimization (20 Marks)

- **Multi-Size Benchmarking (`courier_planner/benchmark.py`)**: Evaluates increasing workloads ($N = 10, 25, 50, 100, 200, 350$) and logs millisecond timings per phase.
- **Correctness Suite (`tests/test_courier_planner.py`)**: 9 automated `unittest` cases verify sorting stability, DP optimality, compact DP mode, Dijkstra indirect path preference, unreachable-node handling, and end-to-end integration.
- **Optimization Proposals**:
  1. Weight GCD scaling / Branch-and-Bound for huge knapsack capacities $W$.
  2. Reusable auxiliary array / Timsort hybrid for Merge Sort.
  3. Bidirectional Dijkstra or $A^*$ with Euclidean coordinates $(x, y)$.
  4. 2-opt local edge-swap refinement over the Nearest-Neighbor TSP tour.

---

## Phase 5: Final Report and Demonstration (20 Marks)

Both a **CLI interface** (`python main.py`) and an **Interactive Web Portal** (`python server.py`) are provided. The web portal includes a dedicated **Phase 5** tab with live narrative explanation, raw execution trace export (`.json` / `.md`), and a print-ready PDF stylesheet (`Export PDF Report`).
