"""Disjoint-set (union-find) kernels: union by size, optional path compression."""

from __future__ import annotations

from typing import Any

from ..core.errors import NotFoundError
from ..structures.states import UnionFindState


class UnionFindAlgorithms:
    @staticmethod
    def make_set(state: UnionFindState, element: Any) -> bool:
        """Add ``element`` as its own set. Returns False if it already exists."""
        if element in state.parent:
            return False
        state.parent[element] = element
        state.size[element] = 1
        state.components += 1
        return True

    @staticmethod
    def find(state: UnionFindState, element: Any, *, compress: bool = True) -> Any:
        """Root of ``element``'s set; iterative. ``compress=False`` leaves the state untouched."""
        if element not in state.parent:
            raise NotFoundError(f"unknown element: {element!r}")
        root = element
        while state.parent[root] != root:
            root = state.parent[root]
        if compress:
            while state.parent[element] != root:
                state.parent[element], element = root, state.parent[element]
        return root

    @staticmethod
    def union(state: UnionFindState, left: Any, right: Any) -> bool:
        """Merge two sets. Returns False if they were already one set.
        Both elements are looked up before ``find`` shortens a path."""
        for element in (left, right):
            if element not in state.parent:
                raise NotFoundError(f"unknown element: {element!r}")
        a = UnionFindAlgorithms.find(state, left)
        b = UnionFindAlgorithms.find(state, right)
        if a == b:
            return False
        if state.size[a] < state.size[b]:
            a, b = b, a
        state.parent[b] = a
        state.size[a] += state.size.pop(b)
        state.components -= 1
        return True

    @staticmethod
    def connected(state: UnionFindState, left: Any, right: Any, *, compress: bool = True) -> bool:
        return bool(
            UnionFindAlgorithms.find(state, left, compress=compress)
            == UnionFindAlgorithms.find(state, right, compress=compress)
        )

    @staticmethod
    def add_all(state: UnionFindState, elements: Any) -> int:
        """Add every element as its own set; returns how many were new (v0.3, S-4).
        All elements are read and hashed before the first write."""
        new = dict.fromkeys(e for e in elements if e not in state.parent)
        for e in new:
            UnionFindAlgorithms.make_set(state, e)
        return len(new)

    @staticmethod
    def group_by_keys(
        state: UnionFindState, elements: Any, keys: Any, element_id: Any = None
    ) -> list[list[Any]]:
        """Connect elements that share ANY key (keys(e) returns several), in O(n * k) with a
        key index instead of comparing every pair; return the groups, each in input order,
        ordered by their first element (v0.3, S-4). ``keys`` and ``element_id`` run, and their
        results are hashed, before the first write."""
        items = list(elements)
        ids = items if element_id is None else [element_id(e) for e in items]
        first_with: dict[Any, Any] = {}
        links: list[tuple[Any, Any]] = []
        for e, eid in zip(items, ids, strict=True):
            for key in keys(e):
                if key in first_with:
                    links.append((first_with[key], eid))
                else:
                    first_with[key] = eid
        UnionFindAlgorithms.add_all(state, ids)  # hashes every id before it writes
        for left, right in links:
            UnionFindAlgorithms.union(state, left, right)
        groups: dict[Any, list[Any]] = {}
        for e, eid in zip(items, ids, strict=True):
            groups.setdefault(UnionFindAlgorithms.find(state, eid), []).append(e)
        return list(groups.values())
