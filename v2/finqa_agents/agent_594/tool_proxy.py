from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose the augmented-finance helpers from ``tools_augmented.py`` as *smolagents*
Tool objects so that ``agent_runner.py`` can import them via the global
``TOOLS`` list.

The file also guarantees that the backing SQLite file exists by invoking the
DB-generator once at import time.  This avoids runtime failures when the LLM
calls any data-access tool.
"""

from typing import Dict, List

# ---------------------------------------------------------------------------
# Ensure the synthetic SQLite database exists BEFORE any tool runs.
# ---------------------------------------------------------------------------
from synthetic_db_generator_augmented import main as _generate_db

_DB_PATH = "synthetic_finance.db"
_generate_db(_DB_PATH)  # (re)create every import – deterministic & idempotent

# ---------------------------------------------------------------------------
# Core business-logic functions (unwrapped) imported from tools_augmented.py
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_metrics,
    list_metric_aliases,
    resolve_metric_name,
    get_metric_id,
    get_year_id,
    get_business_unit_id,
    fetch_amount,
    calculate_percentage_growth,
    get_amount_for_metric,
    random_metric_sample,
)

# smolagents decorator that converts a plain Python function into a
# serialisable Tool object understood by the framework.
from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Thin wrappers – only purpose is to surface proper docstrings & typing so
# that smolagents can auto-generate JSON schemas.
# ---------------------------------------------------------------------------

@_make_tool
def list_all_metrics_tool() -> List[str]:
    """Return every canonical financial metric name.

    Returns:
        A list of metric names present in the warehouse.
    """
    return list_all_metrics()


@_make_tool
def list_metric_aliases_tool() -> Dict[str, str]:
    """Map each alias to its canonical metric name.

    Returns:
        A mapping where the *key* is an alias string and the *value* is the
        corresponding canonical metric name.
    """
    return list_metric_aliases()


@_make_tool
def resolve_metric_name_tool(name_or_alias: str) -> str:
    """Resolve an input string (name or alias) to the canonical metric name.

    Args:
        name_or_alias: Canonical metric name *or* known alias (case-insensitive).
    Returns:
        The canonical metric name.
    """
    return resolve_metric_name(name_or_alias)


@_make_tool
def get_metric_id_tool(name_or_alias: str) -> int:
    """Return internal ``metric_id`` for a metric.

    Args:
        name_or_alias: Metric name or alias.
    Returns:
        Integer primary-key ``metric_id``.
    """
    return get_metric_id(name_or_alias)


@_make_tool
def get_year_id_tool(year: int) -> int:
    """Translate a calendar year to internal ``year_id``.

    Args:
        year: Calendar year (e.g., 2014).
    Returns:
        Integer primary-key ``year_id``.
    """
    return get_year_id(year)


@_make_tool
def get_business_unit_id_tool(business_unit: str = "consolidated") -> int:
    """Return the internal ``bu_id`` for a business unit.

    Args:
        business_unit: Human-readable business-unit name. Defaults to
            "consolidated".
    Returns:
        Integer primary-key ``bu_id``.
    """
    return get_business_unit_id(business_unit)


@_make_tool
def fetch_amount_tool(metric_id: int, year_id: int, bu_id: int) -> int:
    """Retrieve the numeric amount for a (metric, year, BU) tuple.

    Args:
        metric_id: Metric primary-key ID.
        year_id: Year primary-key ID.
        bu_id: Business-unit primary-key ID.
    Returns:
        Financial amount as an integer.
    """
    return fetch_amount(metric_id, year_id, bu_id)


@_make_tool
def calculate_percentage_growth_tool(previous_amount: int, current_amount: int) -> str:
    """Compute growth as a whole-number percent string.

    Args:
        previous_amount: Earlier period amount (denominator).
        current_amount: Later period amount (numerator).
    Returns:
        Growth expressed like "109%" (rounded).
    """
    return calculate_percentage_growth(previous_amount, current_amount)


@_make_tool
def get_amount_for_metric_tool(
    name_or_alias: str, year: int, business_unit: str = "consolidated"
) -> int:
    """Convenience wrapper that resolves IDs internally and fetches the amount.

    Args:
        name_or_alias: Metric name or alias.
        year: Fiscal year.
        business_unit: Business-unit name. Defaults to "consolidated".
    Returns:
        Numeric amount associated with (*metric*, *year*, *BU*).
    """
    return get_amount_for_metric(name_or_alias, year, business_unit)


@_make_tool
def random_metric_sample_tool(n: int = 5) -> List[str]:
    """Return *n* random metric names (purely a distractor).

    Args:
        n: Number of random metric names to return. Defaults to 5.
    Returns:
        List of randomly chosen metric names.
    """
    return random_metric_sample(n)


# ---------------------------------------------------------------------------
# Public catalogue consumed by ``agent_runner.py``
# ---------------------------------------------------------------------------
TOOLS = [
    list_all_metrics_tool,
    list_metric_aliases_tool,
    resolve_metric_name_tool,
    get_metric_id_tool,
    get_year_id_tool,
    get_business_unit_id_tool,
    fetch_amount_tool,
    calculate_percentage_growth_tool,
    get_amount_for_metric_tool,
    random_metric_sample_tool,
]
