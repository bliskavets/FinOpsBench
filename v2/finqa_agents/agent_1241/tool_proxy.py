from __future__ import annotations

"""tool_proxy.py
A thin translation layer that exposes the helper functions defined in
*tools_augmented.py* as SmolAgents-compatible *Tool* objects.

SmolAgents inspects the docstring of every callable passed to the
`@smolagents.tools.tool` decorator to build a JSON-schema describing the tool
signature.  **Every parameter must therefore be documented in the docstring** –
otherwise `DocstringParsingException` will be raised at import-time.

This file provides:
• one decorated wrapper for every relevant helper function, each with a fully
  specified docstring ("Args:" / "Returns:").
• a public list named `TOOLS` that enumerates every tool in the order the agent
  runner expects.
"""

from typing import List

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Business-logic helpers
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_fiscal_year_id,
    get_award_category_id,
    get_action_id,
    get_award_shares_thousands,
    fetch_non_vested_shares,
    calculate_percentage_change,
    format_as_percentage,
    list_award_categories,
    get_share_price_on,
)

###############################################################################
# Tool wrappers – each one is a *very* thin shim with a rich docstring        #
###############################################################################


@_make_tool
def get_fiscal_year_id_tool(year_number: int) -> int:  # noqa: D401
    """Return the internal database identifier for a given fiscal year.

    Args:
        year_number: Four-digit fiscal year, for example ``2013``.

    Returns:
        The surrogate primary-key value (integer) from the ``fiscal_years``
        table that corresponds to *year_number*.
    """

    return get_fiscal_year_id(year_number)


@_make_tool
def get_award_category_id_tool(name: str) -> int:  # noqa: D401
    """Return the internal identifier for an award-category name.

    Args:
        name: Exact text of the award category – e.g.
              ``"non-vested performance awards"``.

    Returns:
        The surrogate key (integer) from the ``award_categories`` table.
    """

    return get_award_category_id(name)


@_make_tool
def get_action_id_tool(code: str) -> int:  # noqa: D401
    """Return the internal identifier for an award-action code.

    Args:
        code: Action code such as ``"beginning_of_year"`` or ``"end_of_year"``.

    Returns:
        The surrogate key (integer) from the ``award_actions`` table.
    """

    return get_action_id(code)


@_make_tool
def get_award_shares_thousands_tool(
    fiscal_year_id: int, category_id: int, action_id: int
) -> float:  # noqa: D401
    """Return the *shares_thousands* metric for a (year, category, action) row.

    Args:
        fiscal_year_id: Surrogate key from the ``fiscal_years`` table.
        category_id:    Surrogate key from the ``award_categories`` table.
        action_id:      Surrogate key from the ``award_actions`` table.

    Returns:
        The ``shares_thousands`` value (float) stored in the ``award_records``
        fact table for the specified combination of IDs.
    """

    return get_award_shares_thousands(fiscal_year_id, category_id, action_id)


@_make_tool
def fetch_non_vested_shares_tool(year: int, when: str) -> float:  # noqa: D401
    """Convenience wrapper that fetches non-vested balances in one hop.

    Args:
        year: Fiscal year of interest (e.g., ``2013``).
        when: Either ``"beginning"`` or ``"end"`` – indicates which balance to
              fetch (opening vs. closing).

    Returns:
        Shares outstanding (float, *thousands*) for the requested point in
        time.
    """

    return fetch_non_vested_shares(year, when)


@_make_tool
def calculate_percentage_change_tool(old_value: float, new_value: float) -> float:  # noqa: D401
    """Compute the signed percentage change between two values.

    Args:
        old_value: The starting metric (denominator when computing the change).
        new_value: The ending metric (numerator – value after the change).

    Returns:
        Percentage change expressed as a *float* (e.g., ``-25.0`` means −25 %).
    """

    return calculate_percentage_change(old_value, new_value)


@_make_tool
def format_as_percentage_tool(pct: float, round_to: int = 0) -> str:  # noqa: D401
    """Format a numeric percentage into a human-readable string.

    Args:
        pct:      Raw percentage value produced by
                   ``calculate_percentage_change_tool``.
        round_to: Number of decimal places to keep.  ``0`` (default) rounds to
                   an integer – exactly matching the presentation style in the
                   annual report.

    Returns:
        Percentage string with explicit sign, e.g. ``"-25%"`` or ``"+3%"``.
    """

    return format_as_percentage(pct, round_to)


# ----------------------------- Distractor tools -----------------------------


@_make_tool
def list_award_categories_tool() -> List[str]:  # noqa: D401
    """Return a list of all award-category names (mostly a distraction).

    Args:
        None

    Returns:
        A list of strings – each is a category name found in the database.
    """

    return list_award_categories()


@_make_tool
def get_share_price_on_tool(date_iso: str) -> float:  # noqa: D401
    """Return the company share price on a given calendar date.

    Args:
        date_iso: ISO-8601 date string (``YYYY-MM-DD``).

    Returns:
        Share price in USD (float).
    """

    return get_share_price_on(date_iso)


# ---------------------------------------------------------------------------
# Public registry expected by *agent_runner.py*
# ---------------------------------------------------------------------------

TOOLS = [
    get_fiscal_year_id_tool,
    get_award_category_id_tool,
    get_action_id_tool,
    get_award_shares_thousands_tool,
    fetch_non_vested_shares_tool,
    calculate_percentage_change_tool,
    format_as_percentage_tool,
    # distractors
    list_award_categories_tool,
    get_share_price_on_tool,
]
