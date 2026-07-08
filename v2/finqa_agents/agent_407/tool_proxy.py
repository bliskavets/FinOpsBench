from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose the helper functions from *tools_augmented.py* as fully-speced
`smolagents` tools so that *agent_runner.py* can simply do

    from tool_proxy import TOOLS

and obtain a list of `Tool` objects (or plain callables in offline mode).

The *smolagents* package enforces a rather strict Google-style docstring
format when converting Python functions to JSON-schema definitions.  Every
parameter **must** be documented under an "Args:" section and the return
value under a "Returns:" section; otherwise an exception is raised at import
time.  The docstrings below therefore list *all* arguments explicitly.
"""

from typing import Any, Dict, List, Optional

# ---------------------------------------------------------------------------
# Low-level helpers that talk to the SQLite database
# ---------------------------------------------------------------------------
from tools_augmented import (
    search_benefit_plan,
    get_expected_payment_for_plan_id,
    compute_payment_change,
    get_average_investment_return,  # distractor
    get_salary_growth_rate,          # distractor
)

# ---------------------------------------------------------------------------
# Try to import the real smolagents decorator; fall back to a no-op version
# so that the module remains importable even when smolagents is absent.
# ---------------------------------------------------------------------------
try:
    from smolagents.tools import tool as _make_tool  # type: ignore
except Exception:  # pragma: no cover – offline / CI environments

    def _make_tool(func: Any | None = None, **_: Any):  # type: ignore
        """Fallback decorator that just returns the original function."""

        def _decorator(f):  # type: ignore
            return f

        # Supports both @_make_tool and @_make_tool(...)
        return _decorator if func is None else func

# =============================================================================
# Tool wrappers – these are what the LLM will be able to invoke
# =============================================================================


@_make_tool
def search_benefit_plan_tool(search_term: str) -> List[Dict[str, str]]:  # noqa: D401
    """Search benefit plans whose name contains *search_term*.

    Args:
        search_term (str): Case-insensitive substring to look for inside
            the *plan_name* column of the `benefit_plans` table.

    Returns:
        List[Dict[str, str]]: Each element is a dictionary with keys
            ``plan_id`` (int) and ``plan_name`` (str) representing the
            matching rows.
    """

    return search_benefit_plan(search_term)


@_make_tool
def get_expected_payment_for_plan_id_tool(plan_id: int, year: int) -> Optional[int]:
    """Return the expected benefit payment for a given *plan_id* and *year*.

    Args:
        plan_id (int): Primary key of the benefit plan, as returned by
            :pyfunc:`search_benefit_plan_tool`.
        year (int): Four-digit fiscal year (e.g. 2016).

    Returns:
        Optional[int]: The expected payment amount (in **millions** of USD)
            if the record exists, otherwise ``None``.
    """

    return get_expected_payment_for_plan_id(plan_id, year)


@_make_tool
def compute_payment_change_tool(plan_id: int, start_year: int, end_year: int) -> Optional[int]:
    """Compute the change in expected payments between two years.

    The value returned is ``amount_end_year − amount_start_year``.

    Args:
        plan_id (int): Primary key of the benefit plan.
        start_year (int): Base fiscal year (the *minuend*).
        end_year (int): Comparison fiscal year (the *subtrahend*).

    Returns:
        Optional[int]: Difference (in millions) between *end_year* and
            *start_year* amounts, or ``None`` if data for either year is
            missing.
    """

    return compute_payment_change(plan_id, start_year, end_year)


# ---------------------------------------------------------------------------
# Extra / distraction tools – not required for the optimal chain of thought
# ---------------------------------------------------------------------------

@_make_tool
def get_average_investment_return_tool(plan_name: str, start_year: int, end_year: int) -> Optional[float]:
    """Return the average investment return (%) for *plan_name* over a period.

    Args:
        plan_name (str): **Exact** benefit-plan name (case insensitive).
        start_year (int): First fiscal year of the interval (inclusive).
        end_year (int): Last fiscal year of the interval (inclusive).

    Returns:
        Optional[float]: Average return percentage over the given period,
            or ``None`` if no rows are found.
    """

    return get_average_investment_return(plan_name, start_year, end_year)


@_make_tool
def get_salary_growth_rate_tool(year: int) -> Optional[float]:
    """Retrieve the company-wide salary-growth assumption for *year*.

    Args:
        year (int): Fiscal year for which the growth assumption is wanted.

    Returns:
        Optional[float]: Growth rate expressed as a decimal fraction (e.g.
            ``0.0275`` for 2.75 %), or ``None`` if the year is not present
            in the database.
    """

    return get_salary_growth_rate(year)


# ---------------------------------------------------------------------------
# Public registry consumed by *agent_runner.py*
# ---------------------------------------------------------------------------
TOOLS = [
    search_benefit_plan_tool,
    get_expected_payment_for_plan_id_tool,
    compute_payment_change_tool,
    get_average_investment_return_tool,  # distractor
    get_salary_growth_rate_tool,         # distractor
]
