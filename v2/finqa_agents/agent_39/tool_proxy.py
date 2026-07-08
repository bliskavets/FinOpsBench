from __future__ import annotations

"""tool_proxy.py – Wrap every helper in tools_augmented.py with
smolagents' `@tool` decorator so that `agent_runner.py` can simply import the
list `TOOLS`.

⚠️  IMPORTANT:  The *smolagents* library is strict about docstrings – every
argument appearing in the function signature **must** be documented in an
`Args:` section (and a `Returns:` section is strongly recommended).  If the
parser cannot find these sections it raises a `DocstringParsingException` at
import-time.  Hence, each wrapper below includes fully-fledged Google-style
(docstring-parser-compatible) documentation.
"""

from typing import List

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Underlying business logic lives in tools_augmented.py.  Re-export each
# helper as a *smolagents* tool so the LLM can invoke it.
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_metric_id,
    get_opening_balance,
    list_adjustments,
    total_adjustments,
    compute_closing_balance,
    calc_percentage_change,
    random_metric_year_close,
)

###############################################################################
# CORE TOOLS – required to solve the goodwill %-change question
###############################################################################


@_make_tool
def get_metric_id_tool(metric_name: str) -> int:  # noqa: D401
    """Return the *internal* id associated with a metric name.

    Args:
        metric_name: The human-readable metric name (case-insensitive), e.g.
            "goodwill".

    Returns:
        The primary-key `metric_id` used inside the database.
    """

    return get_metric_id(metric_name)


@_make_tool
def get_opening_balance_tool(metric_name: str, fiscal_year: int) -> int:  # noqa: D401
    """Fetch the opening (beginning-of-year) balance for a metric.

    Args:
        metric_name: Metric whose opening balance is required.
        fiscal_year: Four-digit fiscal year, for example `2015`.

    Returns:
        Opening balance expressed in **whole US dollars**.
    """

    return get_opening_balance(metric_name, fiscal_year)


@_make_tool
def list_adjustments_tool(metric_name: str, fiscal_year: int) -> List[int]:  # noqa: D401
    """List *all* individual adjustment amounts recorded during a year.

    Args:
        metric_name: The metric of interest, e.g. "goodwill".
        fiscal_year: Fiscal year for which adjustments should be listed.

    Returns:
        A list of signed integers – each element is one adjustment amount
        (positive or negative, expressed in whole US dollars).
    """

    return list_adjustments(metric_name, fiscal_year)


@_make_tool
def total_adjustments_tool(metric_name: str, fiscal_year: int) -> int:  # noqa: D401
    """Return the *net* sum of adjustment amounts for a metric/year.

    Args:
        metric_name: Metric whose adjustments are being aggregated.
        fiscal_year: Fiscal year of interest.

    Returns:
        Signed integer – total of all adjustments for the specified metric and
        year (whole US dollars).
    """

    return total_adjustments(metric_name, fiscal_year)


@_make_tool
def compute_closing_balance_tool(metric_name: str, fiscal_year: int) -> int:  # noqa: D401
    """Compute closing balance using the definition *opening + adjustments*.

    Args:
        metric_name: Metric name, such as "goodwill".
        fiscal_year: Fiscal year whose closing balance is required.

    Returns:
        Closing balance in whole US dollars.
    """

    return compute_closing_balance(metric_name, fiscal_year)


@_make_tool
def calc_percentage_change_tool(old_value: float, new_value: float) -> float:  # noqa: D401
    """Calculate percentage change from *old_value* to *new_value*.

    Args:
        old_value: Baseline value (denominator of the percentage change).
        new_value: New or current value.

    Returns:
        Percentage change expressed as a floating-point number.  Positive for
        an increase, negative for a decrease.
    """

    return calc_percentage_change(old_value, new_value)

###############################################################################
# DISTRACTOR / NOISE TOOL – not required for the optimal plan
###############################################################################


@_make_tool
def random_metric_year_close_tool(fiscal_year: int) -> int:  # noqa: D401
    """Return the closing balance of a *random* non-goodwill metric.

    This tool is intentionally provided as a distraction; it is *not* needed
    to answer the primary question.

    Args:
        fiscal_year: Target fiscal year.

    Returns:
        Closing balance (whole US dollars) of a randomly selected metric that
        is **not** "goodwill".
    """

    return random_metric_year_close(fiscal_year)

# ---------------------------------------------------------------------------
# Public list expected by agent_runner.py
# ---------------------------------------------------------------------------
TOOLS = [
    get_metric_id_tool,
    get_opening_balance_tool,
    list_adjustments_tool,
    total_adjustments_tool,
    compute_closing_balance_tool,
    calc_percentage_change_tool,
    random_metric_year_close_tool,
]
