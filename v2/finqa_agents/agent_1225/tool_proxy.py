from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
Expose the domain-level helper functions defined in *tools_augmented.py* as
*smolagents* Tool objects so that **agent_runner.py** (or any other user code)
can simply import the list named ``TOOLS`` and run an LLM agent that is able to
call them.

For robustness, every wrapper makes sure the augmented SQLite database exists
and contains the expected rows before delegating to the real implementation.
All docstrings follow the Google-style convention expected by *smolagents* so
that the library can auto-generate the JSON schema for each tool.
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
"""
from pathlib import Path
from typing import List, Optional

from smolagents.tools import tool as _make_tool  # type: ignore

# ---------------------------------------------------------------------------
# Domain-level helpers (actual business logic lives here)
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_entity_id,
    list_available_metrics,
    list_years_for_entity_metric,
    get_metric_value,
    compute_ratio,
    round_to_two_decimals,
    get_dividend_yield,
    get_random_peer_group_members,
)

# DB-generation utility that can (re)create the database on-demand
from synthetic_db_generator_augmented import create_augmented_db

###############################################################################
# Internal safeguard – make sure the SQLite DB is present & populated
###############################################################################

DB_PATH = Path(__file__).resolve().parent / "synthetic_finance.db"


def _ensure_database_ready() -> None:
    """Create or rebuild the augmented synthetic DB if necessary.

    The function is idempotent and cheap to call, therefore it is invoked at
    the start of every DB-accessing tool.
    """
    # If the file is missing outright, (re)generate it.
    if not DB_PATH.exists():
        create_augmented_db(DB_PATH)
        return

    # Otherwise verify that the two critical entities are present; if not, rebuild
    try:
        _ = get_entity_id("CME Group Inc.")
        _ = get_entity_id("S&P 500")
    except Exception:
        create_augmented_db(DB_PATH)

###############################################################################
# PUBLIC — smolagents Tool wrappers
###############################################################################


@_make_tool
def get_entity_id_tool(entity_name: str) -> int:
    """Return the internal *entity_id* corresponding to **entity_name**.

    Args:
        entity_name: Human-readable entity name, e.g. "CME Group Inc." or
            "S&P 500" (case-insensitive).

    Returns:
        Integer identifier used internally by the SQLite database.
    """
    _ensure_database_ready()
    return get_entity_id(entity_name)


@_make_tool
def list_available_metrics_tool(entity_id: int) -> List[str]:
    """List every metric code stored for a particular entity.

    Args:
        entity_id: Numeric identifier obtained via ``get_entity_id_tool``.

    Returns:
        A list of metric-code strings, e.g. ["CUM_RET_5Y", "DIV_YIELD"].
    """
    _ensure_database_ready()
    return list_available_metrics(entity_id)


@_make_tool
def list_years_for_entity_metric_tool(entity_id: int, metric_code: str) -> List[int]:
    """Return the fiscal years available for *(entity_id, metric_code)*.

    Args:
        entity_id: Numeric identifier of the entity.
        metric_code: Code of the metric to query, e.g. "CUM_RET_5Y".

    Returns:
        Sorted list of integer years, for example ``[2006, 2007, 2008]``.
    """
    _ensure_database_ready()
    return list_years_for_entity_metric(entity_id, metric_code)


@_make_tool
def get_metric_value_tool(entity_id: int, year: int, metric_code: str) -> float:
    """Retrieve the numeric value for a given (entity, year, metric).

    Args:
        entity_id: Internal numeric ID of the entity.
        year: Fiscal year, e.g. 2010.
        metric_code: Metric code string, such as "CUM_RET_5Y".

    Returns:
        The metric value as a floating-point number.
    """
    _ensure_database_ready()
    return get_metric_value(entity_id, year, metric_code)


@_make_tool
def compute_ratio_tool(numerator: float, denominator: float) -> float:
    """Compute the raw ratio *numerator / denominator* (no rounding).

    Args:
        numerator: Dividend – the number on top.
        denominator: Divisor – the number at the bottom. Must be non-zero.

    Returns:
        The computed ratio as a float.
    """
    return compute_ratio(numerator, denominator)


@_make_tool
def round_to_two_decimals_tool(value: float) -> float:
    """Round **value** to two decimal places.

    Args:
        value: Input floating-point number.

    Returns:
        Number rounded to two decimal places using standard Python rounding.
    """
    return round_to_two_decimals(value)


# --------------------------- Supplementary / distractor ---------------------------

@_make_tool
def get_dividend_yield_tool(entity_id: int, year: int) -> Optional[float]:
    """Return the dividend-yield percentage for an entity in a given year.

    Args:
        entity_id: Numeric identifier of the entity.
        year: Fiscal year of interest.

    Returns:
        Dividend yield as ``float`` if present in the DB, otherwise ``None``.
    """
    _ensure_database_ready()
    return get_dividend_yield(entity_id, year)


@_make_tool
def get_random_peer_group_members_tool(peer_group_name: str) -> List[str]:
    """Return the member names that belong to **peer_group_name**.

    Args:
        peer_group_name: Name of the peer group, e.g. "old_peer_group".

    Returns:
        Alphabetically sorted list of entity names in that peer group.
    """
    _ensure_database_ready()
    return get_random_peer_group_members(peer_group_name)

###############################################################################
# TOOL REGISTRY – this is what *agent_runner.py* imports
###############################################################################

TOOLS = [
    get_entity_id_tool,
    list_available_metrics_tool,
    list_years_for_entity_metric_tool,
    get_metric_value_tool,
    compute_ratio_tool,
    round_to_two_decimals_tool,
    get_dividend_yield_tool,
    get_random_peer_group_members_tool,
]
