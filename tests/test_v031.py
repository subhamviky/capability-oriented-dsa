"""v0.3.1: exact SUBSET_SUM amounts, all-or-nothing heap and union-find changes, depth-limited
DFS, the complete flag on bounded lists, recorded NOT_FOUND outcomes, unknown vertices."""

from __future__ import annotations

import copy
import random
from collections.abc import Callable
from decimal import Decimal
from types import ModuleType
from typing import Any

import pytest

from .conftest import build_graph


def run(facade: Any, structure: str, capability: str, operation: str, state: Any, **kwargs: Any) -> Any:
    return facade.execute(
        structure_type=structure, capability=capability, operation=operation, state=state, **kwargs
    )


# -- DSA-001: amounts without a scale are whole numbers or refused
@pytest.mark.parametrize(
    ("values", "target"),
    [
        ([10.60, 4.50], 15),  # fraction in the values
        ([10, 4], 14.99),  # fraction in the target
        ([100.99, 50.75], 150),
        ([0.4, 0.3], 0.7),
        ([5.0, 2], 7),  # a float is refused by type, whole or not
        (["7"], 7),
        ([7], "7"),
        ([Decimal("1.5")], 1),
        ([Decimal("Infinity")], 1),
        ([Decimal("NaN")], 1),
    ],
)
def test_subset_sum_refuses_inexact_amounts_without_a_scale(
    facade: Any, dsa: ModuleType, values: list[Any], target: Any
) -> None:
    state = dsa.SequenceState(values)
    with pytest.raises(dsa.InvalidInputError, match="scale"):
        run(facade, "SEQUENCE", "OPTIMIZATION", "SUBSET_SUM", state, target=target)


def test_subset_sum_accepts_exact_amounts(facade: Any, dsa: ModuleType) -> None:
    def pick(values: list[Any], target: Any, **kwargs: Any) -> Any:
        state = dsa.SequenceState(values)
        return run(facade, "SEQUENCE", "OPTIMIZATION", "SUBSET_SUM", state, target=target, **kwargs)

    assert pick([5, 2], 7).data == (0, 1)
    assert pick([Decimal("5.00"), 2], Decimal(7)).data == (0, 1)
    assert pick([10.60, 4.50], 15.10, scale=2).data == (0, 1)
    assert pick([5.0, 2], 7, scale=0).data == (0, 1)
    assert pick([100.99, 50.75], 150, scale=2).status is dsa.Status.NOT_FOUND


# -- DSA-002: a failed change leaves the state as it was
class Item:
    """Orders like its number until ``budget`` comparisons have been made, then raises."""

    budget = -1

    def __init__(self, number: int) -> None:
        self.number = number

    def _compare(self) -> None:
        if Item.budget == 0:
            raise TypeError("cannot compare")
        Item.budget -= 1

    def __lt__(self, other: Item) -> bool:
        self._compare()
        return self.number < other.number

    def __gt__(self, other: Item) -> bool:
        self._compare()
        return self.number > other.number


@pytest.fixture
def _unlimited_comparisons() -> Any:
    Item.budget = -1
    yield
    Item.budget = -1


@pytest.mark.usefixtures("_unlimited_comparisons")
@pytest.mark.parametrize("max_heap", [False, True])
@pytest.mark.parametrize("operation", ["PUSH", "POP"])
def test_heap_change_that_fails_at_any_comparison_changes_nothing(
    facade: Any, dsa: ModuleType, operation: str, max_heap: bool
) -> None:
    kwargs = {"value": Item(-1 if not max_heap else 99)} if operation == "PUSH" else {}
    failures = 0
    for budget in range(100):
        Item.budget = -1
        state = dsa.HeapAlgorithms.heapify([Item(n) for n in range(20)], max_heap=max_heap)
        before = list(state.values)
        Item.budget = budget
        result = run(facade, "HEAP", "MUTATION", operation, state, validation_mode="result", **kwargs)
        if result.status is dsa.Status.SUCCESS:
            break
        failures += 1
        assert len(state.values) == len(before)
        assert all(now is then for now, then in zip(state.values, before, strict=True))
    assert failures >= 4  # the sift was interrupted at every level
    assert result.status is dsa.Status.SUCCESS


def test_heap_tuples_with_equal_priority_fail_without_a_change(facade: Any, dsa: ModuleType) -> None:
    state = dsa.HeapState([(1, {"job": "A"})])
    for _ in range(2):
        failed = run(
            facade,
            "HEAP",
            "MUTATION",
            "PUSH",
            state,
            value=(1, {"job": "B"}),
            idempotency_key="k",
            validation_mode="result",
        )
        assert failed.status is dsa.Status.FAILURE
    assert state.values == [(1, {"job": "A"})]
    items = [(1, {"job": "A"}), (2, {"job": "B"}), (2, {"job": "C"}), (3, {"job": "D"})]
    state = dsa.HeapState(list(items))
    with pytest.raises(TypeError):
        run(facade, "HEAP", "MUTATION", "POP", state)
    assert state.values == items


@pytest.mark.parametrize("max_heap", [False, True])
def test_heap_order_matches_sorting(dsa: ModuleType, max_heap: bool) -> None:
    rng = random.Random(2)
    for _ in range(100):
        numbers = [rng.randrange(20) for _ in range(rng.randrange(30))]
        state = dsa.HeapState(max_heap=max_heap)
        for number in numbers:
            dsa.HeapAlgorithms.push(state, number)
        popped = [dsa.HeapAlgorithms.pop(state) for _ in numbers]
        assert popped == sorted(numbers, reverse=max_heap)


def _broken_elements() -> Any:
    yield "x"
    raise RuntimeError("source failed")


@pytest.mark.parametrize("elements", [lambda: ["x", "y", ["bad"]], _broken_elements])
def test_add_all_that_fails_adds_nothing(facade: Any, dsa: ModuleType, elements: Callable[[], Any]) -> None:
    state = dsa.UnionFindState()
    dsa.UnionFindAlgorithms.make_set(state, "a")
    before = copy.deepcopy(state)
    result = run(
        facade, "UNION_FIND", "MUTATION", "ADD_ALL", state, elements=elements(), validation_mode="result"
    )
    assert result.status is dsa.Status.FAILURE
    assert state == before


@pytest.mark.parametrize(
    "third",
    [
        {"id": 3},  # no field for the key function
        {"id": 3, "keys": [["bad"]]},  # a key that cannot be hashed
        {"id": ["bad"], "keys": ["k"]},  # an identifier that cannot be hashed
        {"keys": ["k"]},  # no identifier
    ],
)
def test_group_by_keys_that_fails_connects_nothing(
    facade: Any, dsa: ModuleType, third: dict[str, Any]
) -> None:
    state = dsa.UnionFindState()
    dsa.UnionFindAlgorithms.make_set(state, 1)
    before = copy.deepcopy(state)
    result = run(
        facade,
        "UNION_FIND",
        "MUTATION",
        "GROUP_BY_KEYS",
        state,
        elements=[{"id": 1, "keys": ["k"]}, {"id": 2, "keys": ["k"]}, third],
        keys=lambda e: e["keys"],
        element_id=lambda e: e["id"],
        validation_mode="result",
    )
    assert result.status is dsa.Status.FAILURE
    assert state == before


# -- DSA-003: a depth limit does not hide vertices behind a longer first path
def test_depth_limited_dfs_reaches_what_bfs_reaches(dsa: ModuleType) -> None:
    shortcut = build_graph(dsa, [("A", "B", 1), ("B", "C", 1), ("A", "C", 1), ("C", "D", 1)])
    walk = dsa.TraversalAlgorithms.dfs(dsa.GraphAdapter(shortcut), "A", maximum_depth=2)
    assert walk == ["A", "B", "C", "D"]
    rng = random.Random(3)
    for _ in range(1000):
        names = [str(n) for n in range(rng.randrange(2, 9))]
        edges = [(a, b, 1.0) for a in names for b in names if a != b and rng.random() < 0.3]
        state = build_graph(dsa, edges, directed=rng.random() < 0.5, vertices="".join(names))
        adapter = dsa.GraphAdapter(state)
        for depth in range(len(names) + 1):
            bfs = dsa.TraversalAlgorithms.bfs(adapter, "0", maximum_depth=depth)
            dfs = dsa.TraversalAlgorithms.dfs(adapter, "0", maximum_depth=depth)
            assert len(dfs) == len(set(dfs))
            assert set(dfs) == set(bfs)
        # a limit no path can reach gives the same order as no limit
        assert dfs == dsa.TraversalAlgorithms.dfs(adapter, "0")


# -- DSA-004: complete is False exactly when more results exist
def _bounded_calls(dsa: ModuleType) -> list[tuple[tuple[str, str, str], Any, dict[str, Any], str, int]]:
    diamond = build_graph(
        dsa, [("A", m, 1) for m in "BCE"] + [(m, "D", 1) for m in "BCE"]
    )  # three paths from A to D, five vertices
    trie = dsa.TrieState()
    for word in ("aa", "ab", "ac", "b"):
        dsa.TrieAlgorithms.insert(trie, word)
    ends = {"source": "A", "target": "D"}
    return [
        (("GRAPH", "PATH", "ALL_SIMPLE_PATHS"), diamond, ends, "maximum_paths", 3),
        (("TRIE", "SEARCH", "PREFIX"), trie, {"prefix": "a"}, "maximum_results", 3),
        (("GRAPH", "TRAVERSAL", "BFS"), diamond, {"start": "A"}, "maximum_results", 5),
        (("GRAPH", "TRAVERSAL", "DFS"), diamond, {"start": "A"}, "maximum_results", 5),
    ]


@pytest.mark.parametrize("case", range(4), ids=["ALL_SIMPLE_PATHS", "PREFIX", "BFS", "DFS"])
def test_a_bounded_list_is_complete_only_when_nothing_was_left_out(
    facade: Any, dsa: ModuleType, case: int
) -> None:
    operation, state, inputs, bound, total = _bounded_calls(dsa)[case]
    everything = run(facade, *operation, state, **inputs, **{bound: -1})
    assert len(everything.data) == total and everything.complete is True
    for limit in range(total + 2):
        result = run(facade, *operation, state, **inputs, **{bound: limit})
        assert result.data == everything.data[:limit]
        assert result.complete is (limit >= total)
        assert bool(result.metadata.get("truncated")) is (limit < total)
        assert [m.code for m in result.messages] == (["TRUNCATED"] if limit < total else [])
        assert result.status is (dsa.Status.SUCCESS if limit else dsa.Status.NOT_FOUND)


def test_default_path_bound_is_reported(facade: Any, dsa: ModuleType) -> None:
    middle = [f"m{n}" for n in range(1001)]
    state = build_graph(dsa, [("A", m, 1) for m in middle] + [(m, "Z", 1) for m in middle])
    result = run(facade, "GRAPH", "PATH", "ALL_SIMPLE_PATHS", state, source="A", target="Z")
    assert len(result.data) == 1000 and result.complete is False


# -- DSA-005: a keyed change that found nothing is recorded
def test_not_found_is_recorded_and_replayed(dsa: ModuleType) -> None:
    store = dsa.InMemoryIdempotencyStore()
    facade = dsa.DSAFacade(idempotency_store=store)
    state = dsa.LinkedListState()

    def delete() -> Any:
        return run(facade, "LINKED_LIST", "MUTATION", "DELETE", state, node_id="n1", idempotency_key="k9")

    first = delete()
    assert first.status is dsa.Status.NOT_FOUND and len(store) == 1
    dsa.LinkedListRepository().append(state, 1, "n1")
    before = copy.deepcopy(state)
    second = delete()
    assert second.status is dsa.Status.NOT_FOUND and second.metadata["replayed"] is True
    assert state == before


@pytest.mark.parametrize("validation_mode", ["raise", "result"])
def test_a_missing_key_treated_as_failure_is_not_recorded(dsa: ModuleType, validation_mode: str) -> None:
    store = dsa.InMemoryIdempotencyStore()
    call = {
        "node_id": "n1",
        "idempotency_key": "k9",
        "missing_key_policy": "raise",
        "validation_mode": validation_mode,
    }
    facade = dsa.DSAFacade(idempotency_store=store)
    if validation_mode == "raise":
        with pytest.raises(dsa.NotFoundError):
            run(facade, "LINKED_LIST", "MUTATION", "DELETE", dsa.LinkedListState(), **call)
    else:
        result = run(facade, "LINKED_LIST", "MUTATION", "DELETE", dsa.LinkedListState(), **call)
        assert result.status is dsa.Status.FAILURE
    assert len(store) == 0


# -- DSA-006: an unknown vertex is a missing reference (ADR 0003)
@pytest.mark.parametrize(
    ("capability", "operation", "inputs"),
    [
        ("PATH", "SHORTEST_UNWEIGHTED", {"source": "A", "target": "ZZ"}),
        ("PATH", "DIJKSTRA", {"source": "A", "target": "ZZ"}),
        ("PATH", "ALL_SIMPLE_PATHS", {"source": "ZZ", "target": "A"}),
        ("TRAVERSAL", "BFS", {"start": "ZZ"}),
        ("TRAVERSAL", "DFS", {"start": "ZZ"}),
    ],
)
def test_unknown_vertex_follows_missing_key_policy(
    facade: Any, dsa: ModuleType, capability: str, operation: str, inputs: dict[str, str]
) -> None:
    state = build_graph(dsa, [], vertices="A")
    result = run(facade, "GRAPH", capability, operation, state, **inputs)
    assert result.status is dsa.Status.NOT_FOUND and result.found is False
    assert result.messages[0].code == "NOT_FOUND" and "ZZ" in result.messages[0].text
    with pytest.raises(dsa.NotFoundError, match="ZZ"):
        run(facade, "GRAPH", capability, operation, state, missing_key_policy="raise", **inputs)
