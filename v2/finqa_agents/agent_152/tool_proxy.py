from __future__ import annotations

"""tool_proxy.py – wraps the helpers from *tools_augmented.py* with
smolagents’ `@tool` decorator and exposes them via the public ``TOOLS`` list
that is imported by *agent_runner.py*.

Every wrapper below contains a fully-specified docstring – *including* an
"Args" section that documents **every** parameter – because the smolagents
library validates that each argument appears in the docstring when creating
its JSON schema.  Missing descriptions would raise a
`DocstringParsingException` (as seen in the traceback).
"""

from typing import List

from smolagents.tools import tool as _make_tool  # decorator to create Tool objects

# ---------------------------------------------------------------------------
# Business-logic helpers that access the SQLite database
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_plan_id_by_code,
    list_all_plan_codes,
    list_available_metrics,
    get_metric_amount,
    get_average_assets,
    get_total_contributions,
)

###############################################################################
# One thin wrapper per helper – **each with a complete docstring**
###############################################################################


@_make_tool
def get_plan_id_by_code_tool(plan_code: str) -> int:  # noqa: D401
    """Return the internal numeric *plan_id* for a retirement plan.

    Args:
        plan_code: Public short code of the plan (e.g. "MRRP", "SSP").

    Returns:
        The internal ``plan_id`` that corresponds to ``plan_code``.
    """

    return get_plan_id_by_code(plan_code)


@_make_tool
def list_all_plan_codes_tool() -> List[str]:  # noqa: D401
    """List every retirement-plan code stored in the database.

    Args:
        None

    Returns:
        A sorted list of plan codes such as ``["DCP", "MRRP", "SSP"]``.
    """

    return list_all_plan_codes()


@_make_tool
def list_available_metrics_tool(plan_id: int, year: int) -> List[str]:  # noqa: D401
    """Return the metric names available for a given plan and year.

    Args:
        plan_id: Internal identifier of the plan (obtained via
            :pyfunc:`get_plan_id_by_code_tool`).
        year: Calendar year, for example ``2012``.

    Returns:
        A list of metric strings such as ``["assets", "obligation"]``.
    """

    return list_available_metrics(plan_id, year)


@_make_tool
def get_metric_amount_tool(plan_id: int, year: int, metric: str) -> float:  # noqa: D401
    """Return the numeric amount (in millions USD) for a specific metric.

    Args:
        plan_id: Internal identifier of the plan.
        year: Calendar year (e.g. ``2012``).
        metric: Name of the metric (case-insensitive), e.g. ``"assets"`` or
            ``"obligation"``.

    Returns:
        The requested amount expressed in *millions* of USD.
    """

    return get_metric_amount(plan_id, year, metric)


@_make_tool
def get_average_assets_tool(plan_id: int, start_year: int, end_year: int) -> float:  # noqa: D401
    """Compute the average yearly *assets* between two years.

    Args:
        plan_id: Internal identifier of the plan.
        start_year: First year of the interval (inclusive).
        end_year: Last year of the interval (inclusive).

    Returns:
        The average value of the "assets" metric over the specified period
        (in millions of USD).  If no rows exist, ``0.0`` is returned.
    """

    return get_average_assets(plan_id, start_year, end_year)


@_make_tool
def get_total_contributions_tool(plan_id: int, start_year: int, end_year: int) -> float:  # noqa: D401
    """Sum the *contributions* metric over a period of years.

    Args:
        plan_id: Internal identifier of the plan.
        start_year: First year of the interval (inclusive).
        end_year: Last year of the interval (inclusive).

    Returns:
        The total contributions (in millions USD) recorded for the plan
        between ``start_year`` and ``end_year``.
    """

    return get_total_contributions(plan_id, start_year, end_year)

# ---------------------------------------------------------------------------
# Public list consumed by *agent_runner.py*
# ---------------------------------------------------------------------------

TOOLS = [
    get_plan_id_by_code_tool,
    list_all_plan_codes_tool,
    list_available_metrics_tool,
    get_metric_amount_tool,
    get_average_assets_tool,
    get_total_contributions_tool,
]