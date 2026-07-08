"""tool_proxy.py – exposes the helper functions from tools_augmented.py
as *smolagents* tools.  Every wrapper provides a fully-fledged Google-style
Docstring so that `smolagents` can auto-derive a JSON schema without errors.
"""
from __future__ import annotations

from typing import List, Any

# ---------------------------------------------------------------------------
# Domain-specific helper functions that actually query the SQLite database
# ---------------------------------------------------------------------------
from tools_augmented import (
    search_company_ids,
    find_company_ids_by_alias,
    get_company_name,
    get_period_id,
    get_shareholder_index_value,
    compute_percentage_return,
    list_companies_in_sector,
    get_average_index_value,
)

# ---------------------------------------------------------------------------
# Import the @_make_tool decorator.  If *smolagents* is unavailable we fall
# back to a harmless no-op so that importing this module never crashes.
# ---------------------------------------------------------------------------
try:
    from smolagents.tools import tool as _make_tool  # type: ignore
except Exception:  # pragma: no cover – offline / minimal env

    def _make_tool(func: Any = None, **_) -> Any:  # type: ignore[override]
        """Fallback decorator that simply returns the original callable."""

        if func is None:
            return lambda f: f  # noqa: E731 – intentional lambda
        return func

# ---------------------------------------------------------------------------
# Tool wrappers – thin shells with rich docstrings for schema generation.
# ---------------------------------------------------------------------------


@_make_tool
def search_company_ids_tool(name_fragment: str) -> List[int]:
    """Fuzzy search for company identifiers.

    Args:
        name_fragment: Case-insensitive text fragment that must match the
            *beginning* of the official company name.

    Returns:
        A list (possibly empty) of internal company-ID integers whose official
        name starts with the supplied fragment.
    """

    return search_company_ids(name_fragment)


@_make_tool
def find_company_ids_by_alias_tool(alias: str) -> List[int]:
    """Find company identifiers by recorded alias.

    Args:
        alias: Alternative name (nickname, ticker, etc.) recorded for a company.
            The comparison is case-insensitive and must be an exact match.

    Returns:
        A list (possibly empty) of internal company-ID integers that have the
        given alias.
    """

    return find_company_ids_by_alias(alias)


@_make_tool
def get_company_name_tool(company_id: int) -> str:
    """Resolve an internal ID back to the official company name.

    Args:
        company_id: Numeric identifier of the company inside the database.

    Returns:
        The canonical, official company name as stored in the database.
    """

    return get_company_name(company_id)


@_make_tool
def get_period_id_tool(period_label: str) -> int:
    """Translate a textual period label to its internal identifier.

    Args:
        period_label: Fiscal-period label such as ``"12/12"``.

    Returns:
        Integer identifier of the supplied period label inside the database.
    """

    return get_period_id(period_label)


@_make_tool
def get_shareholder_index_value_tool(company_id: int, period_id: int) -> float:
    """Retrieve the cumulative shareholder-return index value.

    Args:
        company_id: Internal numeric identifier of the company.
        period_id:  Internal numeric identifier of the fiscal period.

    Returns:
        The shareholder-return index value (base year normalised to 100) for
        the specified company and period.
    """

    return get_shareholder_index_value(company_id, period_id)


@_make_tool
def compute_percentage_return_tool(
    final_index_value: float, *, base_index_value: float = 100.0
) -> float:
    """Convert index values into percentage cumulative return.

    Args:
        final_index_value: Index value at the end of the measurement window.
        base_index_value:  Index value at the start of the window.  Defaults
            to ``100.0`` because the shareholder-return graph is normalised to
            100 in the base year.

    Returns:
        Cumulative return expressed in *index points* (e.g. an index of 157.38
        relative to 100 ⇒ 57.38).
    """

    return compute_percentage_return(final_index_value, base_index_value)


# ----------------------------- supplementary ------------------------------


@_make_tool
def list_companies_in_sector_tool(sector_name: str) -> List[str]:
    """List companies that belong to the supplied sector label.

    Args:
        sector_name: Sector classification such as ``"FinTech"`` or
            ``"Payments"``.

    Returns:
        A list (possibly empty) of official company names that have the given
        sector label.
    """

    return list_companies_in_sector(sector_name)


@_make_tool
def get_average_index_value_tool(period_label: str) -> float:
    """Compute the average index value across *all* companies for one period.

    Args:
        period_label: Fiscal-period label such as ``"12/12"``.

    Returns:
        The arithmetic mean of shareholder-return index values across every
        company for the specified period.
    """

    return get_average_index_value(period_label)


# ---------------------------------------------------------------------------
# Public export – the ordered list of all decorated tool functions.
# ---------------------------------------------------------------------------

TOOLS = [
    search_company_ids_tool,
    find_company_ids_by_alias_tool,
    get_company_name_tool,
    get_period_id_tool,
    get_shareholder_index_value_tool,
    compute_percentage_return_tool,
    list_companies_in_sector_tool,
    get_average_index_value_tool,
]
