from __future__ import annotations

"""tool_proxy.py
--------------------------------------------------------------------
This module exposes a *TOOLS* list that the outside `agent_runner.py` script
expects to import.  Each element in that list is a function wrapped by
HuggingFace *smolagents* `@tool` decorator so that the LLM can call it while
reasoning.  The actual business logic lives in `tools_augmented.py`; this file
simply provides the thin wrapper layer required by *smolagents*.
"""

from typing import List, Dict, Any

from tools_augmented import (
    list_share_classes_by_company,
    get_dividend_billions,
    sum_list,
    get_share_count,
    list_corporate_actions,
    convert_usd_to,
)

# ---------------------------------------------------------------------------
# smolagents decorator ------------------------------------------------------
# ---------------------------------------------------------------------------

from smolagents.tools import tool as _make_tool

###############################################################################
# Core tools (essential for solving the target dividend question)            #
###############################################################################

@_make_tool
def list_share_classes_by_company_tool(company_name: str) -> List[str]:
    """Return the names of every share class for *company_name*.

    Args:
        company_name: Exact (case-insensitive) company name, e.g. "Visa Inc.".

    Returns:
        A list of share-class names that belong to the specified company.
    """

    return list_share_classes_by_company(company_name)


@_make_tool
def get_dividend_billions_tool(class_series: str, fiscal_year: int) -> float:
    """Return the dividend paid (already expressed in *billions* USD).

    Args:
        class_series: Human-readable share-class name (e.g. "Class C Series II").
        fiscal_year: Four-digit fiscal year, e.g. 2008.

    Returns:
        Dividend amount in billions of USD; 0.0 if none was declared.
    """

    return get_dividend_billions(class_series, fiscal_year)


@_make_tool
def sum_list_tool(numbers: List[float]) -> float:
    """Return the arithmetic sum of *numbers*.

    Args:
        numbers: A list of numeric values.

    Returns:
        Sum of the input list as a float.
    """

    return sum_list(numbers)

###############################################################################
# Additional / distraction tools                                             #
###############################################################################

@_make_tool
def get_share_count_tool(class_series: str, fiscal_year: int) -> int:
    """Return the number of outstanding shares for a class in a year.

    Args:
        class_series: Share-class name.
        fiscal_year: Four-digit fiscal year.

    Returns:
        Integer share count (primarily a distractor for the main task).
    """

    return get_share_count(class_series, fiscal_year)


@_make_tool
def list_corporate_actions_tool(class_series: str) -> List[Dict[str, Any]]:
    """List recent corporate actions (splits, buybacks, etc.).

    Args:
        class_series: Share-class name.

    Returns:
        Chronologically ordered list of corporate-action dictionaries.
    """

    return list_corporate_actions(class_series)


@_make_tool
def convert_usd_to_tool(currency_code: str, amount_usd: float) -> float:
    """Convert a USD amount into another currency using stored FX rates.

    Args:
        currency_code: 3-letter ISO code (e.g. "EUR").
        amount_usd: Amount in US dollars.

    Returns:
        Equivalent value in the target currency.
    """

    return convert_usd_to(currency_code, amount_usd)

# ---------------------------------------------------------------------------
# TOOLS list expected by agent_runner.py ------------------------------------
# ---------------------------------------------------------------------------

TOOLS = [
    list_share_classes_by_company_tool,
    get_dividend_billions_tool,
    sum_list_tool,
    # distractors
    get_share_count_tool,
    list_corporate_actions_tool,
    convert_usd_to_tool,
]
