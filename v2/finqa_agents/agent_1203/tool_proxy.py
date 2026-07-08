from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose the finance-domain helper functions contained in *tools_augmented.py*
through the `@tool` decorator supplied by the **smolagents** library so that
`agent_runner.py` can simply import a list named ``TOOLS`` and pass it to the
LLM agent.

No business logic lives here – we merely wrap the underlying Python callables
and supply fully-specified docstrings so that *smolagents* can auto-generate a
JSON schema for each tool.
"""

from typing import List, Optional

from smolagents.tools import tool as _make_tool  # provided by the runtime

# ---------------------------------------------------------------------------
# Import the raw helper functions that actually interact with the SQLite DB
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_obligations,
    get_available_period_codes,
    get_obligation_period_amount,
    get_total_amount_for_obligation,
    calculate_percentage,
    find_obligations_by_keyword,
    get_random_distractor_amount,
)

###############################################################################
# 🛠  Wrap helpers with the @tool decorator – **docstrings must enumerate all
#     parameters** so that smolagents can build JSON schemas without error.
###############################################################################


@_make_tool
def list_all_obligations_tool() -> List[str]:
    """Return every obligation name stored in the contractual-obligations DB.

    Args:
        None

    Returns:
        list[str]: Alphabetically-sorted obligation names (core and distractor).
    """

    return list_all_obligations()


@_make_tool
def get_available_period_codes_tool() -> List[str]:
    """Return the list of disclosure-period codes present in the database.

    Args:
        None

    Returns:
        list[str]: Period codes such as ["LT1Y", "1_3Y", "4_5Y", "GT5Y", "TOTAL"].
    """

    return get_available_period_codes()


@_make_tool
def get_obligation_period_amount_tool(obligation_name: str, period_code: str) -> Optional[float]:
    """Return the amount (in millions) for *obligation_name* in *period_code*.

    Args:
        obligation_name (str): Obligation label (case-insensitive, exact match).
        period_code (str): Period code such as ``LT1Y`` or ``TOTAL``.

    Returns:
        float | None: Amount in millions, or ``None`` if the cell is blank.
    """

    return get_obligation_period_amount(obligation_name, period_code)


@_make_tool
def get_total_amount_for_obligation_tool(obligation_name: str) -> float:
    """Return the *TOTAL-period* amount recorded for an obligation.

    Args:
        obligation_name (str): Exact obligation name whose TOTAL amount is
            requested.

    Returns:
        float: Monetary amount in millions of USD.
    """

    return get_total_amount_for_obligation(obligation_name)


@_make_tool
def calculate_percentage_tool(part: float, whole: float, decimals: int = 2) -> float:
    """Compute *part* as a percentage of *whole*.

    Args:
        part (float): Numerator value.
        whole (float): Denominator value – must be non-zero.
        decimals (int, optional): Number of decimal places to round to. Defaults
            to ``2``.

    Returns:
        float: Percentage rounded to *decimals* places.
    """

    return calculate_percentage(part, whole, decimals)


@_make_tool
def find_obligations_by_keyword_tool(keyword: str) -> List[str]:
    """Return obligation names that contain *keyword* (case-insensitive).

    Args:
        keyword (str): Substring to search for within obligation names.

    Returns:
        list[str]: Matching obligation names.
    """

    return find_obligations_by_keyword(keyword)


@_make_tool
def get_random_distractor_amount_tool() -> float:
    """Return a random amount from an unrelated *distractor* obligation.

    Args:
        None

    Returns:
        float: A random distractor amount (in millions).
    """

    return get_random_distractor_amount()


# ---------------------------------------------------------------------------
# Public list consumed by *agent_runner.py*
# ---------------------------------------------------------------------------
TOOLS = [
    list_all_obligations_tool,
    get_available_period_codes_tool,
    get_obligation_period_amount_tool,
    get_total_amount_for_obligation_tool,
    calculate_percentage_tool,
    find_obligations_by_keyword_tool,
    get_random_distractor_amount_tool,
]
