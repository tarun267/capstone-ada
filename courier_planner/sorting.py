"""
Phase 2: Package Prioritization via Merge Sort.

Implements a custom, stable recursive Merge Sort algorithm to order parcels
by delivery deadline, priority tier, or composite urgency score.

Time Complexity:  O(n log n) worst, average, and best case.
Space Complexity: O(n) auxiliary space for merging subarrays.
Stability:        Stable (preserves relative order of equal keys).
"""

from __future__ import annotations

import time
from typing import Callable, List, Tuple

from .models import Parcel, SortResult


def _sort_key_for_criteria(criteria: str) -> Callable[[Parcel], Tuple]:
    """Return a comparison tuple key for the requested prioritization policy."""
    if criteria == "deadline":
        # Earlier deadline first, then higher priority, then higher value density.
        return lambda p: (p.deadline, -p.priority, -(p.value / max(p.weight, 1)), p.parcel_id)
    if criteria == "priority":
        # Higher priority tier first (5 -> 1), then earlier deadline.
        return lambda p: (-p.priority, p.deadline, -(p.value / max(p.weight, 1)), p.parcel_id)
    if criteria == "value_density":
        # Highest value-per-kg ratio first, then earlier deadline.
        return lambda p: (-(p.value / max(p.weight, 1)), p.deadline, -p.priority, p.parcel_id)
    if criteria == "urgency":
        # Composite score balancing deadline tightness and priority tier.
        return lambda p: (p.deadline - (p.priority * 0.5), p.deadline, -p.priority, p.parcel_id)
    raise ValueError(f"Unsupported sort criteria: {criteria}")


def merge_sort_parcels(parcels: List[Parcel], criteria: str = "deadline") -> SortResult:
    """Sort parcels using divide-and-conquer Merge Sort and record telemetry.

    Args:
        parcels: Unordered list of Parcel objects.
        criteria: One of 'deadline', 'priority', 'value_density', 'urgency'.

    Returns:
        SortResult containing the sorted list, comparison count, merge count, and runtime.
    """
    key_fn = _sort_key_for_criteria(criteria)
    stats = {"comparisons": 0, "merges": 0}

    start_ns = time.perf_counter_ns()

    def _merge(left: List[Parcel], right: List[Parcel]) -> List[Parcel]:
        """Merge two sorted sublists while preserving stability (<=)."""
        stats["merges"] += 1
        merged: List[Parcel] = []
        i = 0
        j = 0

        while i < len(left) and j < len(right):
            stats["comparisons"] += 1
            # Using <= ensures stability: equal keys from `left` stay ahead of `right`.
            if key_fn(left[i]) <= key_fn(right[j]):
                merged.append(left[i])
                i += 1
            else:
                merged.append(right[j])
                j += 1

        if i < len(left):
            merged.extend(left[i:])
        if j < len(right):
            merged.extend(right[j:])
        return merged

    def _merge_sort(items: List[Parcel]) -> List[Parcel]:
        """Recursively split the parcel list into halves and merge sorted results."""
        if len(items) <= 1:
            return items[:]
        mid = len(items) // 2
        left_sorted = _merge_sort(items[:mid])
        right_sorted = _merge_sort(items[mid:])
        return _merge(left_sorted, right_sorted)

    sorted_list = _merge_sort(parcels)
    elapsed_ms = (time.perf_counter_ns() - start_ns) / 1_000_000.0

    return SortResult(
        sorted_parcels=sorted_list,
        criteria=criteria,
        comparisons=stats["comparisons"],
        merge_operations=stats["merges"],
        runtime_ms=elapsed_ms,
    )
