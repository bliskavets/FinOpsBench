from __future__ import annotations

"""tool_proxy.py
=================
Expose the *augmented* finance-domain helpers as **smolagents-compatible** tools
so that they can be consumed by `agent_runner.py` (and any other user script).

Each helper from `tools_augmented.py` is wrapped with the
`@smolagents.tools.tool` decorator which injects the JSON-schema metadata that
smolagents needs at runtime.  The wrappers do **not** add any extra logic –
they merely forward the call – therefore the numerical behaviour is identical
to the original helpers.
"""

from typing import List, Tuple

# ---------------------------------------------------------------------------
#  Underlying domain helpers
# ---------------------------------------------------------------------------
from tools_augmented import (
    lookup_category_code,
    fetch_quarterly_interest_expense,
    sum_amounts_thousand,
    convert_thousand_to_million,
    compute_percent_increase,
    get_random_operating_expense_sample,
    list_available_categories,
)

# ---------------------------------------------------------------------------
#  smolagents decorator for tool-registration
# ---------------------------------------------------------------------------
from smolagents.tools import tool as _make_tool  # renamed for brevity

# ---------------------------------------------------------------------------
#  1️⃣  Primary toolkit – required for the optimal reasoning path
# ---------------------------------------------------------------------------


@_make_tool
def lookup_category_code_tool(description: str) -> str:
    """Map a plain-English expense-category *description* to its internal code.

    Args:
        description: Human-readable identifier such as "continuing_operations".

    Returns:
        The compact category code used inside the database (e.g. "CO").
    """
    return lookup_category_code(description)


@_make_tool
def fetch_quarterly_interest_expense_tool(year: int, category_code: str) -> List[float]:
    """Retrieve the four quarterly interest-expense figures (thousands USD).

    Args:
        year: Fiscal year (e.g. 2012).
        category_code: Code obtained via `lookup_category_code_tool` (e.g. "CO").

    Returns:
        A list of four floats ordered Q1→Q4, each in *thousands* of USD.
    """
    return fetch_quarterly_interest_expense(year, category_code)


@_make_tool
def sum_amounts_thousand_tool(amounts: List[float]) -> float:
    """Sum monetary amounts expressed in thousands of USD.

    Args:
        amounts: List of values (thousands USD).

    Returns:
        The aggregated amount (thousands USD).
    """
    return sum_amounts_thousand(amounts)


@_make_tool
def convert_thousand_to_million_tool(amount_thousand: float) -> float:
    """Convert *thousands* USD to *millions* USD.

    Args:
        amount_thousand: Monetary value in thousands of USD.

    Returns:
        Same amount expressed in millions of USD.
    """
    return convert_thousand_to_million(amount_thousand)


@_make_tool
def compute_percent_increase_tool(old_value: float, new_value: float) -> float:
    """Compute percent increase from *old_value* to *new_value*.

    Args:
        old_value: Base figure.
        new_value: Comparative figure.

    Returns:
        Percentage change computed as `(new-old)/old*100`.
    """
    return compute_percent_increase(old_value, new_value)

# ---------------------------------------------------------------------------
#  2️⃣  Distractor / supplementary tools – not needed for the shortest path
# ---------------------------------------------------------------------------


@_make_tool
def get_random_operating_expense_sample_tool(year: int, quarter: int) -> float:
    """Return a (distractor) operating-expense value for the given period.

    Args:
        year: Fiscal year.
        quarter: Quarter index (1-4).

    Returns:
        Operating expense in thousands of USD.
    """
    return get_random_operating_expense_sample(year, quarter)


@_make_tool
def list_available_categories_tool() -> List[Tuple[str, str]]:
    """List all expense categories present in the database.

    Returns:
        A list of `(category_code, description)` tuples.
    """
    return list_available_categories()

# ---------------------------------------------------------------------------
#  3️⃣  Public export that `agent_runner.py` expects
# ---------------------------------------------------------------------------

TOOLS = [
    lookup_category_code_tool,
    fetch_quarterly_interest_expense_tool,
    sum_amounts_thousand_tool,
    convert_thousand_to_million_tool,
    compute_percent_increase_tool,
    # distractors
    get_random_operating_expense_sample_tool,
    list_available_categories_tool,
]
