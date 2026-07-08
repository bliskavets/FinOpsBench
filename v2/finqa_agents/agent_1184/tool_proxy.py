"""tool_proxy.py – bridges the raw functions in tools_augmented.py
with HuggingFace *smolagents* by wrapping them as Tool objects and
exposing them via a TOOLS list that `agent_runner.py` can import.
"""

from __future__ import annotations

from typing import List

# ---------------------------------------------------------------------------
# 1.  Domain-specific business-logic callables coming from our toolbox
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_award_type_id_by_name,
    get_status_id_by_name,
    get_award_count,
    get_weighted_avg_fair_value,
    multiply_numbers,
    list_all_award_types,
    list_years_for_award_type,
)

# ---------------------------------------------------------------------------
# 2.  smolagents' decorator that turns a normal function into a Tool object
# ---------------------------------------------------------------------------
try:
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – smolagents mandated by task
    raise ImportError(
        "The 'smolagents' package must be installed in the execution "
        "environment. Install it via `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# 3.  Thin wrappers that simply forward to the underlying implementation
#     (Docstrings follow Google-style so smolagents can auto-generate schemas.)
# ---------------------------------------------------------------------------


@_make_tool
def get_award_type_id_by_name_tool(type_name: str) -> int:
    """Return the primary-key identifier for an award-type name.

    Args:
        type_name: For example ``"restricted_stock"`` or ``"stock_option"``.

    Returns:
        Internal identifier associated with the given award type.
    """
    return get_award_type_id_by_name(type_name)


@_make_tool
def get_status_id_by_name_tool(status_name: str) -> int:
    """Return the primary-key identifier for an award status (unvested, …).

    Args:
        status_name: Status name such as ``"unvested"`` or ``"vested"``.

    Returns:
        Internal identifier for the provided status label.
    """
    return get_status_id_by_name(status_name)


@_make_tool
def get_award_count_tool(year: int, award_type_id: int, status_id: int) -> int:
    """Return the count of awards for the specified composite key.

    Args:
        year: Fiscal year-end (e.g., 2009).
        award_type_id: Value obtained via :pyfunc:`get_award_type_id_by_name_tool`.
        status_id: Value obtained via :pyfunc:`get_status_id_by_name_tool`.

    Returns:
        Number of awards matching the parameters.
    """
    return get_award_count(year, award_type_id, status_id)


@_make_tool
def get_weighted_avg_fair_value_tool(
    year: int, award_type_id: int, status_id: int
) -> float:
    """Return the weighted-average grant-date fair value (USD per award).

    Args:
        year: Fiscal year-end.
        award_type_id: Award-type identifier.
        status_id: Status identifier.

    Returns:
        Weighted-average fair value expressed in US dollars.
    """
    return get_weighted_avg_fair_value(year, award_type_id, status_id)


@_make_tool
def multiply_numbers_tool(a: float, b: float) -> float:
    """Multiply two numbers and return the product as a float.

    Args:
        a: First multiplicand.
        b: Second multiplicand.

    Returns:
        The product ``a * b``.
    """
    return multiply_numbers(a, b)


# ---------------------------------------------------------------------------
# 4.  Optional / exploratory helpers (not strictly required for the answer)
# ---------------------------------------------------------------------------


@_make_tool
def list_all_award_types_tool() -> List[str]:
    """Return all award-type names available in the dataset.

    Returns:
        List of award-type names ordered by internal id.
    """
    return list_all_award_types()


@_make_tool
def list_years_for_award_type_tool(award_type_name: str) -> List[int]:
    """Return fiscal years in which any records exist for the given award type.

    Args:
        award_type_name: For example ``"restricted_stock"``.

    Returns:
        Sorted list of fiscal year-end integers.
    """
    return list_years_for_award_type(award_type_name)

# ---------------------------------------------------------------------------
# 5.  Public export expected by agent_runner.py
# ---------------------------------------------------------------------------

TOOLS = [
    get_award_type_id_by_name_tool,
    get_status_id_by_name_tool,
    get_award_count_tool,
    get_weighted_avg_fair_value_tool,
    multiply_numbers_tool,
    list_all_award_types_tool,
    list_years_for_award_type_tool,
]
