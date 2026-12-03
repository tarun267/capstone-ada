# Intelligent Courier Planning System

**Course:** Design and Analysis of Algorithms (ADA) — Capstone Project  
**Student:** Tarun (`2501060239`)  
**Language:** Python 3.13 (Pure Standard Library) + Interactive Web Visualizer (`HTML / CSS / JS`)

---

## Project Overview

This capstone prototype models and solves an end-to-end **Intelligent Courier Planning Problem**. Given a batch of customer parcels (with weight, utility value, deadline, priority, and destination) and a weighted city road network, the system computes:

1. **Prioritized Parcel Sequence** using **Merge Sort** ($O(n \log n)$)
2. **Optimal Single-Trip Packing Plan** using **0/1 Knapsack Dynamic Programming** ($O(n \cdot W)$)
3. **Exact Road Shortest Paths** using **Dijkstra's Algorithm** with a binary min-heap ($O((V + E) \log V)$)
4. **Closed Delivery Tour** using **Nearest-Neighbor TSP Approximation** ($O(k^2)$)

Zero external dependencies are required—both the algorithm engine and the interactive web application run directly on the Python standard library.

---

## Repository Structure

```text
capstone ada/
├── courier_planner/
│   ├── __init__.py          # Package exports
│   ├── models.py            # Phase 1: Parcel, DeliveryPoint, RoadEdge, CityGraph dataclasses
│   ├── sorting.py           # Phase 2A: Custom recursive Merge Sort with telemetry
│   ├── knapsack.py          # Phase 2B: Bottom-up 0/1 Knapsack DP + backtracking
│   ├── graph_routing.py     # Phase 3: Dijkstra shortest paths + Nearest-Neighbor TSP
│   ├── planner.py           # Unified pipeline orchestrator
│   ├── datasets.py          # Built-in presets & synthetic dataset generator
│   └── benchmark.py         # Phase 4: Multi-size scaling benchmarks & optimization notes
├── static/
│   ├── index.html           # 5-Phase interactive web interface
│   ├── styles.css           # Dark technical UI + clean PDF @media print styles
│   └── app.js               # Live SVG road map, DP matrix explorer, Canvas charts
├── tests/
│   └── test_courier_planner.py  # 9 unit & integration tests
├── server.py                # Python HTTP server + JSON API
├── main.py                  # Terminal CLI demonstration runner
├── REPORT.md                # Structured Phase 1–5 Academic Capstone Report
└── README.md                # Project documentation
```

---

## Quick Start

### 1. Launch the Interactive Website
```powershell
python server.py --port 8000
```
Then open **http://127.0.0.1:8000** in your browser.

Inside the web app, you can:
- Switch between **Classroom Demo**, **Urban Express Rush**, **Regional Logistics Hub**, or generate custom **Synthetic Datasets**.
- Add/remove parcels, adjust vehicle capacity $W$, and change sorting policies (`deadline`, `priority`, `value_density`, `urgency`).
- Inspect the **2D DP Table** cell-by-cell with highlighted backtracking decisions (`INCLUDE` / `SKIP`).
- Step through the **SVG City Road Network** leg-by-leg alongside Dijkstra's shortest-path table and the pairwise distance matrix.
- Run **live scaling benchmarks** ($N = 10 \dots 350$) and **Python `unittest` verification** directly from the Phase 4 tab.
- Click **Export PDF Report** in Phase 5 to print/save a clean academic PDF for portal upload.

### 2. Run the CLI Demonstration
```powershell
python main.py --preset classroom_demo --criteria deadline
```

### 3. Run the Unit Test Suite
```powershell
python -m unittest discover -s tests -v
```

---

## Complexity Summary

| Pipeline Stage | Algorithm | Time Complexity | Space Complexity |
|---|---|---|---|
| Parcel Prioritization | Merge Sort (Stable) | $O(n \log n)$ | $O(n)$ |
| Box Filling | 0/1 Knapsack DP | $O(n \cdot W)$ | $O(n \cdot W)$ / $O(W)$ |
| Shortest Paths | Dijkstra (Binary Heap) | $O(k \cdot (V + E) \log V)$ | $O(V + E)$ |
| Tour Construction | Nearest-Neighbor TSP | $O(k^2)$ | $O(k^2)$ |
