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
