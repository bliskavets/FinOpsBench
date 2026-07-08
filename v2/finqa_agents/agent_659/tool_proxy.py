from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~
Expose the finance-domain helper functions located in *tools_augmented.py*
as *smolagents*-compatible tools.

Requirements imposed by agent_runner.py / smolagents:
1.  All exported callables must already be decorated with
    ``@smolagents.tools.tool``.
2.  Each wrapper needs *fully-specified* type hints and a **complete
    docstring** that lists *every* argument and the return value – the
    smolagents JSON-schema generator is very strict.
3.  agent_runner.py expects a module-level list named ``TOOLS`` that contains
    every wrapped function.

We additionally make sure that the underlying SQLite database is freshly
(re)built on import so that the helpers talk to a schema that is guaranteed to
be up-to-date.  Because the connection object inside *tools_augmented* is
memoised via ``functools.lru_cache``, we clear that cache right after the
rebuild so that subsequent calls obtain a brand-new connection.
"""

from pathlib import Path
from typing import Dict, List, Optional  # noqa: F401 – used in type hints
import subprocess
import sys

# ---------------------------------------------------------------------------
# Step 1 – Rebuild the synthetic SQLite database *before* importing helpers
# ---------------------------------------------------------------------------
_DB_PATH = "synthetic_finance.db"
_generator_script = Path(__file__).with_name("synthetic_db_generator_augmented.py")

# Force-rebuild every import to avoid stale files / schema drift.
subprocess.run([sys.executable, str(_generator_script), "--output", _DB_PATH], check=True)

# ---------------------------------------------------------------------------
# Step 2 – Now the DB exists; import the actual logic layer
# ---------------------------------------------------------------------------
from tools_augmented import (  # noqa: E402  pylint: disable=wrong-import-position
    list_all_entities,
    list_report_dates,
    get_peer_group_name_for,
    get_cumulative_value_on_date,
    get_entity_return_series,
    calc_percent_change_for_period,
    difference_between_returns,
    get_entities_by_category,
    average_return_for_category,
    _get_conn,  # in order to clear the cached connection
)

# Discard any cached (out-of-date) SQLite connection held by tools_augmented
_get_conn.cache_clear()  # type: ignore[attr-defined]

# ---------------------------------------------------------------------------
# Step 3 – Wrap each helper with the smolagents @tool decorator
# ---------------------------------------------------------------------------
from smolagents.tools import tool as _make_tool


@_make_tool
def list_all_entities_tool() -> List[str]:
    """Return the names of every entity tracked in the synthetic database.

    Args:
        None
    Returns:
        List[str]: A list containing the *lower-case* names of all entities.
    """

    return list_all_entities()


@_make_tool
def list_report_dates_tool() -> List[str]:
    """Return every fiscal year-end date stored in the database.

    Args:
        None
    Returns:
        List[str]: Dates in ISO format (YYYY-MM-DD) ordered ascending.
    """

    return list_report_dates()


@_make_tool
def get_peer_group_name_for_tool(entity_name: str) -> str:
    """Return the *peer-group* name that is linked to a company.

    Args:
        entity_name (str): The company / entity whose peer group you want
            (case-insensitive).
    Returns:
        str: The peer-group entity name associated with ``entity_name``.
    """

    return get_peer_group_name_for(entity_name)


@_make_tool
def get_cumulative_value_on_date_tool(entity_name: str, report_date: str) -> float:
    """Retrieve a company’s cumulative-return dollar value on a given date.

    Args:
        entity_name (str): Company / entity name (case-insensitive).
        report_date (str): Fiscal year-end date in ISO format (YYYY-MM-DD).
    Returns:
        float: Cumulative-return amount expressed in dollars.
    """

    return get_cumulative_value_on_date(entity_name, report_date)


@_make_tool
def get_entity_return_series_tool(entity_name: str) -> Dict[str, float]:
    """Return the full time-series of cumulative-return values for an entity.

    Args:
        entity_name (str): Company / entity name (case-insensitive).
    Returns:
        Dict[str, float]: Mapping ``{date_str → dollar_value}`` covering all
        stored report dates.
    """

    return get_entity_return_series(entity_name)


@_make_tool
def calc_percent_change_for_period_tool(start_value: float, end_value: float) -> int:
    """Compute the rounded integer percent change between two monetary values.

    Args:
        start_value (float): Value at the *beginning* of the period.
        end_value   (float): Value at the *end* of the period.
    Returns:
        int: Whole-number percentage change.  A negative sign indicates a
        decline; positive means an increase.
    """

    return calc_percent_change_for_period(start_value, end_value)


@_make_tool
def difference_between_returns_tool(return_a: int, return_b: int) -> int:
    """Subtract one percentage return from another.

    Args:
        return_a (int): The first (minuend) percentage value.
        return_b (int): The second (subtrahend) percentage value that will be
            *subtracted* from ``return_a``.
    Returns:
        int: The arithmetic difference ``return_a − return_b``.
    """

    return difference_between_returns(return_a, return_b)


# -------------------------- supplementary / distractor --------------------------


@_make_tool
def get_entities_by_category_tool(category: str) -> List[str]:
    """List every entity that belongs to a given *category* label.

    Args:
        category (str): Category name (e.g., "automotive").  Case-insensitive.
    Returns:
        List[str]: Entity names falling under the supplied category.  The list
        may be empty if no matches are found.
    """

    return get_entities_by_category(category)


@_make_tool
def average_return_for_category_tool(category: str, start_date: str, end_date: str) -> float:
    """Compute the average percent change for a category across a date range.

    Args:
        category (str): Category label (case-insensitive).
        start_date (str): Starting date in ISO format (YYYY-MM-DD).
        end_date   (str): Ending date in ISO format (YYYY-MM-DD).
    Returns:
        float: Average percentage return rounded to one decimal place.
    """

    return average_return_for_category(category, start_date, end_date)


# ---------------------------------------------------------------------------
# Step 4 – Public export consumed by agent_runner.py
# ---------------------------------------------------------------------------
TOOLS = [
    list_all_entities_tool,
    list_report_dates_tool,
    get_peer_group_name_for_tool,
    get_cumulative_value_on_date_tool,
    get_entity_return_series_tool,
    calc_percent_change_for_period_tool,
    difference_between_returns_tool,
    get_entities_by_category_tool,
    average_return_for_category_tool,
]
