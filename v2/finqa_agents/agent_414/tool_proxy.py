from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Wrap every helper function from ``tools_augmented.py`` with the
``@tool`` decorator provided by HuggingFace *smolagents* so that they can
be called by a ``ToolCallingAgent``.  The decorated callables are exposed
via the list variable ``TOOLS`` which is imported by ``agent_runner.py``.

The *smolagents* decorator performs runtime validation of the docstrings
and therefore **every** parameter must be documented in an ``Args:``
section (otherwise a ``DocstringParsingException`` is raised at import
 time).
"""

from typing import List

from tools_augmented import (
    list_available_report_dates,
    get_disclosure_id,
    list_available_categories,
    get_category_id,
    get_official_total_net_notional,
    get_category_notional,
    compute_sum_of_all_category_notionals,
    get_energy_notional,
)

# ---------------------------------------------------------------------------
# Import the decorator – fall back to a no-op when *smolagents* is absent so
# the file can still be imported in environments without the package.
# ---------------------------------------------------------------------------
try:
    from smolagents.tools import tool as _make_tool  # type: ignore
except ModuleNotFoundError:  # pragma: no cover – keeps static analysis happy

    def _make_tool(fn):  # noqa: D401 – simple identity shim
        return fn


# ---------------------------------------------------------------------------
# 1️⃣  Tool wrappers
# ---------------------------------------------------------------------------


@_make_tool
def list_available_report_dates_tool() -> List[str]:
    """Return every disclosure date available in the database.

    Returns:
        A list of date strings in the format ``YYYY-MM-DD`` ordered from most
        recent to oldest.
    """

    return list_available_report_dates()


@_make_tool
def get_disclosure_id_tool(report_date: str) -> int:
    """Translate a disclosure *report date* into its internal identifier.

    Args:
        report_date: The disclosure date in the format ``YYYY-MM-DD``.

    Returns:
        Integer ``disclosure_id`` corresponding to the supplied
        ``report_date``.
    """

    return get_disclosure_id(report_date)


@_make_tool
def list_available_categories_tool() -> List[str]:
    """List every derivative *category* defined in the database.

    Returns:
        A list of category names sorted alphabetically (e.g., "Agriculture",
        "Energy").
    """

    return list_available_categories()


@_make_tool
def get_category_id_tool(category_name: str) -> int:
    """Return the internal ID for a derivative *category*.

    Args:
        category_name: The exact category name as stored in the database
            (case-sensitive).

    Returns:
        Integer ID corresponding to the supplied ``category_name``.
    """

    return get_category_id(category_name)


@_make_tool
def get_official_total_net_notional_tool(disclosure_id: int) -> float:
    """Return the *official* total net notional for a disclosure.

    Args:
        disclosure_id: Internal disclosure identifier obtained via
            ``get_disclosure_id_tool``.

    Returns:
        Total net notional value (in millions USD) reported in the filing.
    """

    return get_official_total_net_notional(disclosure_id)


@_make_tool
def get_category_notional_tool(disclosure_id: int, category_id: int) -> float:
    """Return the notional amount for a given disclosure–category pair.

    Args:
        disclosure_id: Internal disclosure identifier.
        category_id:   Internal derivative-category identifier.

    Returns:
        Notional value (in millions USD) for the specified pair.
    """

    return get_category_notional(disclosure_id, category_id)


# ----------------------------- supplementary ------------------------------


@_make_tool
def compute_sum_of_all_category_notionals_tool(disclosure_id: int) -> float:
    """Return the arithmetic **sum** of notionals across *all* categories.

    Args:
        disclosure_id: Internal identifier of the disclosure.

    Returns:
        Sum of all category notionals (in millions USD) for the disclosure.
    """

    return compute_sum_of_all_category_notionals(disclosure_id)


@_make_tool
def get_energy_notional_tool(report_date: str) -> float:
    """Convenience helper that fetches the Energy-category notional.

    Args:
        report_date: Disclosure date in the format ``YYYY-MM-DD``.

    Returns:
        Energy-related notional value (in millions USD) for the given date.
    """

    return get_energy_notional(report_date)


# ---------------------------------------------------------------------------
# 2️⃣  Aggregate all tool callables into the TOOLS list expected by
#     ``agent_runner.py``.
# ---------------------------------------------------------------------------

TOOLS = [
    list_available_report_dates_tool,
    get_disclosure_id_tool,
    list_available_categories_tool,
    get_category_id_tool,
    get_official_total_net_notional_tool,
    get_category_notional_tool,
    compute_sum_of_all_category_notionals_tool,
    get_energy_notional_tool,
]

__all__ = ["TOOLS"]