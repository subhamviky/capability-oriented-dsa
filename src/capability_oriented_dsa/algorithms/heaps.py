"""Binary heap kernels: the structure itself, plus the patterns built on it."""

from __future__ import annotations

from collections.abc import Sequence
from itertools import pairwise
from typing import Any

from ..core.errors import AlgorithmPreconditionError, InvalidInputError
from ..structures.states import HeapState


class HeapAlgorithms:
    @staticmethod
    def _before(left: Any, right: Any, max_heap: bool) -> bool:
        """True if ``left`` must sit above ``right``."""
        return bool(left > right) if max_heap else bool(left < right)

    @staticmethod
    def push(state: HeapState[Any], value: Any) -> None:
        """Insert ``value``. Every comparison comes before the first write, so one that
        raises leaves the heap unchanged."""
        values = state.values
        path = [len(values)]
        while path[-1] > 0:
            parent = (path[-1] - 1) // 2
            if not HeapAlgorithms._before(value, values[parent], state.max_heap):
                break
            path.append(parent)
        values.append(value)
        HeapAlgorithms._shift(values, path, value)

    @staticmethod
    def peek(state: HeapState[Any]) -> Any:
        if not state.values:
            raise InvalidInputError("heap is empty")
        return state.values[0]

    @staticmethod
    def pop(state: HeapState[Any]) -> Any:
        """Remove and return the top element; like ``push``, all comparisons come first."""
        values = state.values
        if not values:
            raise InvalidInputError("heap is empty")
        top, last = values[0], values[-1]
        path = HeapAlgorithms._path_down(values, 0, len(values) - 1, last, state.max_heap)
        values.pop()
        if values:
            HeapAlgorithms._shift(values, path, last)
        return top

    @staticmethod
    def _path_down(values: list[Any], index: int, size: int, item: Any, max_heap: bool) -> list[int]:
        """Indices ``item`` passes when it sinks from ``index`` within the first ``size``
        values, its final position last. Reads only."""
        path = [index]
        while True:
            best, best_value = path[-1], item
            for child in (2 * path[-1] + 1, 2 * path[-1] + 2):
                if child < size and HeapAlgorithms._before(values[child], best_value, max_heap):
                    best, best_value = child, values[child]
            if best == path[-1]:
                return path
            path.append(best)

    @staticmethod
    def _shift(values: list[Any], path: list[int], item: Any) -> None:
        """Move each value on ``path`` one step back and put ``item`` at its end."""
        for position, following in pairwise(path):
            values[position] = values[following]
        values[path[-1]] = item

    @staticmethod
    def heapify(values: Sequence[Any], *, max_heap: bool = False) -> HeapState[Any]:
        """Build a heap bottom-up in O(n)."""
        state: HeapState[Any] = HeapState(list(values), max_heap)
        for index in range(len(state.values) // 2 - 1, -1, -1):
            item = state.values[index]
            path = HeapAlgorithms._path_down(state.values, index, len(state.values), item, max_heap)
            HeapAlgorithms._shift(state.values, path, item)
        return state

    @staticmethod
    def top_k(values: Sequence[Any], k: int, *, largest: bool = True) -> list[Any]:
        """The ``k`` largest (or smallest) values, best first, using a heap of size ``k``."""
        if k < 0:
            raise InvalidInputError("k must be non-negative")
        if k == 0:
            return []
        kept: HeapState[Any] = HeapState(max_heap=not largest)
        for value in values:
            if len(kept.values) < k:
                HeapAlgorithms.push(kept, value)
            elif HeapAlgorithms._before(value, kept.values[0], largest):
                HeapAlgorithms.pop(kept)
                HeapAlgorithms.push(kept, value)
        return sorted(kept.values, reverse=largest)

    @staticmethod
    def merge_sorted(lists: Sequence[Sequence[Any]]) -> list[Any]:
        """k-way merge of individually sorted lists in O(N log k)."""
        for index, items in enumerate(lists):
            if any(items[i] > items[i + 1] for i in range(len(items) - 1)):
                raise AlgorithmPreconditionError(f"list {index} is not sorted")
        frontier: HeapState[tuple[Any, int, int]] = HeapState()
        for index, items in enumerate(lists):
            if items:
                HeapAlgorithms.push(frontier, (items[0], index, 0))
        merged: list[Any] = []
        while frontier.values:
            value, index, position = HeapAlgorithms.pop(frontier)
            merged.append(value)
            if position + 1 < len(lists[index]):
                HeapAlgorithms.push(frontier, (lists[index][position + 1], index, position + 1))
        return merged
