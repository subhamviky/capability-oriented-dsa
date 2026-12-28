"""v0.3.2: scaled amounts of any length are exact; a failed UNION leaves the state unchanged."""

from __future__ import annotations

import copy
from decimal import Decimal, Overflow, localcontext
from types import ModuleType
from typing import Any

import pytest

LONG = "1" * 29  # one digit more than the default decimal precision


def optimize(dsa: ModuleType, operation: str, values: list[Any], **kwargs: Any) -> Any:
    return dsa.DSAFacade().execute(
        structure_type="SEQUENCE",
        capability="OPTIMIZATION",
        operation=operation,
        state=dsa.SequenceState(values),
        **kwargs,
    )


# -- DSA-007: no rounding beyond 28 digits
def test_long_amounts_with_a_scale_are_not_rounded(dsa: ModuleType) -> None:
    amounts = [Decimal(LONG + ".01"), Decimal(LONG + ".02"), Decimal("0.01")]
    assert optimize(dsa, "SUBSET_SUM", amounts, target=Decimal(LONG + ".02"), scale=2).data == (1,)
    assert optimize(dsa, "SUBSET_SUM", amounts[:1], target=Decimal(LONG + ".02"), scale=2).data is None
    assert optimize(dsa, "SUBSET_SUM", [LONG + ".01"], target=LONG + ".01", scale=2).data == (0,)
    tiny = Decimal("0." + LONG)
    assert optimize(dsa, "SUBSET_SUM", [tiny], target=tiny, scale=29).data == (0,)


def test_a_long_amount_with_too_many_fraction_digits_is_refused(dsa: ModuleType) -> None:
    for value in (Decimal(LONG + ".005"), Decimal("1E-999999")):
        with pytest.raises(dsa.InvalidInputError, match="fraction digits"):
            optimize(dsa, "SUBSET_SUM", [value], target=1, scale=2)


def test_an_absurd_exponent_still_overflows_at_once(dsa: ModuleType) -> None:
    with pytest.raises(Overflow):
        optimize(dsa, "SUBSET_SUM", [Decimal("1E+1000000")], target=1, scale=2)


def test_the_best_knapsack_value_is_not_rounded(dsa: ModuleType) -> None:
    best = optimize(
        dsa, "KNAPSACK_01", [(1, Decimal(LONG + ".01")), (1, Decimal("0.02"))], capacity=2, scale=2
    )
    assert best.data == Decimal(LONG + ".03")


def test_the_precision_of_the_caller_does_not_matter(dsa: ModuleType) -> None:
    with localcontext() as context:
        context.prec = 3
        amounts = [Decimal("1234.56"), Decimal("1234.57")]
        assert optimize(dsa, "SUBSET_SUM", amounts, target=Decimal("1234.57"), scale=2).data == (1,)
        best = optimize(dsa, "KNAPSACK_01", [(1, amounts[0])], capacity=1, scale=2).data
    assert best == amounts[0]


# -- a mutation that fails leaves the state untouched (ADR 0004)
@pytest.mark.parametrize(("left", "right"), [("a", "unknown"), ("unknown", "a")])
def test_union_with_an_unknown_element_changes_nothing(dsa: ModuleType, left: str, right: str) -> None:
    state = dsa.UnionFindState(parent={"a": "b", "b": "c", "c": "c"}, size={"c": 3}, components=1)
    before = copy.deepcopy(state)
    result = dsa.DSAFacade().execute(
        structure_type="UNION_FIND",
        capability="MUTATION",
        operation="UNION",
        state=state,
        left=left,
        right=right,
    )
    assert result.status is dsa.Status.NOT_FOUND
    assert state == before
