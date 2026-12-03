"""
Phase 2: Optimal Box Filling via 0/1 Knapsack Dynamic Programming.

Given a courier vehicle capacity W (kg) and a prioritized list of n parcels
with integer weights w_i and utility values v_i, selects the subset of parcels
maximizing total utility value without exceeding W.

Recurrence:
    dp[i][w] = dp[i - 1][w]                                  if w_i > w
    dp[i][w] = max(dp[i - 1][w], v_i + dp[i - 1][w - w_i])   if w_i <= w

Time Complexity:  O(n * W) pseudo-polynomial
Space Complexity: O(n * W) when full DP table is retained for backtracking/visualization,
                  or O(W) rolling-array mode when n * W exceeds the visualization threshold.
"""

from __future__ import annotations

import time
from typing import Dict, List

from .models import PackingResult, Parcel

# Cap full 2D matrix retention for browser rendering & large benchmark runs.
MAX_TABLE_CELLS = 15_000


def knapsack_dp(
    parcels: List[Parcel],
    capacity: int,
    include_table: bool = True,
) -> PackingResult:
    """Solve 0/1 Knapsack using bottom-up Dynamic Programming.

    Args:
        parcels: Ordered list of candidate parcels (typically pre-sorted by Phase 2 Merge Sort).
        capacity: Maximum vehicle/box weight capacity W (non-negative integer).
        include_table: Whether to retain the 2D DP table for Phase 2 evidence & UI inspection.

    Returns:
        PackingResult with selected parcels, excluded parcels, total weight/value,
        utilization percentage, optional 2D DP table, and backtracking trace.
    """
    if capacity < 0:
        raise ValueError("Vehicle capacity must be non-negative.")

    start_ns = time.perf_counter_ns()
    n = len(parcels)

    if n == 0 or capacity == 0:
        elapsed_ms = (time.perf_counter_ns() - start_ns) / 1_000_000.0
        return PackingResult(
            capacity=capacity,
            selected_parcels=[],
            excluded_parcels=list(parcels),
            total_weight=0,
            total_value=0,
            utilization_pct=0.0,
            dp_table=[[0] * (capacity + 1)] if include_table and capacity <= 200 else None,
            dp_table_truncated=False,
            backtrack_steps=[],
            runtime_ms=elapsed_ms,
        )

    # Full 2D DP table is always needed for exact backtracking unless we store choice bits.
    # For very large benchmark instances (n * W > 250,000), use compact bytearray choice tracking
    # paired with O(W) value array so memory stays lean.
    table_cells = (n + 1) * (capacity + 1)
    keep_full_table = include_table and table_cells <= MAX_TABLE_CELLS

    if table_cells <= 250_000:
        dp: List[List[int]] = [[0] * (capacity + 1) for _ in range(n + 1)]
        for i in range(1, n + 1):
            parcel = parcels[i - 1]
            wt = parcel.weight
            val = parcel.value
            prev_row = dp[i - 1]
            curr_row = dp[i]

            if wt <= 0:
                # Zero-weight positive-value parcels always improve or maintain utility.
                for w in range(capacity + 1):
                    curr_row[w] = prev_row[w] + max(val, 0)
                continue

            for w in range(capacity + 1):
                if wt <= w:
                    take = val + prev_row[w - wt]
                    skip = prev_row[w]
                    curr_row[w] = take if take > skip else skip
                else:
                    curr_row[w] = prev_row[w]

        # Backtrack through dp[n][capacity] to reconstruct the chosen parcel subset.
        selected_indices = set()
        backtrack_steps: List[Dict] = []
        rem_w = capacity

        for i in range(n, 0, -1):
            parcel = parcels[i - 1]
            if dp[i][rem_w] != dp[i - 1][rem_w]:
                selected_indices.add(i - 1)
                prev_w = rem_w
                rem_w = max(0, rem_w - max(parcel.weight, 0))
                backtrack_steps.append(
                    {
                        "row": i,
                        "col": prev_w,
                        "parcel_id": parcel.parcel_id,
                        "decision": "INCLUDE",
                        "dp_value": dp[i][prev_w],
                        "remaining_capacity": rem_w,
                    }
                )
            else:
                backtrack_steps.append(
                    {
                        "row": i,
                        "col": rem_w,
                        "parcel_id": parcel.parcel_id,
                        "decision": "SKIP",
                        "dp_value": dp[i][rem_w],
                        "remaining_capacity": rem_w,
                    }
                )

        backtrack_steps.reverse()
        stored_table = dp if keep_full_table else None
        truncated = include_table and not keep_full_table
    else:
        # Memory-efficient O(W) DP with compact 1-byte decision bitmask per (i, w)
        # for large stress-test datasets.
        prev_row = [0] * (capacity + 1)
        decisions: List[bytearray] = []

        for i in range(n):
            parcel = parcels[i]
            wt = parcel.weight
            val = parcel.value
            curr_row = prev_row[:]
            take_row = bytearray(capacity + 1)

            if wt <= 0:
                for w in range(capacity + 1):
                    curr_row[w] = prev_row[w] + max(val, 0)
                    take_row[w] = 1
            else:
                for w in range(wt, capacity + 1):
                    take = val + prev_row[w - wt]
                    if take > prev_row[w]:
                        curr_row[w] = take
                        take_row[w] = 1
            decisions.append(take_row)
            prev_row = curr_row

        selected_indices = set()
        backtrack_steps = []
        rem_w = capacity
        for i in range(n - 1, -1, -1):
            if decisions[i][rem_w]:
                selected_indices.add(i)
                rem_w = max(0, rem_w - max(parcels[i].weight, 0))

        stored_table = None
        truncated = include_table

    selected_parcels = [p for idx, p in enumerate(parcels) if idx in selected_indices]
    excluded_parcels = [p for idx, p in enumerate(parcels) if idx not in selected_indices]

    total_weight = sum(p.weight for p in selected_parcels)
    total_value = sum(p.value for p in selected_parcels)
    utilization_pct = (total_weight / capacity * 100.0) if capacity > 0 else 0.0

    elapsed_ms = (time.perf_counter_ns() - start_ns) / 1_000_000.0

    return PackingResult(
        capacity=capacity,
        selected_parcels=selected_parcels,
        excluded_parcels=excluded_parcels,
        total_weight=total_weight,
        total_value=total_value,
        utilization_pct=utilization_pct,
        dp_table=stored_table,
        dp_table_truncated=truncated,
        backtrack_steps=backtrack_steps,
        runtime_ms=elapsed_ms,
    )
