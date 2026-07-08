from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~
Expose the domain-specific helper functions contained in *tools_augmented.py*
as *smolagents* compatible tools.  The agent_runner.py script imports the
symbol ``TOOLS`` from this module and feeds it into a ``ToolCallingAgent``.

Every wrapper below is decorated with ``@smolagents.tools.tool``.  The
smolagents decorator parses the function’s docstring to build a JSON schema –
hence *every parameter* must have an explicit description inside an ``Args:``
section.  The previous iteration was missing such descriptions for a handful
of parameters which triggered a ``DocstringParsingException``.  This version
fixes that problem by providing fully-specified Google-style docstrings for
all wrappers.
"""

from typing import List

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Business-logic helpers (pure Python) – imported from our augmented toolkit
# ---------------------------------------------------------------------------
from tools_augmented import (  # isort: skip
    list_all_categories,
    list_decoy_categories,
    list_regions,
    get_amount,
    get_credit_card_lines,
    get_core_categories,
    get_total_core_commitments,
    get_total_raw_from_db,
    calculate_percentage,
)

###############################################################################
# SmolAgents wrappers – each has a *complete* docstring for JSON-schema build
###############################################################################


@_make_tool
def list_all_categories_tool(
    include_decoys: bool = True,
    include_total: bool = True,
) -> List[str]:
    """Return every commitment-category name stored in the database.

    Args:
        include_decoys: If *False* the auxiliary (decoy) categories that are
            **not** part of the classic credit-commitment disclosure will be
            filtered out of the result.
        include_total:  If *False* the synthetic *total* line that was added
            for internal data-consistency purposes is omitted.

    Returns:
        Alphabetically sorted list of category names.
    """

    return list_all_categories(include_decoys=include_decoys, include_total=include_total)


@_make_tool
def list_decoy_categories_tool() -> List[str]:
    """Return only the auxiliary (decoy) commitment-category names.

    Returns:
        A list containing the names of commitment types that belong to the
        *decoy* subset and therefore should be excluded from classic analyses.
    """

    return list_decoy_categories()


@_make_tool
def list_regions_tool() -> List[str]:
    """Return the short identifiers of all geographic regions stored.

    Returns:
        List with region codes such as ``["combined", "outside_us", "us"]``.
    """

    return list_regions()


@_make_tool
def get_amount_tool(category: str, year: int, region: str = "combined") -> int:
    """Fetch the amount (in millions USD) for *category / year / region*.

    Args:
        category: Commitment category name (case-insensitive),
            e.g. ``"credit card lines"``.
        year: Fiscal year, e.g. ``2017``.
        region: Geographic region identifier – one of ``"us"``,
            ``"outside_us"`` or ``"combined"``.  Defaults to ``"combined"``.

    Returns:
        The requested amount expressed in **millions** of U.S. dollars.
    """

    return get_amount(category, year, region)


@_make_tool
def get_credit_card_lines_tool(year: int, region: str = "combined") -> int:
    """Return the *credit-card lines* figure for the specified inputs.

    Args:
        year:   Fiscal year, e.g. ``2017``.
        region: Geographic region (``"us"``, ``"outside_us"`` or ``"combined"``).
            Defaults to ``"combined"``.

    Returns:
        Amount in millions of USD committed under credit-card lines.
    """

    return get_credit_card_lines(year, region)


@_make_tool
def get_core_categories_tool() -> List[str]:
    """Return the list of *core* commitment categories.

    The result excludes both the decoy categories and the synthetic *total*
    line so that it aligns exactly with the figures typically disclosed by
    Citi in its 10-K filing.

    Returns:
        List of core category names.
    """

    return get_core_categories()


@_make_tool
def get_total_core_commitments_tool(year: int) -> int:
    """Calculate the total amount of all *core* commitments for *year*.

    Args:
        year: Fiscal year (e.g. ``2017``).

    Returns:
        Sum of all core commitment categories, expressed in millions USD.
    """

    return get_total_core_commitments(year)


@_make_tool
def get_total_raw_from_db_tool(year: int) -> int:
    """Return the *raw* synthetic total for *year* (includes decoys).

    Args:
        year: Fiscal year (e.g. ``2017``).

    Returns:
        Total amount in millions USD across *all* categories – core **and**
        decoys.  Mostly useful for sanity checks or to illustrate the presence
        of trap rows.
    """

    return get_total_raw_from_db(year)


@_make_tool
def calculate_percentage_tool(part: int, whole: int, round_to_int: bool = True) -> str:
    """Convert two integers into a percentage string.

    Args:
        part:  Numerator of the percentage calculation.
        whole: Denominator of the percentage calculation.
        round_to_int: If *True* (default) the result is rounded to the nearest
            whole number; otherwise a value with two decimal places is
            returned.

    Returns:
        Percentage formatted as a string with a trailing ``%`` sign
        (e.g. ``"67%"`` or ``"66.67%"``).
    """

    return calculate_percentage(part, whole, round_to_int)


# ---------------------------------------------------------------------------
# Public list consumed by *agent_runner.py*
# ---------------------------------------------------------------------------

TOOLS = [
    list_all_categories_tool,
    list_decoy_categories_tool,
    list_regions_tool,
    get_amount_tool,
    get_credit_card_lines_tool,
    get_core_categories_tool,
    get_total_core_commitments_tool,
    get_total_raw_from_db_tool,
    calculate_percentage_tool,
]
