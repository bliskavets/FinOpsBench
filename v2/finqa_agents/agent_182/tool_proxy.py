from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose every callable *tool* from ``tools_augmented.py`` through the
``@tool`` decorator supplied by the *smolagents* package.  The public
``TOOLS`` list is imported by ``agent_runner.py`` to build the
``ToolCallingAgent``.

We provide *rich* docstrings that enumerate **all** parameters and return
values, because `smolagents` converts these docstrings into JSON schemas
at import time.  Omitting an argument description would therefore raise a
``DocstringParsingException``.
"""

from typing import List, Dict

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Import the raw Python functions that implement each tool’s behaviour
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_in_scope_period_labels,
    find_period_label,
    get_nol_amount,
    calculate_percentage,
    list_supported_jurisdictions,
    get_total_nol_for_jurisdiction,
    get_tax_policy_changes,
    describe_jurisdiction,
)

###############################################################################
# Core tools – required to solve the task
###############################################################################


@_make_tool
def list_in_scope_period_labels_tool() -> List[str]:
    """Return labels for every NOL-expiration period inside the company’s
    20-year carry-forward window.

    Args:
    Returns:
        A chronologically-sorted list of period-range labels (e.g.,
        ["2004 to 2008", "2009 to 2013", ...]).
    """

    return list_in_scope_period_labels()


@_make_tool
def find_period_label_tool(start_year: int, end_year: int) -> str:
    """Return the human-readable period label that spans *start_year* … *end_year*.

    Args:
        start_year: First calendar year in the desired range (e.g., ``2009``).
        end_year:   Final calendar year in the desired range (e.g., ``2013``).

    Returns:
        The textual label (e.g., ``"2009 to 2013"``).
    """

    return find_period_label(start_year, end_year)


@_make_tool
def get_nol_amount_tool(period_label: str, jurisdiction: str = "federal") -> int:
    """Fetch the net operating loss (NOL) amount for a period / jurisdiction.

    Args:
        period_label: The period identifier (e.g., ``"2009 to 2013"``).
        jurisdiction: Tax jurisdiction code, default ``"federal"``.

    Returns:
        NOL amount **in thousands of U.S. dollars**.
    """

    return get_nol_amount(period_label, jurisdiction)


@_make_tool
def calculate_percentage_tool(part: int, whole: int, ndigits: int = 2) -> str:
    """Convert a ratio to a percentage string formatted with *ndigits* decimals.

    Args:
        part:   Numerator of the ratio.
        whole:  Denominator of the ratio (must be non-zero).
        ndigits: Number of decimal places to include (default ``2``).

    Returns:
        A string such as ``"12.34%"``.
    """

    return calculate_percentage(part, whole, ndigits)

###############################################################################
# Supplementary / distraction tools – not required for the optimal solution
###############################################################################


@_make_tool
def list_supported_jurisdictions_tool() -> List[str]:
    """List every jurisdiction code present in the synthetic dataset.

    Args:
    Returns:
        A list such as ``["federal", "international", "state"]``.
    """

    return list_supported_jurisdictions()


@_make_tool
def get_total_nol_for_jurisdiction_tool(
    jurisdiction: str, in_scope_only: bool = True
) -> int:
    """Aggregate NOL amounts for *jurisdiction* across periods.

    Args:
        jurisdiction: Jurisdiction code to aggregate (e.g., ``"federal"``).
        in_scope_only: If ``True`` (default) limit the sum to periods flagged
            in-scope; otherwise include *all* periods.

    Returns:
        Total NOL **in thousands of U.S. dollars**.
    """

    return get_total_nol_for_jurisdiction(jurisdiction, in_scope_only)


@_make_tool
def get_tax_policy_changes_tool(
    jurisdiction: str, since: str = "2000-01-01"
) -> List[Dict[str, str]]:
    """Retrieve tax-policy changes for a jurisdiction.

    Args:
        jurisdiction: Jurisdiction code to query (e.g., ``"federal"``).
        since: ISO-8601 date string (``YYYY-MM-DD``). Only changes on/after
            this date are returned. Default ``"2000-01-01"``.

    Returns:
        A list of dictionaries. Each entry contains:
            • ``eff_date`` – Effective date of the change (ISO-8601).
            • ``narrative`` – Human-readable description of the change.
    """

    return get_tax_policy_changes(jurisdiction, since)


@_make_tool
def describe_jurisdiction_tool(jurisdiction: str) -> str:
    """Return a short description of a jurisdiction code.

    Args:
        jurisdiction: Jurisdiction code (e.g., ``"state"``).

    Returns:
        Descriptive string for the supplied jurisdiction.
    """

    return describe_jurisdiction(jurisdiction)

###############################################################################
# Public list consumed by ``agent_runner.py``
###############################################################################

TOOLS = [
    list_in_scope_period_labels_tool,
    find_period_label_tool,
    get_nol_amount_tool,
    calculate_percentage_tool,
    list_supported_jurisdictions_tool,
    get_total_nol_for_jurisdiction_tool,
    get_tax_policy_changes_tool,
    describe_jurisdiction_tool,
]
