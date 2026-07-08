from __future__ import annotations

"""Proxy module that exposes the *tools_augmented* functions through
`smolagents`' @_make_tool decorator so that they can be consumed by
`agent_runner.py`.

Only a thin wrapper layer is added – the business logic lives inside
*tools_augmented.py*.  Each wrapper’s name ends with ``_tool`` so that its
intent is explicit and potential name-clashes with the raw helpers are
avoided.
"""

from typing import List, Tuple

from smolagents.tools import tool as _make_tool  # type: ignore

# -----------------------------------------------------------------------------
#  Import the underlying domain helpers we want to expose
# -----------------------------------------------------------------------------
from tools_augmented import (
    list_companies as _list_companies,
    search_company as _search_company,
    get_cost_basis as _get_cost_basis,
    get_latest_fair_value as _get_latest_fair_value,
    compute_difference as _compute_difference,
    # — noise / distractor helpers —
    get_unrealized_gain_net_of_tax as _get_unrealized_gain_net_of_tax,
    list_market_indices as _list_market_indices,
    get_index_level as _get_index_level,
)

# -----------------------------------------------------------------------------
#  Core wrappers required for solving the task
# -----------------------------------------------------------------------------


@_make_tool
def list_companies_tool() -> List[str]:
    """Return the full list of company names currently recorded.

    Returns:
        A list of company names sorted alphabetically.
    """

    return _list_companies()


@_make_tool
def search_company_tool(keyword: str) -> List[Tuple[int, str]]:  # type: ignore[valid-type]
    """Search for companies whose name contains *keyword* (case-insensitive).

    Args:
        keyword: Sub-string to search in company names.

    Returns:
        A list of ``(company_id, company_name)`` tuples ordered alphabetically.
    """

    return _search_company(keyword)


@_make_tool
def get_cost_basis_tool(company_id: int) -> float:  # type: ignore[valid-type]
    """Return the acquisition cost basis (millions) for *company_id*.

    Args:
        company_id: Internal id of the company returned by `search_company`.

    Returns:
        Cost basis expressed in millions of currency units.
    """

    return _get_cost_basis(company_id)


@_make_tool
def get_latest_fair_value_tool(company_id: int) -> float:  # type: ignore[valid-type]
    """Return the most recent fair value (millions) for *company_id*.

    Args:
        company_id: Internal company identifier.

    Returns:
        Latest available fair-value measurement in millions.
    """

    return _get_latest_fair_value(company_id)


@_make_tool
def compute_difference_tool(minuend: float, subtrahend: float) -> float:  # type: ignore[valid-type]
    """Subtract *subtrahend* from *minuend* and return the result.

    Args:
        minuend: Number from which to subtract.
        subtrahend: Number that is subtracted.

    Returns:
        ``minuend – subtrahend`` as a float.
    """

    return _compute_difference(minuend, subtrahend)

# -----------------------------------------------------------------------------
#  Supplementary / distractor wrappers (not needed for the optimal solution)
# -----------------------------------------------------------------------------


@_make_tool
def get_unrealized_gain_net_of_tax_tool(
    company_id: int, *, as_of: str = "2012-12-31"
) -> float:  # type: ignore[valid-type]
    """Return unrealised gain *net of tax* for *company_id* on *as_of* date.

    Provided mainly as a distractor – **not** the pre-tax figure requested by
    the task.

    Args:
        company_id: Internal company id.
        as_of: Date in ``YYYY-MM-DD`` format (default ``2012-12-31``).

    Returns:
        Unrealised gain net of tax in millions.
    """

    return _get_unrealized_gain_net_of_tax(company_id, as_of=as_of)


@_make_tool
def list_market_indices_tool() -> List[str]:
    """Return the set of market index names present in the database.

    Purely informational – included as noise for the agent.
    """

    return _list_market_indices()


@_make_tool
def get_index_level_tool(index_name: str, on_date: str = "2012-12-31") -> float:  # type: ignore[valid-type]
    """Return the closing level of *index_name* on *on_date*.

    Noise helper; unrelated to the primary equity-gain question.

    Args:
        index_name: Name of the market index (e.g. "S&P 500").
        on_date: Observation date in ``YYYY-MM-DD`` format (default: 2012-12-31).

    Returns:
        Index level as a float.
    """

    return _get_index_level(index_name, on_date)

# -----------------------------------------------------------------------------
#  Aggregate the wrapped callables in the order they were defined above
# -----------------------------------------------------------------------------

TOOLS = [
    list_companies_tool,
    search_company_tool,
    get_cost_basis_tool,
    get_latest_fair_value_tool,
    compute_difference_tool,
    get_unrealized_gain_net_of_tax_tool,
    list_market_indices_tool,
    get_index_level_tool,
]
