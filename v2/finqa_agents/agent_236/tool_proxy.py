from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~
Expose the helper functions located in *tools_augmented.py* as fully-fledged
*smolagents* tools so that `agent_runner.py` can import and utilise them.

The wrapper pattern mirrors the one used inside *agent.py* but is kept in a
stand-alone module to make it easy for users to plug their own orchestration
logic (here: `agent_runner.py`) on top of the existing toolset without
modifying the original agent implementation.
"""

from typing import Dict, List

# ---------------------------------------------------------------------------
# 1️⃣  Import the underlying business-logic helpers (pure Python functions)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_available_fiscal_years,
    list_valuation_metric_names,
    get_metric_value_for_year,
    compute_max_metric_between_years,
    get_nol_balances_for_year,
    get_stock_comp_expense_for_plan,
)

# ---------------------------------------------------------------------------
# 2️⃣  Conditional import of the *smolagents* decorator so this file also
#     works in offline environments where the library is not present.
# ---------------------------------------------------------------------------
try:
    from smolagents.tools import tool as _make_tool  # type: ignore
except ImportError:  # pragma: no cover – allows import during local tests

    def _make_tool(fn):  # type: ignore
        """Fallback no-op decorator when *smolagents* is unavailable."""

        return fn

# ---------------------------------------------------------------------------
# 3️⃣  Wrap each helper with @_make_tool so the agent can call it.
# ---------------------------------------------------------------------------


@_make_tool
def list_available_fiscal_years_tool() -> List[int]:
    """Return every fiscal year present in the valuation-allowance dataset.

    Args:
    Returns:
        A list of fiscal years sorted in ascending order.
    """

    return list_available_fiscal_years()


@_make_tool
def list_valuation_metric_names_tool() -> List[str]:
    """Return all metric names that can be queried.

    Examples include "beginning balance", "ending balance", etc.

    Args:
    Returns:
        A list of metric names available in the database.
    """

    return list_valuation_metric_names()


@_make_tool
def get_metric_value_for_year_tool(year: int, metric_name: str) -> int:
    """Return the numeric value (in thousands of USD) of *metric_name* in *year*.

    Args:
        year: Fiscal year of interest (e.g., 2016).
        metric_name: Exact metric name, case-insensitive (e.g., "beginning balance").
    Returns:
        Amount stored in the database expressed in thousands of USD.
    """

    return get_metric_value_for_year(year, metric_name)


@_make_tool
def compute_max_metric_between_years_tool(
    start_year: int, end_year: int, metric_name: str
) -> int:
    """Return the highest value of *metric_name* observed between the two years (inclusive).

    Args:
        start_year: First fiscal year in the range.
        end_year: Last fiscal year in the range.
        metric_name: Name of the metric whose maximum is requested.
    Returns:
        Maximum amount (in thousands of USD) found in the interval.
    """

    return compute_max_metric_between_years(start_year, end_year, metric_name)


# ----------------------------- Distraction tools ----------------------------
@_make_tool
def get_nol_balances_for_year_tool(year: int) -> Dict[str, int]:
    """Return a mapping *jurisdiction → NOL balance* for the specified year.

    Although this information is **not** required to solve the valuation-allowance
    task, it is exposed here to create a realistic, noisy tool environment.

    Args:
        year: Fiscal year for which the Net Operating Loss balances are requested.
    Returns:
        A dictionary where each key is a jurisdiction (str) and each value is the
        corresponding NOL balance (int, thousands of USD).
    """

    return get_nol_balances_for_year(year)


@_make_tool
def get_stock_comp_expense_for_plan_tool(year: int, plan_name: str) -> int:
    """Return the stock-compensation expense for a specific plan & year.

    Args:
        year: Fiscal year of interest.
        plan_name: Compensation plan identifier (e.g., "RSU", "ESPP").
    Returns:
        Expense amount recorded in thousands of USD.
    """

    return get_stock_comp_expense_for_plan(year, plan_name)

# ---------------------------------------------------------------------------
# 4️⃣  Public list of tool objects consumed by *agent_runner.py*
# ---------------------------------------------------------------------------
TOOLS = [
    list_available_fiscal_years_tool,
    list_valuation_metric_names_tool,
    get_metric_value_for_year_tool,
    compute_max_metric_between_years_tool,
    get_nol_balances_for_year_tool,          # intentional distraction
    get_stock_comp_expense_for_plan_tool,    # intentional distraction
]
